"""Use the exact v2 one-derivative runner with separately registered v3 resources."""
from pathlib import Path
import argparse,traceback
import diagnose_ul_gradient_contribution_v2_20261009 as implementation
from replay_pilot_support_20260927 import read,save,utc
implementation.OUT=Path(__file__).resolve().parents[1]/'reports/ul-gradient-contribution-v3-20261009'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--job',type=int,required=True);a=p.parse_args();assert a.job>=2
    try:implementation.main(a.job)
    except BaseException:
        d=implementation.OUT/f'job-{a.job:02}';d.mkdir(exist_ok=True);(d/'failure.txt').write_text(traceback.format_exc())
        s=read(d/'state.json') if(d/'state.json').exists() else {};s.update(status='FAILED',utc=utc(),optimizer_updates=0);save(d/'state.json',s);raise
