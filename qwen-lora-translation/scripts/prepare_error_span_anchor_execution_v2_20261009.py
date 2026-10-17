"""Freeze implementation and independently reproduce all61 CPU inputs and masks."""
import ast
from error_span_anchor_support_20261009 import *

def main():
    from deployment_priority_support_20261009 import check_frozen as parent_check
    parent_check();cfg=read(PROTOCOL);pre=read(PREREG)
    assert '|trim' in (Path(cfg['base_model'])/'chat_template.jinja').read_text()
    verify([cfg['preregistered_protocol'],*pre['inputs']]);verify(cfg['frozen_data'])
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    pairs=read(PACKAGE/'preference-pairs.json');canon=serialize_data(PACKAGE,tok,'train_sft')
    valid=serialize_data(PACKAGE,tok,'valid');assert len(pairs)==len(canon)==61 and len(valid)==200
    mapping_path=Path(read(cfg['focus_masks']['path'])['source']['path'])
    mapping={r['segment_id']:r for r in read(mapping_path)['rows'] if r['arm']=='chosen'}
    mask_rows=read(cfg['focus_masks']['path'])['rows'];masks={r['segment_id']:r['mask'] for r in mask_rows}
    assert len(mask_rows)==61 and len(mapping)==8
    for p,c,m in zip(pairs,canon,mask_rows):
        assert p['segment_id']==c['segment_id']==m['segment_id']
        assert p['chosen_tokens']==c['tokens'] and p['prefix']==c['prefix'] and p['chosen_target_tokens']==c['target_tokens']
        assert (p['source'],p['project_target'])==(m['original_source'],m['original_project_target'])
        assert p['chosen_tokens'][:p['prefix']]==p['rejected_tokens'][:p['prefix']]
        assert tok.decode(p['chosen_tokens'][p['prefix']:],skip_special_tokens=False)==p['project_target'].strip()+'<|im_end|>\n'
        assert tok.decode(p['rejected_tokens'][p['prefix']:],skip_special_tokens=False)==p['rejected_candidate'].strip()+'<|im_end|>\n'
        if m['mask']:
            row=mapping[p['segment_id']]
            assert p['chosen_tokens']==row['tokens'] and p['prefix']==row['prefix']
            assert m['mask']==row['span_token_indices']
            assert all(0<=i<p['chosen_target_tokens']-2 for i in m['mask'])
        else:assert p['segment_id'] not in mapping
    order=read(cfg['training_order']['path']);by_id={p['segment_id']:p for p in pairs}
    exposures=[by_id[s] for s in order['ids']];assert exposures==(pairs*2)[:88]
    assert order['groups']==[[p['segment_id'] for p in exposures[i:i+2]] for i in range(0,88,2)]
    budgets=dict(chosen=sum(p['chosen_target_tokens'] for p in exposures),rejected=sum(p['rejected_target_tokens'] for p in exposures),
        focus_tokens=sum(len(masks[p['segment_id']]) for p in exposures),unique_focus_tokens=sum(map(len,masks.values())),
        focus_exposures=sum(bool(masks[p['segment_id']]) for p in exposures),
        extra_serialized=sum(len(p['chosen_tokens']) for p in exposures if masks[p['segment_id']]),
        extra_model_inputs=sum(len(p['chosen_tokens'])-1 for p in exposures if masks[p['segment_id']]))
    assert budgets==dict(chosen=7961,rejected=7788,focus_tokens=60,unique_focus_tokens=52,focus_exposures=10,extra_serialized=3377,extra_model_inputs=3367)
    parent_audit=ROOT/'reports/deployment-round2-v2-queue-20261008/data-preflight.json'
    audit=read(parent_audit);assert audit['status']=='PASS'
    for name in ['dev200','exposed_regression300']:assert not any(audit['isolation'][name]['checks'].values())
    assert audit['isolation']['challenge_identity_only']['body_read'] is False
    paths=sorted((ROOT/'scripts').glob('*error_span_anchor*20261009.py'))
    assert len(paths)>=11
    for p in paths:ast.parse(p.read_text(),filename=str(p))
    inherited=read(ROOT/'reports/deployment-priority-queue-20261009/freeze.json')['files']
    # Parents independently verify their complete dependency chains; retain direct current files as well.
    inputs=[item(p) for p in [PROTOCOL,PREREG,mapping_path,parent_audit,Path(cfg['training_order']['path']),Path(cfg['focus_masks']['path']),ROOT/cfg['reference_cache_source']]]+cfg['frozen_data']
    save(QUEUE/'implementation-cpu-audit.json',dict(status='PASS',utc=utc(),full61_tokenized_and_complete_dictionary_checked=True,
        fixed88_order=True,masks_exact_completed_diagnostic=True,budgets=budgets,
        inherited_source_isolation='same61 data hash; prior ID/group/normalized-source audit verified; not newly sampled',
        challenge_body_opened=False,formal_updates=0,GPU_probes='NOT_RUN',inputs=inputs,scripts=[item(p) for p in paths]),exclusive=True)
    frozen={f['path']:f for f in inputs+[item(p) for p in paths]+[item(QUEUE/'implementation-cpu-audit.json')]}
    save(QUEUE/'freeze.json',dict(utc=utc(),files=list(frozen.values()),parent_chain='deployment_priority_support_20261009.check_frozen'),exclusive=True)
    check_frozen();print({'status':'CPU_PASS_GPU_NOT_RUN','budgets':budgets,'frozen_files':len(frozen)})

if __name__=='__main__':main()
