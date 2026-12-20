"""Export only bounded numerical and answer evidence, never the DSH sessions or server settings."""
from score import *
from alternate import normalize
import csv,hashlib,shutil
dest=root/'report';dest.mkdir(exist_ok=True)
def red(s):
 return s.replace(str(root),'$RUN').replace(str(Path.home()),'$HOME')
def dump(name,o):
 (dest/name).write_text(red(json.dumps(o,ensure_ascii=False,indent=2))+'\n')
def readlines(file):
 return [json.loads(line) for line in file.read_text().splitlines()]
def mem(d):
 return [[str(t),int(p),int(f),int(v)] for t,p,f,v in csv.reader((d/'memory.csv').open())]
cache=[]
for f in [*sorted(root.glob('cache-*/result.json')),*root.glob('ceiling-6/result.json')]:
 d=f.parent
 j=json.loads(f.read_text())
 obs=mem(d)
 assert all(t[3]==0 for t in obs)
 records=readlines(d/'prefill.jsonl')
 assert j['total_requests']==len(records)
 cache.append(dict(run=d.name,gb=int(d.name[-1]),metrics=j,lowest_free_pct=min(t[2] for t in obs),max_pressure=max(t[1] for t in obs),observations=records))
dump('cache.json',cache)
meta={}
for task in ('train','term'):
 meta[task]=json.loads((root/'data'/task/'gold.json').read_text())
dump('keys.json',meta)
runs=[];aborted=[]
for d in sorted(root.glob('agent-*-*')):
 if not (d/'result.json').exists():
  if d.name.split('-')[1] not in ['3','7']:continue
  stream=next((d/'dsh/sessions').glob('*/*/*.zstd'))
  events=[json.loads(x) for x in subprocess.check_output(['zstd','-dcq',stream]).splitlines()]
  start=next(e['time'] for e in events if e['type']=='turn/start')
  calls=[q for q in events if q['type']=='tool/call' and q['data']['turn']==1 and q['data']['name']=='grep']
  assert len({q['data']['arguments'] for q in calls})==1
  results=[q for q in events if q['type']=='tool/result' and q['data']['turn']==1 and q['data']['message']['toolCallId'] in {c['data']['callId'] for c in calls}]
  assert len({str(q['data']['message']['content']) for q in results})==1
  aborted.append(dict(run=d.name,success=False,intervention='stopped after identical search outputs before compaction',args=calls[0]['data']['arguments'],repeated_calls=len(calls),completed_identical_results=len(results),last_search_s=(results[-1]['time']-start)/1000,first_turn_compactions=sum(q['type']=='compaction/start' and q['data']['turn']==1 for q in events),observed_seconds=(events[-1]['time']-start)/1000))
  continue
 x=extract(d);x['run']=d.name;obs=mem(d)
 assert all(t[3]==0 for t in obs)
 x['max_pressure']=max(t[1] for t in obs)
 x['lowest_free_pct']=min(t[2] for t in obs)
 x['request_check']=x['requests_after_warmup']==len(x['main'])+len(x['comp'])
 runs.append(x)
dump('agent.json',runs);dump('stops.json',aborted)
for f in ['score.py','alternate.py','append_test.py','fixtures.py','plan.md','secondary.md','supplement.md','before-agent.sha256','capacity.py','service.py','matched.py','run_agent.py','retry.py']:
 shutil.copyfile(root/f,dest/f)
for x in runs:
 a=total(x)
 print(x['run'],a['elapsed'],a['attempts'],a['errors'],a['mean_s'],a['extract'],a['recall'],a['final'],a['success'],a['lookups'],x['request_check'])
