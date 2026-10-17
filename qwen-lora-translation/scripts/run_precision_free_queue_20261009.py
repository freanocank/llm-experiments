"""Finite serial full-generation queue; no training or quality scoring."""
import fcntl,json,hashlib,subprocess,os,time,traceback
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/precision-free-generation-20261009';PY='/home/researcher/venvs/mlx-vlm/bin/python'
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def utc():return datetime.now(timezone.utc).isoformat()
def save(p,x,exclusive=False):
 with Path(p).open('x' if exclusive else 'w') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def main():
 lock=(Q/'queue.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert not (Q/'execution-freeze.json').exists(),'Keep old attempt, never duplicate.'
 plan=read(Q/'plan.json');assert read(plan['workbook_prerequisite'])['status']=='PASS'
 assert read(Q/'cpu-independent-audit.json')['status']=='PASS_CPU_ONLY_NO_NEW_GENERATION'
 files=[Path(__file__),ROOT/'scripts/run_precision_free_generation_20261009.py',ROOT/'scripts/audit_precision_free_generation_20261009.py',ROOT/'scripts/audit_precision_free_inputs_20261009.py',ROOT/'scripts/prepare_precision_free_review_20261009.py',Q/'plan.json',Q/'inputs.json',Q/'cpu-independent-audit.json',Path(plan['workbook_prerequisite'])]
 save(Q/'execution-freeze.json',{'utc':utc(),'files':[{'path':str(p),'sha256':sha(p)} for p in files],'expected_new_outputs':81,'baseline_outputs_reused':27},True)
 for i,key in enumerate(plan['new_condition_keys']):
  with (Q/(key+'.log')).open('x') as f:
   child=subprocess.Popen([PY,str(ROOT/'scripts/run_precision_free_generation_20261009.py'),'--condition',key],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
   save(Q/'state.json',{'status':'RUNNING_FULL_GENERATION','utc':utc(),'pid':os.getpid(),'child_pid':child.pid,'condition':key,'completed_conditions':i,'optimizer_updates':0,'COMET_calls':0,'API_calls':0});print(json.dumps({'condition':key,'pid':child.pid}),flush=True);code=child.wait()
  if code:raise RuntimeError(key+' failed; full output and error preserved.')
 with (Q/'independent-audit.log').open('x') as f:r=subprocess.run([PY,str(ROOT/'scripts/audit_precision_free_generation_20261009.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0
 assert read(Q/'independent-token-audit.json')['status']=='PASS_FULL_TOKENS_SEMANTIC_REVIEW_PENDING'
 with (Q/'prepare-review.log').open('x') as f:review=subprocess.run([PY,str(ROOT/'scripts/prepare_precision_free_review_20261009.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
 assert review.returncode==0
 save(Q/'state.json',{'status':'GENERATION_TOKEN_AUDIT_COMPLETE_SEMANTIC_REVIEW_AND_ARCHIVE_PENDING','utc':utc(),'pid':None,'child_pid':None,'new_outputs':81,'old_cached_outputs':27,'optimizer_updates':0,'COMET_calls':0,'API_calls':0});print('COMPLETE81_FULL_TOKEN_AUDIT_SEMANTICS_PENDING',flush=True)
if __name__=='__main__':
 try:main()
 except BaseException:
  p=Q/f'queue-failure-{time.time_ns()}.txt';p.write_text(traceback.format_exc());save(Q/'state.json',{'status':'FAILED','utc':utc(),'pid':None,'child_pid':None,'failure':str(p)});raise
