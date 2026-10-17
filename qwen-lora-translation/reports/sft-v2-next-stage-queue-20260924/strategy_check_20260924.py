#!/usr/bin/env python3
"""Read-only run check and source-backed development comparison for discussion."""
import datetime
import hashlib
import json
import math
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
QUEUE = Path(__file__).resolve().parent
UTC = datetime.datetime.now(datetime.timezone.utc).isoformat()
STAMP = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
SOURCES = {}


def read(rel):
    raw = (ROOT / rel).read_bytes()
    SOURCES[rel] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw)


frozen = []
for queue in ['sft-v2-next-stage-queue-20260924', 'strong-sft-grpo-queue-20260924']:
    plan = read(f'reports/{queue}/plan.json')
    for f in plan['frozen_files']:
        actual = hashlib.sha256((ROOT/f['path']).read_bytes()).hexdigest()
        assert actual == f['sha256'], f['path']
        frozen.append(f['path'])

run16 = 'runs/2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01'
run32 = 'runs/2026-09-24_sft_v2_rank32_01'
chart_rows, all_nodes = [], []
population = None
for label, run in [('rank16', run16), ('rank32', run32)]:
    for f in sorted((ROOT/run/'outputs').glob('valid_step_*.json')):
        d = read(str(f.relative_to(ROOT)))
        rows = d['rows']
        ids = [(x['segment_id'], x['target_tokens']) for x in rows]
        assert len(rows) == len({x[0] for x in ids}) == 200
        assert population is None or ids == population
        population = ids
        loss = sum(x['loss']*x['target_tokens'] for x in rows) / sum(x['target_tokens'] for x in rows)
        assert math.isclose(loss, d['loss'], rel_tol=1e-12, abs_tol=1e-12)
        node = {'step': d['step'], 'rank': label, 'validation_loss': loss}
        all_nodes.append(node)
        if d['step'] > 0:
            chart_rows.append(node)
chart_rows.sort(key=lambda x: (x['step'], x['rank']))

summary = read('reports/sft-v2-rank16-epochs-20260924/summary.json')
comparisons = read('reports/sft-v2-rank16-epochs-20260924/comparison.local.json')
assert len(comparisons) == 200
arms = ['epoch_1p0', 'epoch_1p25', 'epoch_1p5', 'deepseek_original']
metrics = []
for arm in arms:
    mean = sum(x[arm+'_COMET'] for x in comparisons)/200
    assert math.isclose(mean, summary['aggregate_metrics']['COMET'][arm], abs_tol=1e-12)
    metrics.append({'system': arm, **{m: summary['aggregate_metrics'][m][arm] for m in ['COMET', 'BLEU', 'chrF']}})

train_bytes = (ROOT/run32/'logs/train_steps.jsonl').read_bytes()
train = [json.loads(x) for x in train_bytes.splitlines()]
assert [r['step'] for r in train] == list(range(1, len(train)+1))
assert all(math.isfinite(r['loss']) and math.isfinite(r['gradient_norm_before_clip']) for r in train)
if len(train) == 6928:
    assert sum(r['supervised_tokens'] for r in train) == 193092
translations_path = ROOT/run32/'outputs/translations.local.jsonl'
translations = []
if translations_path.exists():
    raw = translations_path.read_bytes()
    translations = [json.loads(line) for line in raw.split(b'\n')[:-1] if line]
manifest = read(run32+'/run-manifest.json')
states = {queue: read(f'reports/{queue}/state.json') for queue in
          ['sft-v2-next-stage-queue-20260924', 'strong-sft-grpo-queue-20260924']}
ps = subprocess.run(['ps', '-p', '65220,84762,67585', '-o', 'pid,ppid,etime,%cpu,rss,command'],
                    capture_output=True, text=True).stdout
memory = subprocess.run(['memory_pressure', '-Q'], capture_output=True, text=True, check=True).stdout
snapshot = {'utc': UTC, 'status': 'READ_ONLY_CHECK_PASSED', 'frozen_file_checks': len(frozen),
            'unique_frozen_paths': len(set(frozen)), 'sources_sha256': SOURCES,
            'rank32_steps': len(train), 'rank32_last_update': train[-1],
            'rank32_training_log_prefix_sha256': hashlib.sha256(train_bytes).hexdigest(),
            'rank32_log_prefix_bytes': len(train_bytes), 'rank32_manifest_status': manifest['status'],
            'rank32_completed_translation_rows_at_capture': len(translations),
            'processes': ps, 'memory_pressure': memory, 'queue_states': states,
            'validation_nodes': all_nodes, 'epoch_metrics': metrics,
            'scope': 'same 200 development rows; final test/challenge untouched; no new training or automatic checks',
            'strategy': {'now': 'Finish the preregistered rank32 and fixed-initializer G comparison.',
                         'avoid': 'Do not extend epochs or enlarge rank again based only on training loss.',
                         'conditional_proposal_not_started': 'If neither remaining arm improves full-200 COMET/BLEU, test lower continuation learning rate from the same rank16 step6928 and Adam state at the same two endpoints; use observed error types to decide subsequent corpus work.'}}
