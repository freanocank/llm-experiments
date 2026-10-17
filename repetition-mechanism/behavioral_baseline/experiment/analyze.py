"""Recompute output-only metrics and verify the full 24-cell ablation."""
from pathlib import Path
import hashlib
import json
import math
from collections import Counter

OUT = Path(__file__).resolve().parent
VARIANTS = ['qwen7b_base_plain', 'qwen7b_base_chat', 'qwen7b_instruct_plain', 'qwen7b_instruct_chat']
LABELS = dict(zip(VARIANTS, ['Base＋普通文本', 'Base＋聊天格式', 'Instruct＋普通文本', 'Instruct＋聊天格式']))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return [json.loads(s) for s in Path(path).read_text().splitlines() if s.strip()]


def repetitions(ids, rule):
    """Compare tokens p positions apart, then find maximal adjacent periodic runs."""
    matches = []
    for period in range(rule['min_period'], min(rule['max_period'], len(ids)//rule['min_repeats'])+1):
        start = None
        for i in range(len(ids)-period+1):
            equal = i < len(ids)-period and ids[i] == ids[i+period]
            if equal and start is None:
                start = i
            if not equal and start is not None:
                count = (i-start+period)//period
                span = count*period
                if count >= rule['min_repeats'] and span >= rule['min_span_tokens']:
                    assert ids[start:start+period]*count == ids[start:start+span]
                    matches.append(dict(start_token_0based=start, period_tokens=period,
                        complete_repeats=count, span_tokens=span, end_token_exclusive=start+span))
                start = None
    if not matches:
        return dict(detected=False, earliest_start_token_0based=None, longest=None)
    matches.sort(key=lambda r: (-r['span_tokens'], r['period_tokens'], r['start_token_0based']))
    return dict(detected=True, earliest_start_token_0based=min(x['start_token_0based'] for x in matches), longest=matches[0])


def selfcheck(rule):
    # Consequential boundary checks: two copies are insufficient; three copies
    # must meet the span threshold; leading unrelated tokens must not move onset.
    assert not repetitions(list(range(16))*2, rule)['detected']
    assert not repetitions(list(range(8))*3, rule)['detected']
    r = repetitions([99]+list(range(16))*3+[98], rule)
    assert r['detected'] and r['earliest_start_token_0based'] == 1
    assert r['longest']['span_tokens'] == 48
    assert not repetitions(list(range(1024)), rule)['detected']


def main():
    from transformers import AutoTokenizer
    plan = json.loads((OUT / 'plan.json').read_text())
    status = json.loads((OUT / 'status.json').read_text())
    assert status['status'] == 'complete' and status['completed'] == 24
    for name, digest in plan['frozen_sha256'].items():
        assert sha(OUT / 'frozen' / name) == digest
    for name, digest in plan['code_sha256'].items():
        assert sha(OUT / name) == digest
    for path, digest in plan['source_files'].items():
        assert sha(path) == digest, 'Original source changed: '+path
    assert sha(OUT / 'observations.jsonl') == status['output_sha256']
    inputs = {r['record_id']: r for r in load(OUT / 'frozen/inputs.jsonl')}
    rows = load(OUT / 'observations.jsonl')
    assert len(rows) == len(inputs) == 24
    assert Counter(r['record_id'] for r in rows) == Counter(inputs.keys())
    matched_pairs = 0
    for term in ['craft', 'support']:
        for style in ['plain', 'chat']:
            for shots in [0, 1, 8]:
                pair = [r for r in rows if (r['term'], r['prompt_style'], r['shots']) == (term, style, shots)]
                assert len(pair) == 2 and pair[0]['prompt_token_ids'] == pair[1]['prompt_token_ids']
                matched_pairs += 1
    originals = {(r['variant'], r['term']): r for r in load(OUT / 'frozen/original_8shot.jsonl')}
    toks = {f: AutoTokenizer.from_pretrained(info['model_path'], local_files_only=True)
            for f, info in plan['models'].items()}
    eos = set(plan['settings']['common_eos_token_ids'])
    selfcheck(plan['loop_rule'])
    metrics = []
    for r in rows:
        tok = toks[r['family']]
        for k, value in inputs[r['record_id']].items():
            assert r[k] == value, (r['record_id'], k)
        ids = r['generated_token_ids']
        assert ids and len(ids) == r['generated_token_count'] <= 1024
        assert [t['token_id'] for t in r['trace']] == ids
        assert [t['step'] for t in r['trace']] == list(range(len(ids)))
        assert all(math.isfinite(t['raw_logit']) and math.isfinite(t['logprob']) for t in r['trace'])
        assert not any(i in eos for i in ids[:-1])
        assert r['stop_reason'] == ('eos' if ids[-1] in eos else 'max_new_tokens')
        if r['stop_reason'] == 'max_new_tokens':
            assert len(ids) == 1024
        text = tok.decode(ids, skip_special_tokens=True)
        assert text == r['gen']
        assert tok(r['prompt'], add_special_tokens=False)['input_ids'] == r['prompt_token_ids']
        first = text.lstrip().split('\n', 1)[0].strip()
        assert first == r['gen_first_line']
        rest = text.lstrip().split('\n', 1)
        extra = len(rest) == 2 and bool(rest[1].strip())
        assert extra == r['has_extra_lines']
        if r['shots'] == 8:
            assert r['original_8shot_token_match'] is True
            assert ids == originals[(r['variant'], r['term'])]['generated_token_ids']
        visible_ids = ids[:-1] if ids[-1] in eos else ids
        loop = repetitions(visible_ids, plan['loop_rule'])
        if loop['detected']:
            a = loop['longest']
            loop['longest']['unit_text'] = tok.decode(visible_ids[a['start_token_0based']:a['start_token_0based']+a['period_tokens']])
        metrics.append(dict(record_id=r['record_id'], variant=r['variant'], term=r['term'], shots=r['shots'],
            prompt_tokens=len(r['prompt_token_ids']), generated_tokens=len(ids), stop=r['stop_reason'],
            first_line=first, extra_lines=extra, copies_task_instruction=first == r['task_prompt'].splitlines()[0],
            exact_loop=loop, reproduced_8shot=r['original_8shot_token_match']))
    metrics.sort(key=lambda m: (m['term'], VARIANTS.index(m['variant']), m['shots']))
    groups = []
    for shots in [0, 1, 8]:
        group = [m for m in metrics if m['shots'] == shots]
        groups.append(dict(shots=shots, n=len(group), eos=sum(m['stop']=='eos' for m in group),
            extra_lines=sum(m['extra_lines'] for m in group), exact_loop=sum(m['exact_loop']['detected'] for m in group)))
    results = dict(metrics=metrics, by_shots=groups, loop_rule=plan['loop_rule'],
        source_sha256=sha(OUT / 'observations.jsonl'), analysis_sha256=sha(__file__))
    (OUT / 'metrics.json').write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n')
    checks = dict(status='PASS', records=24, unique_inputs=24, original_8shot_full_token_matches=8,
        matched_model_input_pairs=matched_pairs, all_token_text_roundtrips=True, all_stops_verified=True,
        all_trace_sequences_verified=True, all_frozen_hashes_verified=True, loop_boundary_checks_passed=True,
        internal_hooks_used=False, layers_or_activations_analyzed=False,
        model_identity='Original configuration/tokenizer hashes and weight resolved paths, sizes, mtimes match; original full weight byte hashes unavailable.',
        observation_sha256=results['source_sha256'], metrics_sha256=sha(OUT / 'metrics.json'),
        semantic_review='Not independently or blindly reviewed; not a translation accuracy estimate.')
    (OUT / 'validation.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2)+'\n')
    lines=['|词|设置|示例组数|输出开头|生成词元|停止|首行后额外内容|严格循环|',
           '|---|---|---:|---|---:|---|---|---|']
    for m in metrics:
        first=m['first_line'].replace('|','\\|')
        lines.append(f"|{m['term']}|{LABELS[m['variant']]}|{m['shots']}|{first}|{m['generated_tokens']}|{'结束标记' if m['stop']=='eos' else '达到上限'}|{'有' if m['extra_lines'] else '无'}|{'有' if m['exact_loop']['detected'] else '未检出'}|")
    (OUT / 'results_table.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))
    print(json.dumps(dict(checks=checks, by_shots=groups), ensure_ascii=False))


if __name__ == '__main__':
    main()
