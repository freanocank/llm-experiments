"""Serial24 fresh derivatives plus2 declared verified frozen derivatives."""
from pathlib import Path
import os,subprocess,json,hashlib,datetime,traceback
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/ul-gradient-contribution-v3-20261009'
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    for f in read(OUT/'execution-freeze.json')['files']:assert hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256']
    s=read(OUT/'state.json');assert s['status']=='CPU_PREPARED_WITH2_REUSED_JOBS' and len(list(OUT.glob('job-*')))==2
    s.update(status='RUNNING_ZERO_UPDATE_DIAGNOSTIC',pid=os.getpid(),utc=utc());write(OUT/'state.json',s)
    for i in range(2,len(read(OUT/'jobs.json'))):
        with (OUT/f'job-{i:02}.log').open('x') as log:
            child=subprocess.Popen(['/home/researcher/venvs/mlx-vlm/bin/python','-u',str(ROOT/'scripts/diagnose_ul_gradient_contribution_v3_20261009.py'),'--job',str(i)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            s.update(active_job=i,child_pid=child.pid,utc=utc());write(OUT/'state.json',s)
            assert child.wait()==0,f'Failed diagnostic job{i}'
        assert read(OUT/f'job-{i:02}/result.json')['optimizer_updates']==0
        s.update(completed_jobs=i+1,new_jobs_completed=i-1,utc=utc());write(OUT/'state.json',s)
    s.update(status='RAW26_COMPLETE_CPU_AUDIT_PENDING',active_job=None,child_pid=None,utc=utc());write(OUT/'state.json',s)
if __name__=='__main__':
    try:main()
    except BaseException:
        (OUT/'failure.txt').write_text(traceback.format_exc());s=read(OUT/'state.json');s.update(status='FAILED',utc=utc());write(OUT/'state.json',s);raise
