"""Read back preregistered CPU evidence and freeze new execution files once."""
import ast
from error_token_ul_support_v2_20261009 import *

def main():
    from error_span_anchor_support_20261009 import check_frozen as parent
    parent();cfg=read(PROTOCOL);pre=read(PREREG)
    audit=read(QUEUE/'cpu-independent-audit.json');assert audit['status']=='PASS';verify(audit['inputs'])
    boundary=read(QUEUE/'boundary-supplement.json');assert boundary['status']=='PASS'
    verify([cfg['preregistered_protocol'],cfg['training_order'],cfg['focus_masks'],pre['source_pairs'],*pre['frozen_data']])
    pairs=read(pre['source_pairs']['path']);maskrows=read(cfg['focus_masks']['path'])['rows']
    byid={p['segment_id']:p for p in pairs};masks={m['segment_id']:m['mask'] for m in maskrows}
    assert len(pairs)==len(masks)==61
    assert read(QUEUE/'plan.json')['protocol']['sha256']==sha(PREREG)
    order=read(cfg['training_order']['path']);exposures=[byid[s] for s in order['ids']]
    assert exposures==(pairs*2)[:88] and len(order['groups'])==44
    assert sum(bool(v) for v in masks.values())==4 and sum(map(len,masks.values()))==6
    for p,m in zip(pairs,maskrows):
        assert p['segment_id']==m['segment_id']
        assert [p[k] for k in ['source','project_target','rejected_candidate']]==[m[k] for k in ['original_source','original_project_target','original_rejected']]
    actual=dict(chosen=sum(p['chosen_target_tokens'] for p in exposures),rejected=sum(p['rejected_target_tokens'] for p in exposures),
        local_token_exposures=sum(len(masks[p['segment_id']]) for p in exposures),
        local_item_exposures=sum(bool(masks[p['segment_id']]) for p in exposures),
        extra_serialized_tokens=sum(len(p['rejected_tokens']) for p in exposures if masks[p['segment_id']]),
        extra_actual_model_input_tokens=sum(len(p['rejected_tokens'])-1 for p in exposures if masks[p['segment_id']]))
    assert all(v==pre['budget'][k] for k,v in actual.items())
    scripts=sorted((ROOT/'scripts').glob('*error_token_ul*v2_20261009.py'))+[Path(__file__)]
    assert len(scripts)==14
    for p in scripts:
        tree=ast.parse(p.read_text(),filename=str(p))
        for node in ast.walk(tree):
            if isinstance(node,ast.ImportFrom) and node.module and 'error_token_ul' in node.module:
                assert (ROOT/'scripts'/(node.module+'.py')).exists(),node.module
        for token in ['error_token_ul_native_v2_valid','focus_nll','==60','==3377','==3367']:
            assert p.name.startswith('prepare_') or token not in p.read_text(),(p,token)
    inputs=[item(p) for p in [PROTOCOL,PREREG,QUEUE/'plan.json',QUEUE/'cpu-independent-audit.json',QUEUE/'boundary-supplement.json',Path(cfg['training_order']['path']),Path(cfg['focus_masks']['path']),ROOT/cfg['reference_cache_source']]]+cfg['frozen_data']
    save(QUEUE/'implementation-cpu-audit.json',dict(status='PASS',utc=utc(),inputs=inputs,scripts=[item(p) for p in scripts],
        budgets=actual,previous_complete61_tokenization_verified=True,all61_original_dictionaries=True,fixed88_order=True,
        technical_GPU_gate='NOT_RUN',formal_updates=0),exclusive=True)
    files={f['path']:f for f in inputs+[item(p) for p in scripts]+[item(QUEUE/'implementation-cpu-audit.json')]}
    save(QUEUE/'freeze.json',dict(utc=utc(),files=list(files.values()),parent_chain='error_span_anchor_support_20261009.check_frozen'),exclusive=True)
    check_frozen();print(dict(status='EXECUTION_FROZEN_CPU_PASS_GPU_NOT_RUN',files=len(files),budget=actual))

if __name__=='__main__':main()
