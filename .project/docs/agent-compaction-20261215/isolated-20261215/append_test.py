"""Measure an append-only synthetic prompt on the local model, without editing settings."""
import http.client, json, time, random, subprocess
from pathlib import Path
model="Qwen4-35B-A3B-Uncensored-oQ4h-mtp"
def post(path, obj):
 c=http.client.HTTPConnection('127.0.0.1',18761,timeout=160)
 c.request('POST',path,json.dumps(obj),{'Content-Type':'application/json'})
 r=c.getresponse()
 if r.status!=200: raise RuntimeError((r.status,r.read()[:200]))
 return r
rng=random.Random(1215)
rows=[f"Lot {i:05d} | batch {rng.randrange(0,100000):05d} | stock {rng.randrange(100,999)} units.\n" for i in range(9000)]
def prompt(n):
 s='Inventory series A15.\n'+''.join(rows[:n])+'\nList the first twenty lot records verbatim, one per line.'
 return dict(model=model,messages=[dict(role="user",content=s)],reasoning_effort="off")
def count(n):return json.load(post('/v1/tokenize',prompt(n)))['count']
def measure(target):
 n=round((target-intercept)/rate)
 length=count(n)
 assert abs(length-target)<100,(length,target,n)
 body=prompt(n)
 start=time.monotonic()
 r=post('/v1/chat/completions',dict(**body,temperature=0,max_tokens=96,stream=True,stream_options={'include_usage':True}))
 first=None; u={}
 for line in r:
  if not line.startswith(b'data:'): continue
  data=line[5:].strip()
  if data==b'[DONE]': break
  j=json.loads(data)
  if j.get('error'):raise ValueError(str(j['error'])[:120])
  if j.get('usage'):u=j['usage']
  if first is None and any(x.get('delta',{}).get('content') for x in j.get('choices',[])):first=time.monotonic()
 end=time.monotonic()
 result=dict(target=target,rows=n,tokens=u['prompt_tokens'],hit=u.get('prompt_tokens_details',{}).get('cached_tokens',0),output=u['completion_tokens'],first_s=round(first-start,3),tail_s=round(end-first,3))
 print(result,flush=True)
 with open('prefill.jsonl','a') as f:print(json.dumps(result),file=f)
if __name__=='__main__':
 if Path('prefill.jsonl').exists():raise SystemExit('Use a fresh output folder')
 intercept=count(0);rate=(count(500)-intercept)/500
 for t in [500,43500,44300,56500,57300,76500,77300,103900,104700]:
  level=int(subprocess.check_output(['sysctl','-n','kern.memorystatus_vm_pressure_level']))
  if level>=4:break
  measure(t)
