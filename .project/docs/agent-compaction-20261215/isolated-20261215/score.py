"""Summarize DSH timings and score exact packet, recall and final cells. No model calls."""
from pathlib import Path
import re,subprocess,json,statistics,sys,math,collections
root=Path(__file__).resolve().parent
def parse(s):
 s=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',s.strip(),flags=re.I)
 try:return json.loads(s)
 except ValueError:return None
def cell(a,i,j):
 return a[i][j] if isinstance(a,list) and len(a)>i and isinstance(a[i],list) and len(a[i])>j else None
def eq(a,b):
 return type(a)!=bool and a==b
def score(a):
 gold=a['gold'];answers=[parse(s) for s in a['answers']]
 original=answers[:6]; recall,final=answers[6:]
 def flags(grid,n):
  return [[int(eq(cell(grid,i,j),gold[i][j])) for j in range(n)] for i in range(6)]
 def cnt(grid):return sum(map(sum,grid))
 early=flags(original,3); memory=flags(recall,3); review=flags(final,4)
 lost=[[i+1,j+1] for i in range(6) for j in range(3) if early[i][j] and not memory[i][j]]
 fixed=[[i+1,j+1] for i in range(6) for j in range(3) if not memory[i][j] and review[i][j]]
 reads=a['tools']
 def readturn(turn,file):
  return any(t['turn']==turn and file in t['args'] and not t.get('error',True) for t in reads)
 valid=readturn(1,'ticket.txt') and readturn(8,'policy.txt') and not any(t['turn']==7 for t in reads)
 strict=isinstance(final,list) and len(final)==6 and all(isinstance(r,list) and len(r)==4 for r in final)
 rework=sum(bool(re.search(r'batch[1-6]\.txt',t['args'])) and t['tool'] in ('read','grep','search') for t in reads)
 repeat=len(reads)-len(set((t['tool'],t['args']) for t in reads))
 return dict(extract=cnt(early),recall=cnt(memory),lost=lost,corrected=fixed,final_facts=sum(sum(r[:3]) for r in review),flags=sum(r[3] for r in review),final=cnt(review),protocol=valid,success=bool(strict and valid and cnt(review)==24),lookups=rework,repeats=repeat,tool_calls=len(reads))
def extract(folder):
 meta=json.loads((folder/'result.json').read_text())
 p=next((folder/'dsh/sessions').glob('*/*/*.zstd'))
 logs=[json.loads(l) for l in subprocess.check_output(['zstd','-dcq',p]).splitlines()]
 tools={}; main=[]; comp=[]; misc=collections.Counter()
 turn=0
 for row in logs:
  k=row['type']; d=row.get('data',{}); at=row.get('time'); u=d.get('usage') or {}
  if k=='turn/start':turn+=1
  if k=='step/start':start=at
  if k=='assistant/message':
   st=d.get('stream',[])
   first=next((q.get('time') for q in st if q.get('time')),None)
   main.append(dict(turn=turn,seq=row['seq'],input=u.get('inputTokens',0)+u.get('cacheReadTokens',0)+u.get('cacheWriteTokens',0),hit=u.get('cacheReadTokens',0),output=u.get('outputTokens',0),wait=(first-start)/1000 if first else None,elapsed=(at-start)/1000))
  if k=='compaction/start':c=dict(turn=turn,seq=row['seq']);cs=at
  if k=='compaction/summary':c.update(range=d.get('shadowedRange'),output=u.get('outputTokens'),input=u.get('inputTokens'),hit=u.get('cacheReadTokens'))
  if k=='compaction/end':c.update(seconds=(at-cs)/1000,error=d.get("error"));comp.append(c)
  if k=='tool/call':tools[d['callId']]=dict(turn=turn,tool=d.get('name'),args=str(d.get('arguments',''))[:500],seq=row['seq'])
  if k=='tool/result' and d['message']['toolCallId'] in tools:tools[d['message']['toolCallId']]['error']=bool(d['message'].get('isError'))
  if k in ('compaction/prune','assistant/attempt','session/title-llm-request'):misc[k]+=1
 assert turn==8,turn
 return dict(**meta,main=main,comp=comp,tools=list(tools.values()),other=dict(misc),gold=json.loads((root/'data'/meta['task']/'gold.json').read_text())['gold'],answers=[(folder/f'out{j}.txt').read_text().strip() for j in range(1,9)])
def total(x):
 m=x['main'];c=x['comp']; n=len(m)
 assert all(t['wait'] is not None for t in m)
 first=sum(t['wait'] for t in m); summary=sum(t['seconds'] for t in c)
 reset=[next((t['input'] for t in m if t['seq']>a['seq']),None) for a in c if 'range' in a]
 return dict(task=x['task'],threshold=x['threshold'],elapsed=round(sum(t['seconds'] for t in x['times']),3),summaries=len(reset),attempts=len(c),errors=sum(bool(a.get('error')) for a in c),summary_s=round(summary,3),wait_s=round(first,3),main_calls=n,mean_s=round((first+summary)/n,3),reset=reset,requests=x['requests_after_warmup'],other=x['other'],**score(x))
if __name__=='__main__':
 for p in sorted(root.glob('agent-*/result.json')):
  x=extract(p.parent);(p.parent/'numeric.json').write_text(json.dumps(x,ensure_ascii=False,indent=2));print(json.dumps(total(x)))
