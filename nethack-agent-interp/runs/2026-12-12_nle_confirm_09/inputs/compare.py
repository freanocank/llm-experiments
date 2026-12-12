"""Require agreement of two independent scoring implementations."""
import subprocess,sys,json,ast
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def compare():
    log=subprocess.check_output([sys.executable,'-B',str(root/'inputs/audit.py')],cwd=root,text=True).splitlines()
    d=json.loads((root/'outputs/results.json').read_bytes())
    for r,z in zip(d['rooms'],log[:24],strict=True):
        q=json.loads(z)
        assert q['id']==r['id'] and q['delta']==r['delta']
        for k in q['actions']:
            assert q['actions'][k]==''.join(r['actions'][x+'_'+k][0].upper() for x in 'AB')
            assert q['correct'][k]==r['hits'][k]
    raw=ast.literal_eval(next(x[4:] for x in log if x.startswith('all ')))
    for x,y in zip(d['tests'],raw,strict=True):
        assert all(x[k]==y[k] for k in ['positive','negative','zero','p','holm'])
        assert x['passed']==y['pass']
    h=ast.literal_eval(next(x.split('orders ')[1] for x in log if x.startswith('Holm ranges ')))
    assert [list(x) for x in h]==[x['tie_ranges']['holm'] for x in d['tests']]
    print('PASS independent agreement, 240 actions, 48 paired room differences, both Holm tests, 24 tie orders')
if __name__=='__main__':compare()
