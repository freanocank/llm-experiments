"""CPU retrieval only: regex hits are not semantic labels or training pairs."""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import json, hashlib, re, unicodedata
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/relation-family-coverage-20261009'
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines() if x]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def group(r):return r.get('leakage_group_id') or r.get('group_id')
def objects(x):
    if isinstance(x,dict):
        if 'segment_id' in x:yield x
        for v in x.values():yield from objects(v)
    elif isinstance(x,list):
        for v in x:yield from objects(v)
def save(name,x):
    with (Q/name).open('x') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
plan=read(Q/'plan.json');assert not (Q/'inventory.json').exists()
for x in plan['sources']:assert sha(x['path'])==x['sha256'],x['path']
pids=set();pgroups=set();pnorm=set()
for name in plan['protected_id_files']:
    for r in lines(ROOT/name):pids.add(r['segment_id']);pgroups.add(group(r))
for name in plan['exposed_body_files']:
    for r in lines(ROOT/name):pids.add(r['segment_id']);pgroups.add(group(r));pnorm.add(norm(r['source']))
pgroups.discard(None)
union={};scope_rows={};memberships={}
for name in plan['train_files']:
    rr=lines(ROOT/name);scope_rows[name]=rr
    for r in rr:
        sid=r['segment_id'];g=group(r)
        assert g and not r.get('synthetic') and sid not in pids and g not in pgroups and norm(r['source']) not in pnorm,(sid,'isolation')
        if sid in union:assert r['source']==union[sid]['source'] and r['target']==union[sid]['target'] and g==group(union[sid])
        else:union[sid]=r
        memberships.setdefault(sid,[]).append(name)
excluded_ids=set();excluded_groups=set();excluded_sources=set()
for name in [plan['preference_file']]+plan['prior_review_files']:
    for r in objects(read(ROOT/name)):
        sid=r['segment_id'];excluded_ids.add(sid)
        g=group(r)
        if g:excluded_groups.add(g)
        if r.get('source'):excluded_sources.add(norm(r['source']))
        if sid in union:
            excluded_groups.add(group(union[sid]));excluded_sources.add(norm(union[sid]['source']))
hits=[];profiles=[];candidates=[];selected_groups=set();selected_ids=set()
for fam in plan['families']:
    regex=re.compile(fam['pattern'],re.I);matches=[];per_scope={}
    for name,rr in scope_rows.items():
        selected=[r for r in rr if regex.search(r['source'])]
        per_scope[name]={'matched_rows':len(selected),'distinct_groups':len({group(r) for r in selected})}
    for sid,r in union.items():
        mm=list(regex.finditer(r['source']))
        if not mm:continue
        reasons=[]
        if sid in excluded_ids:reasons.append('previous_review_or_preference_ID')
        if group(r) in excluded_groups:reasons.append('previous_review_or_preference_group')
        if norm(r['source']) in excluded_sources:reasons.append('previous_review_or_preference_source')
        h={'family':fam['key'],'segment_id':sid,'group_id':group(r),'matches':[{'start':m.start(),'end':m.end(),'literal':m.group()} for m in mm],
           'training_memberships':memberships[sid],'ineligibility_reasons':reasons,'selection_status':'ineligible' if reasons else 'eligible_not_selected'}
        hits.append(h)
        if not reasons:matches.append(h)
    matches.sort(key=lambda x:hashlib.sha256((plan['selection_seed']+x['segment_id']).encode()).hexdigest())
    count=0
    for h in matches:
        if h['group_id'] in selected_groups:
            h['selection_status']='excluded_already_selected_group';continue
        if count>=plan['per_family_cap']:
            h['selection_status']='eligible_beyond_fixed_cap';continue
        r=union[h['segment_id']];h['selection_status']='selected';selected_groups.add(h['group_id']);selected_ids.add(h['segment_id']);count+=1
        candidates.append({'family':fam['key'],'segment_id':r['segment_id'],'group_id':group(r),'source':r['source'],'project_target':r['target'],
                           'original_record':r,'training_memberships':memberships[r['segment_id']],'regex_matches':h['matches'],
                           'semantic_review_status':'NOT_REVIEWED','human_gold':False})
    profiles.append({'family':fam['key'],'by_training_file':per_scope,'unique_union_matched':sum(h['family']==fam['key'] for h in hits),
                     'eligible_before_cross_family_group_dedup':len(matches),'selected':count,'caveat':fam['caveat']})
assert len(candidates)<=36 and len(selected_groups)==len(candidates)==len(selected_ids)
for x in plan['sources']:assert sha(x['path'])==x['sha256']
save('all-regex-hits.json',{'rows':hits,'scope':'CPU_RETRIEVAL_NOT_SEMANTIC_LABELS'})
save('source-candidates.json',{'rows':candidates,'scope':'OLD_TRAINING_MATERIAL_UNREVIEWED_NOT_TRAINING_DATA'})
inventory={'status':'CPU_RETRIEVAL_COMPLETE_INDEPENDENT_AUDIT_AND_SEMANTIC_REVIEW_PENDING','utc':datetime.now(timezone.utc).isoformat(),
 'training_source_rows':{k:len(v) for k,v in scope_rows.items()},'union_unique_IDs':len(union),'overlap_IDs':sum(len(v)>1 for v in memberships.values()),
 'profiles':profiles,'candidate_count':len(candidates),'candidate_unique_groups':len(selected_groups),'semantic_reviewed':0,
 'protected_ID_count':len(pids),'protected_group_count':len(pgroups),'exposed_normalized_source_count':len(pnorm),
 'prior_review_ID_count':len(excluded_ids),'all_training_rows_isolated':True,'challenge_body_read':False,
 'plan_sha256':sha(Q/'plan.json'),'model_loads':0,'GPU_calls':0,'new_translations':0,'training_updates':0,'COMET_calls':0,'API_calls':0}
save('inventory.json',inventory)
d=Q/'source-review-batches';d.mkdir()
for start in range(0,len(candidates),3):
    text=[]
    for i,r in enumerate(candidates[start:start+3],start+1):
        text.append(f"{i}. {r['segment_id']} | {r['family']} | {r['group_id']}\nSOURCE: {r['source']}\nUNCHANGED PROJECT: {r['project_target']}\nRETRIEVAL ONLY: {json.dumps(r['regex_matches'],ensure_ascii=False)}\n")
    (d/f'{start//3+1:02}.txt').write_text('\n'.join(text))
state={'status':inventory['status'],'utc':inventory['utc'],'pid':None,'candidate_count':len(candidates),'candidate_reviewed':0,'training_updates':0};(Q/'state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(inventory,ensure_ascii=False))
