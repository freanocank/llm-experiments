"""Independent CPU tokenization and mask check; imports no MLX model."""
from pathlib import Path
import json,hashlib,copy,unicodedata,re
from collections import Counter
from datetime import datetime,timezone
from transformers import AutoTokenizer

ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/error-token-ul-v2-queue-20261009'
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
P=ROOT/'configs/error_token_ul_v2_20261009.json';cfg=read(P)
data=ROOT/cfg['package'];pairs=read(Path(cfg['source_pairs']['path']));assert len(pairs)==61
files=cfg['frozen_data']+[cfg['training_order'],cfg['source_pairs'],cfg['focus_masks']]+cfg['evidence']
for f in files:assert sha(f['path'])==f['sha256'],f['path']
ref=ROOT/cfg['reference_cache_source'];assert sha(ref)==cfg['reference_cache_sha256'];rc=read(ref)
assert len(rc['rows'])==61 and read(rc['pairs']['path'])==pairs and sha(rc['parent']['path'])==cfg['initializer_sha256']
tokenizer=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
canon=[json.loads(x) for x in (data/'canonical/train_sft.jsonl').read_text().splitlines()]
conversations=[json.loads(x)['messages'] for x in (data/'training/sft/train.jsonl').read_text().splitlines()]
kwargs=read(data/'prompt.json')['chat_template_kwargs'];masks=read(cfg['focus_masks']['path'])['rows'];assert len(masks)==61
maskidx={r['segment_id']:r for r in masks}
for p,c,msg in zip(pairs,canon,conversations):
    sid=p['segment_id'];m=maskidx[sid]
    assert c['segment_id']==sid and c['source']==p['source'] and c['target']==p['project_target']
    assert [m[k] for k in ['original_source','original_project_target','original_rejected']]==[p[k] for k in ['source','project_target','rejected_candidate']]
    prefix=tokenizer.apply_chat_template(msg[:-1],tokenize=True,return_dict=False,add_generation_prompt=True,**kwargs)
    assert len(prefix)==p['prefix']
    for arm,target in [('chosen','project_target'),('rejected','rejected_candidate')]:
        copied=copy.deepcopy(msg);copied[-1]['content']=p[target]
        full=tokenizer.apply_chat_template(copied,tokenize=False,add_generation_prompt=False,**kwargs)
        enc=tokenizer(full,add_special_tokens=False,return_offsets_mapping=True)
        assert enc['input_ids']==p[arm+'_tokens'] and enc['input_ids'][:len(prefix)]==prefix
        assert len(enc['input_ids'])-len(prefix)==p[arm+'_target_tokens']
        if arm=='rejected' and m['mask']:
            completion=tokenizer.decode(p['rejected_tokens'][len(prefix):],skip_special_tokens=False)
            assert completion==p[target].strip()+'<|im_end|>\n'
            start=len(full)-len(completion)+completion.index(m['core_text']);end=start+len(m['core_text'])
            indices=[j-len(prefix) for j,(a,b) in enumerate(enc['offset_mapping']) if a<end and b>start]
            assert indices==m['mask'] and start==m['full_char_start'] and end==m['full_char_end']
            pos=[len(prefix)+i for i in indices];lo=min(enc['offset_mapping'][j][0] for j in pos);hi=max(enc['offset_mapping'][j][1] for j in pos)
            assert full[lo:hi]==m['actual_overlapping_text']
            assert [p['rejected_tokens'][j] for j in pos]==m['target_token_ids']
            assert all(0<=i<p['rejected_target_tokens']-2 for i in indices)
            assert not set(m['target_token_ids'])&set(tokenizer.all_special_ids)
order=read(cfg['training_order']['path']);assert order['ids']==[p['segment_id'] for p in (pairs*2)[:88]]
assert order['groups']==[order['ids'][i:i+2] for i in range(0,88,2)]
byid={p['segment_id']:p for p in pairs};seq=[byid[s] for s in order['ids']]
assert cfg['budget']['unique_local_tokens']==sum(len(m['mask']) for m in masks)==6
assert cfg['budget']['local_token_exposures']==sum(len(maskidx[p['segment_id']]['mask']) for p in seq)==7
assert cfg['budget']['local_item_exposures']==sum(bool(maskidx[p['segment_id']]['mask']) for p in seq)==5
assert cfg['budget']['extra_actual_model_input_tokens']==sum(len(p['rejected_tokens'])-1 for p in seq if maskidx[p['segment_id']]['mask'])==1624
assert sum(p['chosen_target_tokens'] for p in seq)==7961 and sum(p['rejected_target_tokens'] for p in seq)==7788
parent_audit=ROOT/'reports/deployment-round2-v2-queue-20261008/data-preflight.json';pa=read(parent_audit);assert pa['status']=='PASS'
for name in ['dev200','exposed_regression300']:assert not any(pa['isolation'][name]['checks'].values())
assert pa['isolation']['challenge_identity_only']['body_read'] is False
norm=lambda x:' '.join(unicodedata.normalize('NFKC',x).split()).casefold()
valid=[json.loads(x) for x in (data/'canonical/valid.jsonl').read_text().splitlines()]
assert len(valid)==200
assert not {p['segment_id'] for p in pairs}&{v['segment_id'] for v in valid}
assert not {p['group_id'] for p in pairs}&{v['leakage_group_id'] for v in valid}
assert not {norm(p['source']) for p in pairs}&{norm(v['source']) for v in valid}
sources=files+[{'path':str(p),'sha256':sha(p)} for p in [P,ref,parent_audit,Path(__file__)]]
out={'status':'PASS','utc':datetime.now(timezone.utc).isoformat(),'complete61_chosen_and_rejected_tokenization':'EXACT',
     'complete61_dictionaries':'EXACT','all4_masks_from_independent_offsets':'EXACT','fixed88_order':'EXACT','budget':cfg['budget'],
     'dev200_isolation_fresh':'PASS_ID_GROUP_NFKC','regression300_and_challenge_identity':'Inherited complete61 frozen input/source audit verified; no data changes',
     'challenge_body_opened':False,'reference61_cache':'EXACT_SOURCE_AND_START_MODEL','GPU_probes':'NOT_RUN','formal_updates':0,'inputs':sources}
(Q/'cpu-independent-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
s=read(Q/'state.json');s.update(status='CPU_TOKEN_MASK_SOURCE_AUDIT_PASS_RUNNER_NOT_IMPLEMENTED',cpu_audit='PASS',updated_utc=out['utc']);(Q/'state.json').write_text(json.dumps(s,indent=2)+'\n')
print(json.dumps({'status':out['status'],'pairs':61,'masks':4,'local_tokens':6,'exposed_local_tokens':7,'GPU_runs':0},ensure_ascii=False))
