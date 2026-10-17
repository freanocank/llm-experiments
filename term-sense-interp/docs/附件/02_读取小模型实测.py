from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[2]
p = ROOT/'results/repair_20260917/dsh001/artifacts/dsh001_smoke_hf.jsonl'
rows = [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
print('来源: 0.5B float32 小规模测试；不是14B正式结果')
print('记录数:', len(rows))
for r in rows[:3]:
    print(r['term'], r['condition'], '答案位margin='+format(r['margin_readout'],'.6f'), '术语位margin='+format(r['margin_term'],'.6f'))
print('已记录的最大重建误差:', format(max(r['lens_error'] for r in rows),'.8f'))
