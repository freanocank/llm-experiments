"""Execute the pre-specified paired tasks through the installed DSH headless CLI."""
from service import *
import re
jobs=[('train',57344),('term',104857),('train',65536),('term',65536),('train',104857),('term',57344)]
def session(home):
 logs=list((home/'sessions').glob('*/*/*.zstd'))
 if len(logs)!=1:raise RuntimeError('expected one session, found '+str(len(logs)))
 p=logs[0]
 return [json.loads(x) for x in sp.check_output(['zstd','-dcq',p]).splitlines()]
def run_one(ix,name,threshold,folder):
 src=base/'data'/name
 work=base/('agent-1-train-57344' if name=='train' else 'agent-2-term-104857')/'audit';work.mkdir(parents=True,exist_ok=False)
 dhome=folder/'dsh'
 for f in ['ticket.txt','policy.txt']:shutil.copyfile(src/f,work/f)
 patch=folder/'local.yml'
 ratio='0.80' if threshold==104857 else str(threshold/131072)
 config=(home/'Models/tools/local-qwen4/dsh-headless.yml').read_text().replace('127.0.0.1:8081',f'127.0.0.1:{port}').replace('thresholdRatio: 0.80',f'thresholdRatio: {ratio}')
 assert 'thresholdRatio: '+ratio in config and str(port) in config
 patch.write_text(config)
 env=dict(os.environ,DSH_HOME=str(dhome),LOCAL_MLX_API_KEY='local-only',DSH_PERMISSION_MODE='read-only')
 args=['/opt/homebrew/bin/dsh','--profile','headless','--patch',str(patch)]
 cfg=sp.check_output([*args,'--dump-config'],text=True,env=env,cwd=work,timeout=35)
 assert '127.0.0.1:18761/v1' in cfg and 'local-mlx' in cfg
 assert int(float(re.findall(r'thresholdRatio: ([0-9.]+)',cfg)[-1])*131072)==threshold
 with engine(folder,2,True) as proc:
  body=dict(model=model,messages=[dict(role='user',content='Return only OK')],temperature=0,reasoning_effort='off',max_tokens=8)
  rpc('/v1/chat/completions',body,timeout=150)
  sid=None;times=[]
  for num in range(1,9):
   if proc.poll()!=None:raise RuntimeError('isolated service stopped')
   if num<=6:shutil.copyfile(src/f'{num}.txt',work/f'batch{num}.txt')
   cmd=args+['--','--permission-mode','read-only','--approval-policy','never']+(['--session-id',sid] if sid else [])+['-']
   tic=time.monotonic()
   result=sp.run(cmd,env=env,input=(src/f'{num}.txt').read_text(),text=True,capture_output=True,cwd=work,timeout=650)
   elapsed=round(time.monotonic()-tic,3)
   (folder/f'out{num}.txt').write_text(result.stdout)
   (folder/f'err{num}.txt').write_text(result.stderr)
   times.append(dict(turn=num,seconds=elapsed,exit=result.returncode))
   (folder/'times.json').write_text(json.dumps(times))
   print(folder.name,'turn',num,elapsed,result.returncode,result.stdout[:190],result.stderr[-220:] if result.returncode else '',flush=True)
   if result.returncode:raise RuntimeError('headless failure')
   rows=session(dhome)
   sid=rows[0]['id']
   print('counts',rpc()['total_requests'],'summaries',sum(e['type']=='compaction/summary' for e in rows),flush=True)
  st=rpc()
  meta=dict(task=name,threshold=threshold,times=times,requests_after_warmup=st['total_requests']-1,version=st['version'])
  (folder/'result.json').write_text(json.dumps(meta,indent=2))

if __name__=='__main__':
 os.umask(0o077)
 for ix in (8,4,5,6):
  if sys.argv[1:] and str(ix) not in sys.argv[1:]:continue
  name,t=jobs[2 if ix==8 else ix-1]
  folder=base/f'agent-{ix}-{name}-{t}'
  if (folder/'result.json').exists():continue
  folder.mkdir(exist_ok=False)
  orig=base/('agent-1-train-57344' if name=='train' else 'agent-2-term-104857')/'audit'
  old=folder/'saved'
  orig.rename(old)
  try:run_one(ix,name,t,folder)
  finally:
   if orig.exists():orig.rename(folder/'audit')
   old.rename(orig)
