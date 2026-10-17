"""CPU-only identity audit of frozen negative and real generated token histories."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
from pathlib import Path
import json, hashlib, datetime, time, traceback
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/ul-prefix-coverage-20261009'

def read(p):
    return json.loads(Path(p).read_text())

def digest(p):
    p = Path(p)
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}

def save(p, data):
    with Path(p).open('x') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def occurrences(text, core):
    return [i for i in range(len(text)) if text.startswith(core, i)]

def common(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n

def main():
    assert not (OUT / 'result.json').exists(), 'Do not repeat a completed audit'
    plan = read(OUT / 'plan.json')
    inputs = read(OUT / 'inputs.json')['rows']
    frozen = plan['sources'] + [digest(OUT / 'plan.json'), digest(OUT / 'inputs.json'), digest(Path(__file__))]
    for source in frozen:
        assert digest(source['path'])['sha256'] == source['sha256'], source['path']
    save(OUT / 'execution-inputs.json', {'utc': utc(), 'sources': frozen})
    started = time.monotonic()
    tok = AutoTokenizer.from_pretrained(plan['base_tokenizer'], local_files_only=True, trust_remote_code=False)
    decode = lambda ids: tok.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)

    def boundaries(ids, text):
        decoded = [decode(ids[:i]) for i in range(len(ids) + 1)]
        valid = [(i, len(s)) for i, s in enumerate(decoded) if '\ufffd' not in s and text.startswith(s)]
        assert valid[0] == (0, 0) and valid[-1] == (len(ids), len(text))
        assert all(a[1] <= b[1] for a, b in zip(valid, valid[1:]))
        return decoded, valid

    def map_span(ids, text, start, end):
        decoded, valid = boundaries(ids, text)
        a = max(i for i, chars in valid if chars <= start)
        b = min(i for i, chars in valid if chars >= end)
        assert a < b and len(decoded[a]) <= start < end <= len(decoded[b])
        return {'token_start': a, 'token_end_exclusive': b, 'token_ids': ids[a:b],
                'char_start': len(decoded[a]), 'char_end_exclusive': len(decoded[b]),
                'covered_text': text[len(decoded[a]):len(decoded[b])],
                'carried_before': text[len(decoded[a]):start], 'carried_after': text[end:len(decoded[b])],
                'prefix_ids': ids[:a], 'prefix_text': decoded[a],
                'last32_prefix_ids': ids[max(0, a - 32):a],
                'last32_prefix_text': decode(ids[max(0, a - 32):a]),
                'invalid_incremental_boundaries': [i for i, s in enumerate(decoded) if '\ufffd' in s or not text.startswith(s)]}

    results = []
    for row in inputs:
        pair, mask, prompt, generated = (row[k] for k in ('pair', 'original_mask', 'actual_prompt', 'cached_generation'))
        sid = row['segment_id']; core = plan['core_text_by_id'][sid]
        assert sid == pair['segment_id'] == mask['segment_id'] == prompt['segment_id'] == generated['segment_id']
        prompt_ids = tok.apply_chat_template(prompt['messages'], tokenize=True, return_dict=False,
            add_generation_prompt=True, **plan['chat_template_kwargs'])
        assert prompt_ids == prompt['tokens'] == pair['rejected_tokens'][:pair['prefix']]
        for side, target in [('chosen', pair['project_target']), ('rejected', pair['rejected_candidate'])]:
            full = tok.apply_chat_template(prompt['messages'] + [{'role': 'assistant', 'content': target}],
                tokenize=True, return_dict=False, add_generation_prompt=False, **plan['chat_template_kwargs'])
            assert full == pair[side + '_tokens']
        old_ids = pair['negative_generated_token_ids']; old_text = pair['rejected_candidate']
        new_ids = generated['generated_token_ids']; new_text = generated['raw_text']
        assert decode(old_ids) == old_text and decode(new_ids) == new_text
        assert pair['rejected_tokens'][pair['prefix']:pair['prefix'] + len(old_ids)] == old_ids
        assert len(new_ids) == generated['output_tokens'] and generated['stop_reason'] == 'eos'
        assert mask['mask'] == list(range(min(mask['mask']), max(mask['mask']) + 1))
        assert [old_ids[k] for k in mask['mask']] == mask['target_token_ids']
        assert [pair['prefix'] + k for k in mask['mask']] == mask['whole_sequence_token_positions']
        old_occ = []
        for start in occurrences(old_text, core):
            mapped = map_span(old_ids, old_text, start, start + len(core))
            old_occ.append({'core_char_start': start, 'core_char_end_exclusive': start + len(core), **mapped})
        selected = [v for v in old_occ if list(range(v['token_start'], v['token_end_exclusive'])) == mask['mask']]
        assert len(selected) == 1
        old = selected[0]
        assert old['covered_text'] == mask['actual_overlapping_text']
        full_decode = decode(pair['rejected_tokens'])
        assert full_decode[mask['full_char_start']:mask['full_char_end']] == core
        new_occ = []
        for start in occurrences(new_text, core):
            mapped = map_span(new_ids, new_text, start, start + len(core))
            same = old['prefix_ids'] == mapped['prefix_ids']
            new_occ.append({'core_char_start': start, 'core_char_end_exclusive': start + len(core), **mapped,
                'masked_token_ids_equal': old['token_ids'] == mapped['token_ids'],
                'answer_prefix_ids_equal': same,
                'complete_prompt_and_answer_prefix_ids_equal': prompt_ids + old['prefix_ids'] == prompt_ids + mapped['prefix_ids'],
                'answer_prefix_text_equal': old['prefix_text'] == mapped['prefix_text'],
                'answer_prefix_common_token_count': common(old['prefix_ids'], mapped['prefix_ids']),
                'answer_prefix_common_character_count': common(old['prefix_text'], mapped['prefix_text']),
                'last32_prefix_ids_equal': old['last32_prefix_ids'] == mapped['last32_prefix_ids'],
                'complete_prefix_ids': prompt_ids + mapped['prefix_ids']})
        results.append({'segment_id': sid, 'group_id': pair['group_id'], 'source': pair['source'],
            'project_target': pair['project_target'], 'core_text': core, 'original_negative': old_text,
            'actual_output': new_text, 'prompt_ids': prompt_ids, 'prompt_equal': True,
            'original_answer_ids': old_ids, 'actual_answer_ids': new_ids,
            'training_answer_trailing_ids': pair['rejected_tokens'][pair['prefix'] + len(old_ids):],
            'original_all_occurrences': old_occ, 'original_masked_occurrence': old,
            'original_complete_prefix_ids': prompt_ids + old['prefix_ids'], 'actual_all_occurrences': new_occ,
            'actual_occurrence_count': len(new_occ), 'literal_absent': len(new_occ) == 0,
            'full_answer_common_token_count': common(old_ids, new_ids),
            'semantic_correctness': 'NOT_INFERRED_FROM_LITERAL_MATCH'})
    for source in frozen:
        assert digest(source['path'])['sha256'] == source['sha256']
    flat = [v for r in results for v in r['actual_all_occurrences']]
    counts = {'rows': len(results), 'literal_present_rows': sum(not r['literal_absent'] for r in results),
        'literal_absent_rows': sum(r['literal_absent'] for r in results), 'total_actual_occurrences': len(flat),
        'same_full_prefix_occurrences': sum(v['answer_prefix_ids_equal'] for v in flat),
        'different_full_prefix_occurrences': sum(not v['answer_prefix_ids_equal'] for v in flat),
        'same_masked_token_ids_occurrences': sum(v['masked_token_ids_equal'] for v in flat),
        'same_last32_prefix_occurrences': sum(v['last32_prefix_ids_equal'] for v in flat)}
    result = {'status': 'COMPUTED_INDEPENDENT_AUDIT_AND_REVIEW_PENDING', 'utc': utc(),
        'seconds': time.monotonic() - started, 'summary': counts, 'rows': results,
        'model_loads': 0, 'GPU': 0, 'optimizer_updates': 0, 'new_translations': 0, 'COMET_calls': 0, 'API_calls': 0,
        'sources': frozen, 'limitations': plan['limitations']}
    save(OUT / 'result.json', result)
    (OUT / 'state.json').write_text(json.dumps({'status': result['status'], 'pid': None,
        'rows_analyzed': 4, 'new_model_updates': 0}, indent=2) + '\n')
    print(json.dumps(counts))

if __name__ == '__main__':
    try:
        main()
    except Exception:
        error = {'utc': utc(), 'error': traceback.format_exc(), 'model_updates': 0}
        path = OUT / ('execution-failure-' + str(os.getpid()) + '.json')
        save(path, error)
        raise
