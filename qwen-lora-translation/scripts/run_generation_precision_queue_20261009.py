"""Bounded serial queue: four precision replays and a read-only CPU audit."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/generation-precision-path-20261009'
MLX='/home/researcher/venvs/mlx-vlm/bin/python'
CPU='/home/researcher/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x,exclusive=False):
    with Path(p).open('x' if exclusive else 'w') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def utc():return datetime.now(timezone.utc).isoformat()
def main():
    lock=(OUT/'queue.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert not (OUT/'execution-freeze.json').exists(),'No duplicate execution; preserve previous attempt.'
    plan=read(OUT/'plan.json');archive=read(plan['workbook_before_GPU'])
    assert archive['status']=='PASS' and sha(archive['main'])==archive['sha256']
    assert read(OUT/'cpu-independent-audit.json')['status']=='PASS_CPU_ONLY_GPU_NOT_RUN'
    files=[Path(__file__),ROOT/'scripts/run_generation_precision_path_20261009.py',ROOT/'scripts/audit_generation_precision_path_20261009.py',ROOT/'scripts/audit_generation_precision_inputs_20261009.py',OUT/'plan.json',OUT/'inputs.json',OUT/'cpu-independent-audit.json',Path(plan['workbook_before_GPU'])]
    save(OUT/'execution-freeze.json',{'utc':utc(),'files':[{'path':str(p),'sha256':sha(p)} for p in files],'conditions':plan['conditions'],'scope':'Forced historical complete token trajectories; no free generated translations, no optimizer.'},True)
    begun=time.monotonic()
    for index,condition in enumerate(plan['conditions']):
        if index:assert read(OUT/'native_tf32_1/complete.json')['status']=='COMPLETE_INDEPENDENT_AUDIT_PENDING'
        log=OUT/(condition['key']+'.log')
        with log.open('x') as f:
            child=subprocess.Popen([MLX,str(ROOT/'scripts/run_generation_precision_path_20261009.py'),'--condition',condition['key']],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
            save(OUT/'state.json',{'status':'RUNNING_CACHE_REPLAY','utc':utc(),'pid':os.getpid(),'child_pid':child.pid,'condition':condition['key'],'completed_conditions':index,'optimizer_updates':0,'new_translations':0})
            print(json.dumps({'condition':condition['key'],'pid':child.pid}),flush=True)
            code=child.wait()
        if code:raise RuntimeError(condition['key']+' failed; full log retained '+str(log))
    with (OUT/'independent-audit.log').open('x') as f:
        result=subprocess.run([CPU,str(ROOT/'scripts/audit_generation_precision_path_20261009.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    assert result.returncode==0,'Independent CPU audit failed; preserve complete logs.'
    assert read(OUT/'independent-audit.json')['status']=='PASS'
    save(OUT/'state.json',{'status':'COMPUTE_AUDIT_COMPLETE_REVIEW_ARCHIVE_PENDING','utc':utc(),'pid':None,'child_pid':None,'GPU_sequences':32,'optimizer_updates':0,'new_translations':0,'seconds':time.monotonic()-begun})
    print('COMPLETE32_AND_CPU_AUDIT_PASS_REVIEW_ARCHIVE_PENDING',flush=True)
if __name__=='__main__':
    try:main()
    except BaseException:
        path=OUT/f'queue-failure-{time.time_ns()}.txt';path.write_text(traceback.format_exc())
        save(OUT/'state.json',{'status':'FAILED','utc':utc(),'pid':None,'child_pid':None,'failure':str(path),'optimizer_updates':0,'new_translations':0})
        raise
