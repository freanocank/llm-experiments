"""Read frozen scores only; no training, neural scoring, API calls or test access."""
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sacrebleu.metrics import BLEU, CHRF

DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
sources = {}


def load_frozen(folder, filename):
    base = ROOT / 'reports' / folder
    manifest = json.loads((base / 'analysis-manifest.json').read_text())
    item = next(x for x in manifest['files'] if x['path'] == filename)
    p = base / filename
    assert hashlib.sha256(p.read_bytes()).hexdigest() == item['sha256']
    sources[str(p.relative_to(ROOT))] = item['sha256']
    return json.loads(p.read_text())


rows = load_frozen('strong-sft-grpo-g-20260924', 'comparison.local.json')
summary = load_frozen('strong-sft-grpo-g-20260924', 'summary.json')
v1 = load_frozen('sft-expanded-expanded_depth32_rank16-20260923', 'summary.json')
deepseek = load_frozen('deepseek-repeat-scores-20260923', 'summary.json')
assert len(rows) == len({r['segment_id'] for r in rows}) == 200
assert len({r['group_id'] for r in rows}) == 21
ref = [[r['reference'] for r in rows]]
distributions, scores = [], []
arms = [('base', 'A', '未微调'), ('sft', 'B', '初次SFT'), ('S', 'S', '较强SFT v2'),
        ('G', 'G', '较强SFT＋GRPO'), ('deepseek', 'E', 'DeepSeek原单轮')]
for field, arm, name in arms:
    values = np.array([r[field + '_COMET'] for r in rows], dtype=np.float64)
    hypotheses = [r[field] for r in rows]
    metrics = {'COMET': float(values.mean()), 'BLEU': BLEU(tokenize='zh').corpus_score(hypotheses, ref).score,
               'chrF': CHRF().corpus_score(hypotheses, ref).score}
    assert all(math.isclose(value, summary['aggregate_metrics'][metric][arm], abs_tol=1e-10)
               for metric, value in metrics.items())
    scores.append({'model': name, **metrics})
    distributions.append({'model': name, 'records': 200, 'mean': float(values.mean()),
        'median': float(np.median(values)), 'p10': float(np.quantile(values, .1)),
        'min': float(values.min()), 'below_0_7': int((values < .7).sum()),
        'below_0_8': int((values < .8).sum()), 'at_least_0_9': int((values >= .9).sum())})

v1_key = 'expanded_depth32_rank16'
v1_metrics = {m: v1['aggregate_metrics'][m][v1_key] for m in ('COMET', 'BLEU', 'chrF')}
stages = [scores[0], scores[1], {'model': '较强SFT v1', **v1_metrics}, scores[2], scores[3],
          {'model': 'DeepSeek十轮均值', **{m: deepseek['ten_round_statistics'][m]['mean'] for m in ('COMET', 'BLEU', 'chrF')}}]
g = scores[3]
differences = {name: {m: g[m] - other[m] for m in ('COMET', 'BLEU', 'chrF')}
               for name, other in [('G_minus_base', scores[0]), ('G_minus_S', scores[2]), ('G_minus_DeepSeek10', stages[-1])]}
example = next(r for r in rows if r['key'] == 'admin_religious_tolerance_partial_trigger')
assert '[faith|E]' in example['source'] and '[faith|E]' not in example['G']
example = {k: example[k] for k in ('segment_id', 'key', 'source', 'reference', 'G', 'G_COMET')}
inventory_path = ROOT / 'reports/progress-review-20260924-1500/all-scores.csv'
inventory = list(csv.DictReader(inventory_path.open(encoding='utf-8-sig')))
assert len(inventory) == 49
inventory.append({'report': 'strong-sft-grpo-g-20260924', 'arm': 'G', 'category': 'grpo_preselected',
                  'records': 200, **{m: g[m] for m in ('COMET', 'BLEU', 'chrF')}})
with (DIR / 'completed-score-ledger.csv').open('w', encoding='utf-8-sig', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(inventory[0]))
    writer.writeheader()
    writer.writerows(inventory)

result = {'created_utc': datetime.now(timezone.utc).isoformat(), 'records': 200, 'groups': 21,
          'scores': scores, 'stage_comparison': stages, 'score_distributions': distributions,
          'differences': differences, 'paired_intervals': summary['contrasts'],
          'example_high_score_missing_marker': example,
          'score_ledger_rows': len(inventory), 'source_sha256': sources,
          'threshold_interpretation': '0.7/0.8/0.9 are descriptive bins, not acceptance or human error thresholds',
          'scope': 'DEVELOPMENT_ONLY_NO_NEW_NEURAL_SCORE_NO_TEST_CHALLENGE_ACCESS',
          'metric': 'Unbabel/wmt22-comet-da; BLEU zh exp; chrF char6 word0 beta2'}
