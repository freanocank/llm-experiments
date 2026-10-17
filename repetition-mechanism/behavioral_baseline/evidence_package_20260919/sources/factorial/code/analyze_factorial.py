"""Validate the completed 2x2 design and derive short counts and long examples."""
from pathlib import Path
import hashlib
import json
from collections import Counter
from transformers import AutoTokenizer

OUT = Path(__file__).resolve().parents[1]
PLAN = json.loads((OUT / 'plan.json').read_text())
COMMON = set(PLAN['common_eos_token_ids'])
VARIANTS = ['qwen7b_base_plain', 'qwen7b_base_chat', 'qwen7b_instruct_plain', 'qwen7b_instruct_chat']
SELECTED = {'craft__game_s0_everyday', 'support__game_s0_everyday'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def write_rows(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))


def main():
    for directory in (OUT, Path(PLAN['six_long_run'])):
        assert json.loads((directory / 'status.json').read_text())['status'] == 'complete', directory
    tok = AutoTokenizer.from_pretrained(PLAN['model_path'], local_files_only=True)
    longplan = json.loads((Path(PLAN['six_long_run']) / 'plan.json').read_text())
    instruct_tok = AutoTokenizer.from_pretrained(longplan['variants']['qwen7b_instruct_plain']['model_path'], local_files_only=True)
    assert tok.get_vocab() == instruct_tok.get_vocab(), 'A shared token vocabulary is required.'
    streams = {}
    source_hashes = {}
    for variant in VARIANTS:
        path = OUT / 'base_chat_observations.jsonl' if variant == 'qwen7b_base_chat' else Path(PLAN['short_source_runs']) / variant / 'observations.jsonl'
        source_hashes[str(path)] = sha(path)
        if variant != 'qwen7b_base_chat':
            assert sha(path) == longplan['variants'][variant]['source_sha256']
        rows = [r for r in read(path) if r['condition'].startswith('game_')]
        assert len(rows) == 120 and len({r['record_id'] for r in rows}) == 120
        assert len({r['term'] for r in rows}) == 20
        streams[variant] = {r['record_id']: r for r in rows}
    reference = streams['qwen7b_instruct_chat']
    for variant in VARIANTS:
        assert streams[variant].keys() == reference.keys()
    for rid in reference:
        assert len({streams[v][rid]['task_prompt'] for v in VARIANTS}) == 1
        assert streams['qwen7b_base_plain'][rid]['prompt_token_ids'] == streams['qwen7b_instruct_plain'][rid]['prompt_token_ids']
        assert streams['qwen7b_base_chat'][rid]['prompt_token_ids'] == streams['qwen7b_instruct_chat'][rid]['prompt_token_ids']

    normalized = []
    summaries = {}
    for variant in VARIANTS:
        for rid, r in streams[variant].items():
            ids = r['generated_token_ids'][:32]
            first_end = next((i for i, token in enumerate(ids) if token in COMMON), None)
            # No source's native stopping rule may have allowed an earlier common EOS.
            assert first_end is None or first_end == len(ids)-1, (variant, rid)
            gen = tok.decode(ids, skip_special_tokens=True)
            normalized.append({'variant':variant, 'record_id':rid, 'term':r['term'],
                'generated_token_ids':ids, 'gen':gen, 'stop_reason':'eos' if first_end is not None else 'max_new_tokens',
                'extra_lines':bool(gen.strip().split('\n')[1:]), 'max_new_tokens':32,
                'common_eos_token_ids':sorted(COMMON), 'source_max_new_tokens':r.get('max_new_tokens',32)})
        rows = [r for r in normalized if r['variant'] == variant]
        summaries[variant] = {'observations':len(rows), 'distinct_terms':20,
            'extra_lines':sum(r['extra_lines'] for r in rows),
            'eos_stops':sum(r['stop_reason']=='eos' for r in rows),
            'empty_outputs':sum(not r['gen'].strip() for r in rows),
            'first_line_equals_task_instruction':sum(r['gen'].strip().split('\n')[0] == streams[variant][r['record_id']]['task_prompt'].split('\n')[0] for r in rows)}
    write_rows(OUT / 'short_comparison.jsonl', normalized)

    long_path = Path(PLAN['six_long_run']) / 'observations.jsonl'
    source_hashes[str(long_path)] = sha(long_path)
    longrows = read(long_path)
    assert len(longrows)==6 and all(r['original_prefix_equal'] for r in longrows)
    longrows += [streams['qwen7b_base_chat'][rid] for rid in SELECTED]
    longrows.sort(key=lambda r:(r['term'], VARIANTS.index(r['variant'])))
    long_summaries = []
    for r in longrows:
        assert r['max_new_tokens']==1024
        ids=r['generated_token_ids']
        first_end=next((i for i,t in enumerate(ids) if t in COMMON),None)
        assert first_end is None or first_end==len(ids)-1, (r['variant'],r['record_id'])
        assert (r['stop_reason']=='eos')==(first_end is not None)
        short=next(s for s in normalized if s['variant']==r['variant'] and s['record_id']==r['record_id'])
        assert ids[:32]==short['generated_token_ids'],(r['variant'],r['record_id'])
        first=r['gen'].lstrip().split('\n',1)[0].strip()
        n=next((i for i in range(1,len(ids)+1) if tok.decode(ids[:i],skip_special_tokens=True).strip()==first),None)
        next_token = tok.decode([ids[n]]) if n is not None and n<len(ids) else None
        lines=Counter(line for line in r['gen'].splitlines() if line.strip())
        long_summaries.append({'variant':r['variant'],'term':r['term'],'token_count':len(ids),
            'visible_lines':len(r['gen'].splitlines()), 'stop_reason':r['stop_reason'],
            'first_line':first,'next_token_after_first_line':next_token,
            'repeated_lines':lines.most_common(5)})
        r['common_eos_token_ids']=sorted(COMMON)
        r['common_stop_equivalence_verified']=True
    write_rows(OUT / 'long_examples.jsonl', longrows)
    report={'status':'verified','design':'2x2','common_eos_token_ids':sorted(COMMON),
        'short_max_new_tokens':32,'long_max_new_tokens':1024,
        'short_total':len(normalized),'long_total':len(longrows),
        'input_task_body_equal_four_cells':120,'input_tokens_equal_within_each_format':120,
        'common_stopping_equivalent_for_reused_streams':True,
        'long_prefix_matches_short_all_eight':True,
        'aggregate':summaries,'long_examples':long_summaries,'source_hashes':source_hashes,
        'derived_short_sha256':sha(OUT/'short_comparison.jsonl'),
        'derived_long_sha256':sha(OUT/'long_examples.jsonl')}
    (OUT/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
