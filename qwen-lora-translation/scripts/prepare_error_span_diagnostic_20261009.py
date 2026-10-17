"""Preregister all eight existing training-side error spans; no inference."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/error-span-diagnostic-20261009'
PAIR_FILE = ROOT / 'data/prepared/ek2-deployment-priority-20261009/preference-pairs.json'

def item(path):
    p = Path(path)
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}

def main():
    assert not OUT.exists(), 'Preserve started attempts.'
    pairs = json.loads(PAIR_FILE.read_text())
    byid = {p['segment_id']: p for p in pairs if p['coverage_origin'] == 'deployment_round2_greedy8'}
    spans = [
        ('EK2-e321fbb887614e9c288c', '神名保留', 'Molag Bal', '莫拉格·巴尔', '至高主宰魔', 'direct_error_region', 'G750本已正确，不算新学会。'),
        ('EK2-03729e49d96060c364d8', '凡人范围', 'mortal soldiers', '凡人士兵', '人类士兵', 'direct_error_region', '凡人与人类范围不同。'),
        ('EK2-c78d955f9360afd91369', '印章是解决问题的工具', 'seal and our own wits can\'t work past', '的印章和我们自己的智慧无法轻松解决的问题', '的印章并没有掩盖什么', 'direct_error_region', '选定原负例的施事关系错误，不替换成新生成负例。'),
        ('EK2-964d0ce2e934a622d2fc', '动态完整句后虚增已然谓语', "[ROOT.Char.Custom('WorldDeadline')]", "[ROOT.Char.Custom('WorldDeadline')]。", "[ROOT.Char.Custom('WorldDeadline')]已经到来", 'direct_error_region', '含整个动态字段和边界标点，不把任意未来时态都视为正确。'),
        ('EK2-7098e971ce9cf6114767', '狼被熊阻止', 'who gets stopped by the Bear', '被我们中最强壮的人代表的熊所阻止', '而熊则由我们最强大的一位扮演', 'omission_neighbour_context_only', '负例没有被阻止的词；邻近扮演句本身并不错误，不能要求其概率下降作为修复标准。'),
        ('EK2-5428d2afd1ece137c39f', '动态性别仆从', "[romance_target.Custom('FemaleMale')] servant", "[romance_target.Custom('FemaleMale')]仆人", "[romance_target.Custom('FemaleMale')]侍女", 'direct_error_region', '不把动态性别固定为女性。'),
        ('EK2-595784b9dbe8d4782911', '求见方向', 'asked an audience with me', '向我求见', '邀请我参加一场重要的会见', 'direct_error_region', '正确关系是来者请求会见我。'),
        ('EK2-25559f333d531b5ce20d', '未被允许靠岸', 'not even been allowed to land', '不被允许靠岸', '还没来得及靠岸', 'direct_error_region', '没有许可不等于没有时间。'),
    ]
    assert {x[0] for x in spans} == set(byid) and len(spans) == 8
    rows = []
    for sid, label, cue, chosen, rejected, role, limitation in spans:
        p = byid[sid]
        assert cue in p['source']
        for text, field in [(chosen, 'project_target'), (rejected, 'rejected_candidate')]:
            assert p[field].count(text) == 1, (sid, text)
        rows.append({'segment_id': sid, 'label': label, 'source_cue': cue,
                     'chosen_span': chosen, 'rejected_span': rejected, 'rejected_span_role': role,
                     'limitation': limitation, 'source': p['source'], 'project_target': p['project_target'],
                     'rejected_candidate': p['rejected_candidate'], 'group_id': p['group_id']})
    adapters = {
        'G750': 'adapters/2026-09-24_metricx_strong_sft_low_lr_01/step-0750',
        'uniform61': 'adapters/2026-10-08_deployment_round2_dpo_v2_01/step-0044',
        'priority61': 'adapters/2026-10-09_deployment_priority_dpo_01/step-0044',
    }
    base = Path('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit')
    inputs = [item(PAIR_FILE), item(ROOT/'configs/deployment_priority_20261009.json'),
              item(ROOT/'reports/deployment-priority-greedy-diagnostic-20261009/semantic-review.json'),
              item(ROOT/'reports/deployment-priority-greedy-diagnostic-20261009/generated-candidates.jsonl'),
              item(ROOT/'reports/deployment-priority-20261009/summary.json')]
    for folder in adapters.values():
        inputs.extend(item(ROOT/folder/f) for f in ['adapters.safetensors', 'adapter_config.json'])
    inputs.extend(item(f) for f in sorted(base.glob('*')) if f.is_file() and f.suffix in ('.json', '.safetensors', '.jinja'))
    OUT.mkdir()
    plan = {'created_utc': datetime.now(timezone.utc).isoformat(), 'status': 'PREREGISTERED_NO_GPU_RUN',
            'base': str(base), 'pairs': str(PAIR_FILE), 'models': adapters, 'rows': rows, 'inputs': inputs,
            'expected_pairs': 8, 'expected_complete_sequences': 48,
            'precision': 'Native deployment dtypes, TF32=1, eval, no gradients; same path for all models',
            'full_forward': True, 'truncation': False, 'optimizer_updates': 0, 'new_generation': 0,
            'API_calls': 0, 'COMET_calls': 0, 'original_reference_cache_used_for_numeric_comparison': False,
            'acceptance': {'full_token_roundtrip': True, 'cross_entropy_logsoftmax_sum_max_difference': 0.0001,
                           'all_finite': True, 'full_hashes_before_after': True},
            'limitations': ['Training-side posthoc mechanism diagnostic; not independent quality.',
                           'Each completion has its own prefix; no same-context preference interpretation.',
                           'Overlapping whole tokens included; exact char/token boundaries retained.',
                           'Omission neighbour negative region is context, not incorrect tokens.',
                           'All old eight retained, not just current failures; no target rewriting.',
                           'Native forward-only probabilities cannot be mixed with old differentiable FP32 reference cache.'],
            'workbook_prerequisite': str(ROOT/'reports/deployment-priority-queue-20261009/workbook-postcommit-check.json')}
    (OUT/'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2)+'\n')
    (OUT/'state.json').write_text(json.dumps({'status': 'PREPARED_GPU_NOT_RUN', 'updated_utc': plan['created_utc'],
                                            'pid': None, 'completed_sequences': 0, 'plan': item(OUT/'plan.json')}, indent=2)+'\n')
    print(json.dumps({'status': 'PREREGISTERED_GPU_NOT_RUN', 'rows': len(rows), 'plan': item(OUT/'plan.json')}))

if __name__ == '__main__':
    main()