(DIR / 'analysis.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
provenance = {'label': '游戏翻译冻结开发验证',
    'files': [{'label': 'G summary.json'}, {'label': 'G comparison.local.json'},
              {'label': 'v1 rank16 summary.json'}, {'label': 'DeepSeek ten-round summary.json'}],
    'metricDefinitions': [
        {'name': 'COMET', 'definition': '同一200条开发验证的wmt22-comet-da逐条得分算术平均。'},
        {'name': 'BLEU', 'definition': '同一200条开发验证的corpus BLEU，中文分词、指数平滑。'}],
    'filters': ['语言方向：英语至简体中文', '开发验证：200条、21个文本组', '项目术语资料条件：未额外提供'],
    'caveats': ['各点是不同实验方案的观测均值，不是同一次训练的连续节点。',
                'DeepSeek点为十轮均值；本地模型各点是一个训练种子的预定选点。',
                '开发集已反复用于实验选择，图中不表示独立测试或显著领先。',
                'SFT v1与v2使用不同的训练数据版本，不能把所有阶段差异归因于同一变量。'],
    'executedAt': result['created_utc']}
chart = {'schemaVersion': 1, 'id': 'qwen-stage-frontier', 'queryId': 'frozen-stage-scores',
    'title': '各阶段成绩：越靠右上，两个指标越高',
    'description': '同一200条开发验证；阶段方案对照，不是连续训练轨迹。',
    'chart': {'type': 'scatter', 'x': 'BLEU', 'y': 'COMET', 'series': 'model',
              'xLabel': 'BLEU（越高越好）', 'yLabel': 'COMET（越高越好）', 'showLegend': True},
    'rows': stages, 'columns': ['model', 'COMET', 'BLEU'], 'height': 390,
    'source': provenance, 'generatedAt': result['created_utc']}
(DIR / 'reviewed-chart.json').write_text(json.dumps(chart, ensure_ascii=False, indent=2) + '\n')
chart_receipt = {'schemaVersion': 1, 'items': [{'id': 'stage-comparison', 'title': '六个阶段方案的双指标对照',
    'queries': [{'id': 'frozen-stage-scores', 'source': provenance, 'rows': stages,
                 'columns': ['model', 'COMET', 'BLEU'], 'preview': {'kind': 'aggregate', 'note': '各方案的开发集总体指标。', 'totalRows': 6}}]}]}
(DIR / 'chart-sources.json').write_text(json.dumps(chart_receipt, ensure_ascii=False, indent=2) + '\n')
receipt = {'schemaVersion': 1, 'items': [
    {'id': 'score-distribution', 'title': '分数尾部与平均值并非同步变化', 'queries': [{
        'id': 'development-distribution', 'source': {'label': 'G comparison.local.json',
        'files': [{'label': 'G comparison.local.json'}],
        'filters': ['同一200条开发验证', '全量逐条分数，无筛除'],
        'metricDefinitions': [{'name': '描述分布', 'definition': '逐条COMET的分位数及固定分数区间计数。'}],
        'caveats': ['0.7和0.8只是描述区间边界，不代表人工判定的及格线。',
                    'DeepSeek的逐条分布来自原固定单轮，不能与十轮平均分布混称。'],
        'executedAt': result['created_utc']},
        'rows': distributions, 'columns': ['model', 'records', 'mean', 'p10', 'below_0_7', 'below_0_8'],
        'preview': {'kind': 'aggregate', 'note': '200条完整分数的描述统计。', 'totalRows': 5},
        'methods': [{'language': 'calculation', 'code': 'mean = sum(scores) / 200; below_0_7 = count(score < 0.7); below_0_8 = count(score < 0.8); p10 = linear-interpolated 10th percentile'}]}]},
    {'id': 'absolute-interpretation', 'title': 'COMET绝对值的解释范围', 'queries': [{
        'id': 'comet-primary-docs', 'summary': 'wmt22-comet-da输出0至1的质量估计，结合源文和参考译文；跨语料及配置的分数比较存在限制。',
        'source': {'label': 'COMET官方说明与原始研究',
        'links': [{'label': 'COMET FAQ', 'url': 'https://unbabel.github.io/COMET/html/faqs.html'},
                  {'label': 'wmt22-comet-da模型卡', 'url': 'https://huggingface.co/Unbabel/wmt22-comet-da'},
                  {'label': 'Pitfalls and Outlooks in Using COMET', 'url': 'https://aclanthology.org/2024.wmt-1.121/'}],
        'caveats': ['本项目尚未用独立人工判定把分数校准成通过率或译后编辑成本。']}}]}]}
(DIR / 'additional-sources.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'score_ledger_rows': len(inventory), 'differences': differences,
                  'distributions': distributions}, ensure_ascii=False))
