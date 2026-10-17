"""A finite final round; not an automation, monitor, or recurring scheduler."""
import os,subprocess,traceback
from final_relation_support_20261009 import *
def main():
    check_frozen();s=read(QUEUE/'state.json');assert s['stage']=='FROZEN_READY_NOT_RUN'
    assert not Path('/home/researcher/.codex/automations/automation-2/automation.toml').exists()
    s.update(pid=os.getpid(),started_utc=utc());save(QUEUE/'state.json',s)
    steps=[('training',MLX,'run_final_relation_sft_20261009.py',[]),('training_audit',MLX,'audit_final_relation_sft_20261009.py',['--training-only']),('decode_dev',MLX,'decode_final_relation_sft_20261009.py',['--arm','sft','--split','dev200']),('score_dev',EVAL,'analyze_final_relation_sft_20261009.py',['--split','dev200']),('decode_regression',MLX,'decode_final_relation_sft_20261009.py',['--arm','sft','--split','regression300']),('score_regression',EVAL,'analyze_final_relation_sft_20261009.py',['--split','regression300']),('full_audit',EVAL,'audit_final_relation_sft_20261009.py',[])]
    for stage,python,script,args in steps:
        s.update(stage=stage,stage_started_utc=utc());save(QUEUE/'state.json',s)
        with (QUEUE/f'{stage}.log').open('x') as f:
            p=subprocess.Popen([python,str(ROOT/'scripts'/script),*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
            s.update(child_pid=p.pid);save(QUEUE/'state.json',s);print(dict(stage=stage,child_pid=p.pid),flush=True);code=p.wait()
        s.update(child_pid=None,last_exit_code=code);save(QUEUE/'state.json',s);assert code==0,(stage,code);check_frozen()
    save(REPORT/'summary.json',dict(status='COMPUTED_AND_INDEPENDENTLY_AUDITED',scope=read(PROTOCOL)['scope'],splits={x:read(REPORT/f'{x}.summary.json') for x in ['dev200','regression300']},dev_selection=read(REPORT/'dev-selection.json'),full_new_outputs=500,final_round=True,new_API_calls=0),exclusive=True)
    s.update(stage='COMPUTE_AUDIT_COMPLETE_REVIEW_AND_ARCHIVE_PENDING',pid=None,finished_utc=utc());save(QUEUE/'state.json',s)
if __name__=='__main__':
    try:main()
    except BaseException:
        (QUEUE/'queue-failure.txt').write_text(traceback.format_exc());s=read(QUEUE/'state.json');s.update(stage='FAILED',pid=None,failed_utc=utc());save(QUEUE/'state.json',s);raise
