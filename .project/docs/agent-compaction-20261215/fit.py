"""Recompute the pilot estimates from saved numeric observations only."""
import json, statistics as st, math
from pathlib import Path
base=Path(__file__).resolve().parent
obj=json.loads((base/'timing.json').read_text())
rows=obj['rows']
def fit(rows):
 points=[(r[1]/1000,r[4]) for r in rows if r[2]==38912]
 b=st.median((y-v)/(x-u) for x,y in points for u,v in points if x>u)
 a=st.median(y-b*x for x,y in points)
 return a,b
a,b=fit(rows)
def estimate(r,k,g,b):
 n=math.sqrt(2*k/(b*g))
 def cost(n):return k/n+b*g*(n-1)/2
 j=min([max(1,math.floor(n)),math.ceil(n)],key=cost)
 return dict(reset=r,cost=k,growth=g,slope=b,n=n,integer=j,threshold=r+g*n,average=cost(n))
cycles=obj['compaction_end_seq_seconds']; periods=[]
for (lo,duration),(hi,_) in zip(cycles,cycles[1:]+[[593,0]]):
 block=[r for r in rows if lo<r[0]<hi]
 reset=block[0][1]/1000
 growth=(block[-1][1]-block[0][1])/1000
 premium=duration+block[0][4]-(a+b*reset)
 periods.append((reset,premium,growth,len(block)-1))
 print('period',estimate(reset,premium,growth/(len(block)-1),b))
r,k,d,m=map(sum,zip(*periods))
result=estimate(r/len(periods),k/len(periods),d/m,b)
print('pooled',result,'intercept',a)
print('by segment',[round(fit([r for r in rows if lo<r[0]<hi])[1],4) for lo,hi in [(0,372),(376,509),(512,593)]])
if (base/'prefill.jsonl').exists():
 probes=[json.loads(l) for l in (base/'prefill.jsonl').read_text().splitlines()][2::2]
 if len(probes)==4:
  points=[[0,q['tokens'],q['hit'],q['output'],q['first_s']] for q in probes]
  c0,c1=fit(points)
  print('changing slope only',estimate(result['reset'],result['cost'],result['growth'],c1))