snapshot_file = QUEUE/f'strategy-check-{STAMP}.json'
snapshot_file.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2)+'\n')

source = {'label': 'rank16 / rank32 固定验证节点',
          'files': [{'label': run16+'/outputs/valid_step_*.json'}, {'label': run32+'/outputs/valid_step_*.json'}],
          'filters': ['同一200条开发验证集', '全32层，同一6928条训练语料', '图中展示1000步起的已完成验证节点'],
          'metricDefinitions': [{'id': 'validation-loss', 'label': '验证loss',
             'definition': '验证loss按200条参考译文的监督token加权，越低表示对这些参考token赋予的概率越高。'}],
          'caveats': ['验证loss不是COMET或BLEU，不能单独证明翻译质量提高。',
                      '开发集已经反复用于选点和比较，最终测试与挑战集未参与。'],
          'evidenceFlow': [{'kind': 'validation', 'title': '同一验证总体',
              'detail': '各已完成节点均含200个唯一条目；ID顺序和参考token数逐条一致，加权loss重算一致。'}]}
chart = {'schemaVersion': 1, 'id': 'rank-capacity-validation', 'queryId': 'rank-capacity-validation',
         'title': 'rank16 与 rank32：验证 loss（越低越好）',
         'chart': {'type': 'line', 'x': 'step', 'y': 'validation_loss', 'series': 'rank',
                   'xLabel': '训练步数', 'yLabel': '验证 loss', 'showXAxisLabel': True,
                   'showYAxisLabel': True, 'startAtZero': False, 'showLegend': True},
         'rows': chart_rows, 'columns': ['step', 'rank', 'validation_loss'],
         'source': source, 'generatedAt': UTC, 'height': 310, 'theme': 'codex-classic'}
chart_file = QUEUE/f'strategy-chart-{STAMP}.json'
chart_file.write_text(json.dumps(chart, ensure_ascii=False, indent=2)+'\n')
chart_sources = {'schemaVersion': 1, 'items': [{'id': 'rank-capacity-validation',
    'title': 'rank16与rank32的验证趋势', 'queries': [{'id': 'rank-capacity-validation', 'source': source,
    'rows': chart_rows, 'columns': [{'field':'step','label':'步数'},{'field':'rank','label':'LoRA rank'},
                                 {'field':'validation_loss','label':'验证loss'}], 'capturedAt':UTC}]}]}
sources_file = QUEUE/f'strategy-chart-sources-{STAMP}.json'
sources_file.write_text(json.dumps(chart_sources, ensure_ascii=False, indent=2)+'\n')
text_sources = {'schemaVersion': 1, 'items': [
    {'id': 'completed-epoch-comparison', 'title': '已完成的续训结果', 'queries': [{
        'id': 'epoch-quality', 'source': {'label': '完整200条轮数对照',
        'files': [{'label': 'sft-v2-rank16-epochs-20260924/summary.json'},
                  {'label': 'sft-v2-rank16-epochs-20260924/comparison.local.json'}],
        'filters': ['同一200条开发验证集', 'DeepSeek使用原固定单轮缓存'],
        'caveats': ['最终测试与挑战集未运行；这些结果来自单种子、重复开发探索。']},
        'rows': metrics, 'columns': ['system','COMET','BLEU','chrF'], 'capturedAt': UTC}]},
    {'id': 'current-execution', 'title': '本次手动检查到的执行状态', 'queries': [{
        'id': 'live-run-state', 'source': {'label': '实际进程与训练日志',
        'files': [{'label': run32+'/logs/train_steps.jsonl'}, {'label':'strong-sft-grpo-queue-20260924/state.json'}],
        'caveats': ['这是本次手动检查的快照，运行状态会继续变化。']},
        'rows': [{'arm':'rank32', 'logged_updates':len(train), 'planned_updates':6928},
                 {'arm':'G', 'logged_updates':0 if states['strong-sft-grpo-queue-20260924']['stage']=='WAITING_FOR_SFT_QUEUE' else None,
                  'planned_updates':1003}], 'columns':['arm','logged_updates','planned_updates'], 'capturedAt':UTC}]}]}
text_sources_file = QUEUE/f'strategy-text-sources-{STAMP}.json'
text_sources_file.write_text(json.dumps(text_sources, ensure_ascii=False, indent=2)+'\n')
print(json.dumps({'snapshot':str(snapshot_file), 'chart_input':str(chart_file),
                  'chart_sources':str(sources_file), 'text_sources':str(text_sources_file),
                  'utc':UTC, 'rank32_steps':len(train), 'rank32_manifest_status':manifest['status'],
                  'rank32_validation': [x for x in all_nodes if x['rank']=='rank32'],
                  'rank32_translation_rows': len(translations),
                  'G_state': states['strong-sft-grpo-queue-20260924']['stage']}, ensure_ascii=False))
