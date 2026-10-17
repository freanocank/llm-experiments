#!/usr/bin/env python
"""Describe usable patching rows. Positive shift alone is not semantic recovery."""
from __future__ import annotations
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics as st

ROOT = Path(__file__).resolve().parent.parent


def summarize(rows, layer=None):
    counts = defaultdict(int)
    seen, valid = set(), []
    for r in rows:
        key = (r['term'], r['layer'], r['mode'])
        if key in seen:
            raise ValueError(f'Duplicate patch key: {key}')
        seen.add(key)
        if r.get('usable_layer') is not True:
            counts['unusable_or_unspecified_layer'] += 1
            continue
        if not all(isinstance(r.get(k), (float, int)) and math.isfinite(r[k])
                   for k in ('shift', 'margin', 'base_margin')):
            counts['nonfinite'] += 1
            continue
        valid.append(r)
    if not valid:
        return {'status': 'no_usable_rows', 'excluded': dict(counts), 'table': {}}
    grouped = defaultdict(list)
    for r in valid:
        grouped[(r['layer'], r['mode'])].append(r)
    table = {}
    for (level, mode), rr in sorted(grouped.items()):
        distances = [r['interv_dist_rel'] for r in rr if isinstance(r.get('interv_dist_rel'), (int, float)) and math.isfinite(r['interv_dist_rel'])]
        table.setdefault(str(level), {})[mode] = {
            'n': len(rr), 'mean_shift': st.mean(r['shift'] for r in rr),
            'mean_margin_after': st.mean(r['margin'] for r in rr),
            'mean_base_margin': st.mean(r['base_margin'] for r in rr),
            'positive_margin_count': sum(r['margin'] > 0 for r in rr),
            'mean_relative_distance': st.mean(distances) if distances else None,
        }
    selected = max(r['layer'] for r in valid) if layer is None else layer
    if str(selected) not in table:
        raise ValueError(f'请求层 {selected} 没有可用数据，不能退回不可用末层。')
    return {'status': 'descriptive_only', 'n_terms': len({r['term'] for r in valid}),
            'excluded': dict(counts), 'selected_layer': selected, 'table': table,
            'conclusion': '不根据原始 shift 排名或固定差值阈值判断因果。需同时检查语义输出、干预距离与位置匹配。'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tags', nargs='+', required=True)
    ap.add_argument('--layer', type=int, default=None)
    ap.add_argument('--output', default=str(ROOT/'results/repair_20260917/patching_summary.json'))
    args = ap.parse_args()
    results = {}
    for tag in args.tags:
        path = ROOT/'results/patching'/f'{tag}.jsonl'
        rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
        result = summarize(rows, args.layer)
        results[tag] = result
        print(tag, '排除', result['excluded'], '状态', result['status'])
        if result['table']:
            for mode, v in result['table'][str(result['selected_layer'])].items():
                print(f"  L{result['selected_layer']} {mode}: n={v['n']} shift={v['mean_shift']:+.3f} after={v['mean_margin_after']:+.3f} distance={v['mean_relative_distance']}")
        print('分数从负数变成零，不代表选对游戏义；本表不作机制结论。')
    out = Path(args.output)
    if out.resolve() == (ROOT/'results/patching/summary.json').resolve():
        raise ValueError('保留历史 summary.json；请写到修复后的新文件。')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
