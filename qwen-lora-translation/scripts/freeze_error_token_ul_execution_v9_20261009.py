"""Freeze a numerical repair, preserving all zero-update predecessor attempts."""
import ast
from error_token_ul_support_v9_20261009 import *

def main():
    from error_token_ul_support_v2_20261009 import check_frozen as old_check
    old_check();cfg=read(PROTOCOL);pre=read(PREREG)
    oldpre=read(ROOT/'configs/error_token_ul_v2_20261009.json')
    for k in ['initializer','initializer_sha256','base_model','rank','layers','scale','learning_rate','DPO_beta','local_alpha','steps','seed','training_order','source_pairs','focus_masks','reference_cache_source','reference_cache_sha256']:
        assert pre[k]==oldpre[k],k
    for k,v in oldpre['budget'].items():assert pre['budget'][k]==v,k
    assert cfg['budget']==pre['budget']
    oldq=ROOT/'reports/error-token-ul-v2-queue-20261009'
    cpu=read(oldq/'cpu-independent-audit.json');assert cpu['status']=='PASS';verify(cpu['inputs'])
    boundary=read(oldq/'boundary-supplement.json');assert boundary['status']=='PASS'
    diag=ROOT/'reports/error-token-ul-cpu64-v9-20261009';result=read(diag/'summary.json')
    assert result['status']=='ALL4_NUMERICAL_PROBES_PASS_NOT_FORMAL_TRAINING' and result['formal_updates']==0
    verify(result['files'])
    for f in result['files']:
        g=read(f['path']);assert g['status']=='PASS' and g['gradient_tensor_count']==496
        assert g['gradient_max_absolute_difference']==g['gradient_relative_L2']==0 and g['loss_difference']<1e-12
    pairs=read(pre['source_pairs']['path']);assert len(pairs)==61
    order=read(pre['training_order']['path']);assert order['ids']==[p['segment_id'] for p in (pairs*2)[:88]]
    history=[]
    dirs=['error-token-ul-numerics-v3-20261009','error-token-ul-centered-v4-20261009']+[f'error-token-ul-cpu64-v{v}-20261009' for v in range(5,10)]
    for name in dirs:
        d=ROOT/'reports'/name;assert d.exists()
        history.append(dict(directory=str(d.relative_to(ROOT)),formal_updates=0,
            outcome='PASS_ALL4' if name.endswith('v9-20261009') else 'NUMERICAL_DIAGNOSTIC_OR_TECHNICAL_FAILURE_NOT_QUALITY_RESULT',
            files=[item(p) for p in sorted(d.rglob('*')) if p.is_file()]))
    save(QUEUE/'numerical-history.json',dict(utc=utc(),trials=history,formal_updates=0,
        missing_prior_tensor_note='v5 runtime dtype failure and v8 forward-point assertion preserved all full input pairs and unchanged initializer; partial intermediate gradients were not serialized before those runtime exceptions. v9 stores full4 source-point logits and gradients of passing audit.'),exclusive=True)
    scripts=sorted((ROOT/'scripts').glob('*error_token_ul*v9_20261009.py'))
    assert len(scripts)==12
    for p in scripts:
        t=ast.parse(p.read_text(),filename=str(p))
        for n in ast.walk(t):
            if isinstance(n,ast.ImportFrom) and n.module and 'error_token_ul' in n.module:
                assert (ROOT/'scripts'/(n.module+'.py')).exists()
    inputs=[item(p) for p in [PROTOCOL,PREREG,QUEUE/'plan.json',QUEUE/'numerical-history.json',oldq/'cpu-independent-audit.json',oldq/'boundary-supplement.json',Path(cfg['training_order']['path']),Path(cfg['focus_masks']['path']),ROOT/cfg['reference_cache_source'],diag/'summary.json']]+cfg['frozen_data']
    inputs += [item(p) for p in diag.glob('*.npz')]
    save(QUEUE/'implementation-cpu-audit.json',dict(status='PASS',utc=utc(),inputs=inputs,scripts=[item(p) for p in scripts],
        same61_and88_order=True,source_boundary='reused exact frozen61 CPU ID/group/NFKC audit; challenge body not opened',
        budgets=cfg['budget'],four_case_UL_probe_pass=True,full_combination_and_reload_gate='NOT_RUN',formal_updates=0),exclusive=True)
    files={f['path']:f for f in inputs+[item(p) for p in scripts]+[item(QUEUE/'implementation-cpu-audit.json')]}
    save(QUEUE/'freeze.json',dict(utc=utc(),files=list(files.values()),parent_chain='error_token_ul_support_v2_20261009.check_frozen'),exclusive=True)
    check_frozen();print(dict(status='REPAIR_FROZEN_FULL_GATE_PENDING',files=len(files),formal_updates=0))

if __name__=='__main__':main()
