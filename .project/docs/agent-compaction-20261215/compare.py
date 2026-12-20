"""Recompute cache hit and first-text differences from the saved append sequences."""
from pathlib import Path
import json


root = Path(__file__).resolve().parent
def read(name):
    return [json.loads(s) for s in (root / name).read_text().splitlines()]

files = ('prefill.jsonl', 'cache4.jsonl', 'cache2-return.jsonl', 'cache4-repeat.jsonl')
runs = [read(f) for f in files]
assert [r['target'] for r in runs[0]] == [500,43500,44300,56500,57300,76500,77300,103900,104700]
assert all(len(run)==9 for run in runs)
for group in zip(*runs):
    assert len({(r['rows'],r['tokens'],r['target'],r['output']) for r in group})==1
    assert all(0<=r['hit']<=r['tokens'] and r['output']==96 for r in group)
print('Order: 2 GiB pilot / 4 GiB / 2 GiB return / 4 GiB concurrent (exploratory only)')
print('input   delta   hits | uncached | time to first text (s) | 4 GiB savings vs each 2 GiB run in seconds, excluding concurrent trial')
for i in [2,4,6,8]:
    q=[run[i] for run in runs]
    first=[r['first_s'] for r in q]

    print(q[0]['tokens'],q[0]['tokens']-runs[0][i-1]['tokens'],
          [r['hit'] for r in q], [r['tokens']-r['hit'] for r in q],
          first, [round(first[j]-first[1],3) for j in (0,2)])
for run in runs:
    n=sum(r['tokens'] for r in run[1:])
    h=sum(r['hit'] for r in run[1:])
    print('inputs, cached, uncached:', n,h,n-h,
          ' | sum first text (s), sum through stream end (s):',
          round(sum(r['first_s'] for r in run[1:]),3),
          round(sum(r['first_s']+r['tail_s'] for r in run[1:]),3))
