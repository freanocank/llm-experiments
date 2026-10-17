"""Prepare eight genuine captured trajectories, no model loading or rewriting."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/generation-precision-path-20261009'

def read(p):
    return json.loads(Path(p).read_text())

def lines(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines()]

def item(p):
    p = Path(p).resolve()
    return dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=p.stat().st_size)

def save(p, x):
    with Path(p).open('x') as f:
        json.dump(x, f, ensure_ascii=False, indent=2)
        f.write('\n')

def main():
    assert not OUT.exists(), 'Preserve existing preparation.'
    diag = ROOT / 'reports/ul-context-refresh-greedy-diagnostic-20261009'
    report = ROOT / 'reports/ul-context-refresh-20261009'
    plan = read(diag / 'plan.json')
    assert read(report / 'independent-audit.json')['status'] == 'PASS'
    assert read(diag / 'independent-token-audit.json')['status'] == 'PASS'
    review = read(diag / 'review.json')
    assert len(review['rows']) == 27
    prompt_map = {x['segment_id']: x for x in lines(plan['prompts'])}
    cached = {x['segment_id']: x for x in lines(diag / 'generated-candidates.jsonl')}
    pairs_path = ROOT / 'data/prepared/ek2-deployment-errors-round2-v2-20261008/preference-pairs.json'
    pairs = {x['segment_id']: x for x in read(pairs_path)}
    rows = []
    for sid in plan['selected_new8']:
        p, c, pair = prompt_map[sid], cached[sid], pairs[sid]
        assert p['source'] == pair['source'] and p['project_target'] == pair['project_target']
        assert p['group_id'] == c['group_id'] == pair['group_id']
        assert p['tokens'] == pair['chosen_tokens'][:pair['prefix']]
        assert c['stop_reason'] == 'eos' and c['stop_token_id'] in [248044, 248046]
        rows.append(dict(segment_id=sid, group_id=p['group_id'], source=p['source'], project_target=p['project_target'],
                         prompt=p, cached_generation=c, fixed_teacher_forced_tokens=c['generated_token_ids'] + [c['stop_token_id']]))
    assert len(rows) == 8 and len({r['segment_id'] for r in rows}) == 8
    adapter = Path(plan['adapter'])
    sources = [Path(__file__), ROOT / 'docs/45-同一冻结模型的生成精度路径诊断.md',
               diag / 'plan.json', diag / 'generated-candidates.jsonl', diag / 'independent-token-audit.json', diag / 'review.json',
               Path(plan['prompts']), pairs_path, report / 'independent-audit.json', report / 'summary.json', report / 'decision-after-review.json',
               ROOT / 'scripts/grpo_precision.py', ROOT / 'scripts/generate_deployment_errors_20261008.py',
               ROOT / 'scripts/diagnose_ul_context_refresh_greedy_20261009.py',
               adapter / 'adapters.safetensors', adapter / 'adapter_config.json']
    sources += sorted(p for p in Path(plan['base']).iterdir() if p.is_file())
    utc = datetime.now(timezone.utc).isoformat()
    registered = dict(status='REGISTERED_CPU_INPUTS_NOT_GPU_RESULT', utc=utc, base=plan['base'], adapter=str(adapter),
                      chat_template_kwargs=plan['chat_template_kwargs'], segment_ids=plan['selected_new8'],
                      conditions=[dict(key='native_tf32_1', promote_fp32=False, MLX_ENABLE_TF32='1'),
                                  dict(key='native_tf32_0', promote_fp32=False, MLX_ENABLE_TF32='0'),
                                  dict(key='fp32_tf32_0', promote_fp32=True, MLX_ENABLE_TF32='0'),
                                  dict(key='fp32_tf32_1', promote_fp32=True, MLX_ENABLE_TF32='1')],
                      fixed_output_tokens=sum(len(r['cached_generation']['generated_token_ids']) for r in rows),
                      fixed_tokens_with_EOS_per_condition=sum(len(r['fixed_teacher_forced_tokens']) for r in rows),
                      sequences=32, model_points=1, optimizer_updates=0, new_translations=0, COMET_calls=0, API_calls=0,
                      memory_limit_GiB=16, observed_peak_stop_GiB=24, argmax_identity_allowed_differences=0, logp_audit_tolerance=1e-5,
                      workbook_before_GPU=str(ROOT / 'reports/ul-context-refresh-queue-20261009/workbook-postcommit-check.json'),
                      sources=[item(p) for p in sources],
                      limitations=['One frozen unpromoted endpoint, eight training cases, no independent quality inference.',
                                   'After first disagreement all subsequent prefixes are forced old history, not new free generation.',
                                   'FP32 cached evaluation is not the differentiable full-sequence training graph.',
                                   'Configured TF32 flag is recorded, not assumed to affect every operator.',
                                   'No alternate references or composite branches are created.'])
    OUT.mkdir()
    save(OUT / 'plan.json', registered)
    save(OUT / 'inputs.json', dict(rows=rows))
    save(OUT / 'state.json', dict(status='INPUTS_PREPARED_CPU_AUDIT_PENDING_RUNNER_NOT_IMPLEMENTED', utc=utc, pid=None,
                                 GPU_sequences=0, optimizer_updates=0, new_translations=0))
    print(json.dumps(dict(plan=item(OUT / 'plan.json'), count=8,
                         tokens_with_EOS_per_condition=registered['fixed_tokens_with_EOS_per_condition'])))

if __name__ == '__main__':
    main()
