"""Run two frozen-point diagnostics serially in separate GPU processes."""
from pathlib import Path
import subprocess,os,json,hashlib,datetime,traceback
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/ul-gradient-contribution-20261009'
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    freeze=read(OUT/'execution-freeze.json')
    for f in freeze['files']:assert hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256']
    state=read(OUT/'state.json');assert state['status']=='CPU_PREPARED_RUNNER_NOT_YET_RUN'
    assert not (OUT/'G750').exists() and not (OUT/'UL44').exists()
    state.update(status='RUNNING_ZERO_UPDATE_DIAGNOSTIC',pid=os.getpid(),utc=utc(),completed_points=[])
    write(OUT/'state.json',state)
    for key in ['G750','UL44']:
        with (OUT/(key+'.log')).open('x') as log:
            child=subprocess.Popen(['/home/researcher/venvs/mlx-vlm/bin/python','-u',str(ROOT/'scripts/diagnose_ul_gradient_contribution_20261009.py'),'--point',key],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            state.update(active_point=key,child_pid=child.pid,utc=utc());write(OUT/'state.json',state)
            assert child.wait()==0,'Frozen-point diagnostic failed: '+key
        result=read(OUT/key/'result.json');assert result['optimizer_updates']==0
        state['completed_points'].append(key);state.update(gradient_sets_completed=sum(read(OUT/p/'result.json')['gradient_sets'] for p in state['completed_points']),utc=utc());write(OUT/'state.json',state)
    state.update(status='RAW_GRADIENTS_COMPLETE_CPU_AUDIT_PENDING',active_point=None,child_pid=None,utc=utc());write(OUT/'state.json',state)
if __name__=='__main__':
    try:main()
    except BaseException:
        (OUT/'failure.txt').write_text(traceback.format_exc());s=read(OUT/'state.json');s.update(status='FAILED',utc=utc());write(OUT/'state.json',s);raise
