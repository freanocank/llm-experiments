from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[2]
from collections import Counter
rows = [json.loads(line) for line in (ROOT/'data/processed/dataset.jsonl').read_text().splitlines() if line.strip()]
print('原始记录数:', len(rows))
print('唯一术语数:', len({r['term'] for r in rows}))
for condition, n in sorted(Counter(r['condition'] for r in rows).items()):
    print(condition, n)
record = next(r for r in rows if r['term']=='ace' and r['condition']=='cond2_gaming')
print('样例字段:')
print(json.dumps({k:record[k] for k in ['term','condition','sentence','cand_everyday','cand_gaming']}, ensure_ascii=False, indent=2))
