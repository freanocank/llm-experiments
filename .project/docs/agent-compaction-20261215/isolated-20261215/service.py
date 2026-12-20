"""Standalone local experiment process. Never rewrite the daily service configuration."""
import subprocess as sp,os,sys,time,json,urllib.request,signal,contextlib,shutil,socket,threading,hashlib
from pathlib import Path
base=Path(__file__).resolve().parent
home=Path.home()
runtime=home/'Models/.qwen4-runtime'
app=home/'Applications/oMLX.app/Contents/MacOS/omlx-cli'
model="Qwen4-35B-A3B-Uncensored-oQ4h-mtp"
port=18761
def rpc(route='/api/status',body=None,p=port,timeout=5):
 req=urllib.request.Request(f'http://127.0.0.1:{p}'+route,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
 return json.load(urllib.request.urlopen(req,timeout=timeout))
def system():
 return [int(sp.check_output(['sysctl','-n','kern.memorystatus_vm_pressure_level'])),int(sp.check_output(['memory_pressure','-Q']).split()[-1].rstrip(b'%'))]
def prepare():
 def idle():
  s=rpc(p=8081)
  return s['active_requests']==s['waiting_requests']==0 and not sp.run(['lsof','-nP','-iTCP:8081','-sTCP:ESTABLISHED'],capture_output=True).stdout
 with socket.socket() as sock:sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);sock.bind(('127.0.0.1',port))
 while not idle():print('daily service in use, waiting',flush=True);time.sleep(12)
 if rpc('/health',p=8081)['engine_pool']['loaded_count']:
  time.sleep(2)
  if not idle():raise RuntimeError('daily in use')
  print('unload idle resident model',rpc('/v1/models/'+model+'/unload',{},8081,45).get('status'),flush=True)
 for i in range(60):
  if not rpc('/health',p=8081)['engine_pool']['loaded_count'] and system()[0]==1:return
  time.sleep(2)
 raise RuntimeError('wait for normal memory')
@contextlib.contextmanager
def engine(folder,gib,agent=False):
 prepare(); work=folder/'server';work.mkdir(parents=True,exist_ok=False)
 s=json.loads((runtime/'settings.json').read_text())
 s={k:v for k,v in s.items() if k in ('version','server','model','memory','scheduler','cache','sampling','idle_timeout')}
 s['server'].update(port=port,host='127.0.0.1',server_aliases=['localhost','127.0.0.1'])
 s['cache'].update(hot_cache_max_size=f'{1024*gib}MB',hot_cache_only=True)
 (work/'settings.json').write_text(json.dumps(s,indent=2))
 shutil.copyfile(runtime/'model_settings.json',work/'model_settings.json')
 if agent:
  path=work/'model_settings.json'
  cfg=json.loads(path.read_text())
  cfg['models'][model].update(temperature=0.0,force_sampling=True)
  path.write_text(json.dumps(cfg,indent=2))
 env=dict(os.environ,HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TRANSFORMERS_OFFLINE='1')
 log=(work/'service.log').open('w')
 proc=sp.Popen([app,'serve','--host','127.0.0.1','--port',str(port),'--base-path',work,'--model-dir',runtime/'models','--max-concurrent-requests','1','--log-level','warning','--headless'],env=env,stdout=log,stderr=sp.STDOUT,cwd=work,start_new_session=True)
 done=threading.Event()
 def check():
  while not done.wait(5):
   try:
    level,avail=system(); daily=rpc('/health',p=8081)['engine_pool']['loaded_count']
    with (folder/'memory.csv').open('a') as f: print(time.strftime('%H:%M:%S'),level,avail,daily,sep=',',file=f)
    if daily or level>=4 or avail<8:
     print('yield to daily service or memory pressure',level,avail,daily,flush=True);proc.terminate();return
   except (OSError,ValueError):pass
 try:
  for i in range(120):
   if proc.poll() is not None:raise RuntimeError((work/'service.log').read_text()[-700:])
   try:h=rpc('/health')
   except OSError:time.sleep(1);continue
   assert h['default_model']==model and rpc()['total_requests']==0
   break
  else:raise RuntimeError('not ready')
  assert json.loads((work/'settings.json').read_text())['cache']['hot_cache_max_size']==s['cache']['hot_cache_max_size']
  threading.Thread(target=check,daemon=True).start()
  print('start',folder.name,gib,time.strftime('%H:%M:%S'),flush=True)
  yield proc
 finally:
  done.set()
  if proc.poll() is None:proc.terminate()
  try:proc.wait(18)
  except sp.TimeoutExpired:proc.kill();proc.wait()
  log.close()
if __name__=='__main__':
 os.umask(0o077)
 for ix,gib in enumerate([2,4,6,6,4,2],1):
  folder=base/f'cache-{ix}-{gib}'
  if (folder/'result.json').is_file():continue
  with engine(folder,gib):
   sp.run([sys.executable,'-u',base/'append_test.py'],cwd=folder,check=True,timeout=550)
   rows=[json.loads(x) for x in (folder/'prefill.jsonl').read_text().splitlines()]
   st=rpc()
   assert len(rows)==st['total_requests']==9 and sum(q['tokens'] for q in rows)==st['total_prompt_tokens']
   (folder/'result.json').write_text(json.dumps({k:st[k] for k in ['total_requests','total_prompt_tokens','total_cached_tokens','total_completion_tokens','version']}))
