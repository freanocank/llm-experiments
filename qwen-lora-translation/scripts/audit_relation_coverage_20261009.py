"""Independent readback and selection reconstruction; no ML or inference imports."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib, unicodedata, re
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/relation-family-coverage-20261009'
def load(p):return json.loads(Path(p).read_text())
def jl(p):return [json.loads(s) for s in Path(p).read_text().splitlines() if s]
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def n(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def g(r):return r.get('leakage_group_id',r.get('group_id'))
plan=load(Q/'plan.json');inv=load(Q/'inventory.json');cand=load(Q/'source-candidates.json')['rows'];hits=load(Q/'all-regex-hits.json')['rows'];errors=[]
def check(ok,label):
    if not ok:errors.append(label)
for s in plan['sources']:check(digest(s['path'])==s['sha256'],'source '+s['path'])
scopes={p:jl(ROOT/p) for p in plan['train_files']};allrows={r['segment_id']:r for rr in scopes.values() for r in rr}
check(len(allrows)==7931==inv['union_unique_IDs'],'union7931')
protected=[r for p in plan['protected_id_files'] for r in jl(ROOT/p)];heldout=[r for p in plan['exposed_body_files'] for r in jl(ROOT/p)]
pid={r['segment_id'] for r in protected+heldout};pg={g(r) for r in protected+heldout};pt={n(r['source']) for r in heldout}
for r in allrows.values():check(r['segment_id'] not in pid and g(r) not in pg and n(r['source']) not in pt and not r['synthetic'],'training isolation '+r['segment_id'])
prior=[]
for p in [plan['preference_file']]+plan['prior_review_files']:
    stack=[load(ROOT/p)]
    while stack:
        x=stack.pop()
        if isinstance(x,list):stack.extend(x)
        elif isinstance(x,dict):
            if 'segment_id' in x:prior.append(x)
            stack.extend(x.values())
oldids={r['segment_id'] for r in prior};oldgroups={g(r) for r in prior if g(r)};oldtext={n(r['source']) for r in prior if r.get('source')}
for sid in oldids & allrows.keys():oldgroups.add(g(allrows[sid]));oldtext.add(n(allrows[sid]['source']))
expected=[];groups=set();expected_hits=[]
for f,prof in zip(plan['families'],inv['profiles']):
    rx=re.compile(f['pattern'],re.I)
    match=[r for r in allrows.values() if rx.search(r['source'])]
    expected_hits.extend((f['key'],r['segment_id']) for r in match)
    check(len(match)==prof['unique_union_matched'],'union hits '+f['key'])
    for name,rr in scopes.items():
        mm=[r for r in rr if rx.search(r['source'])];check(prof['by_training_file'][name]=={'matched_rows':len(mm),'distinct_groups':len({g(r) for r in mm})},'scope '+f['key'])
    eligible=[r for r in match if r['segment_id'] not in oldids and g(r) not in oldgroups and n(r['source']) not in oldtext]
    check(len(eligible)==prof['eligible_before_cross_family_group_dedup'],'eligible '+f['key'])
    ordered=sorted(eligible,key=lambda r:hashlib.sha256((plan['selection_seed']+r['segment_id']).encode()).hexdigest())
    picked=[]
    for r in ordered:
        if g(r) in groups:continue
        if len(picked)==6:break
        picked.append(r);groups.add(g(r));expected.append((f['key'],r['segment_id']))
    check(len(picked)==prof['selected'],'selection count '+f['key'])
check(sorted(expected_hits)==sorted((r['family'],r['segment_id']) for r in hits),'all hits')
check(expected==[(r['family'],r['segment_id']) for r in cand],'deterministic candidate order')
for r in cand:
    original=allrows[r['segment_id']];check(r['original_record']==original and r['source']==original['source'] and r['project_target']==original['target'],'unchanged full source/target '+r['segment_id'])
    f=next(f for f in plan['families'] if f['key']==r['family']);mm=list(re.finditer(f['pattern'],r['source'],re.I))
    check(r['regex_matches']==[{'start':m.start(),'end':m.end(),'literal':m.group()} for m in mm],'literal spans '+r['segment_id'])
check(len(cand)==len(groups)==inv['candidate_count']==31,'31 distinct groups')
check(inv['semantic_reviewed']==0 and all(r['semantic_review_status']=='NOT_REVIEWED' for r in cand),'not semantic labels')
for key in ['model_loads','GPU_calls','new_translations','training_updates','COMET_calls','API_calls']:check(inv[key]==0,'zero '+key)
out={'status':'PASS_CPU_RETRIEVAL_SEMANTIC_REVIEW_NOT_RUN' if not errors else 'FAIL','utc':datetime.now(timezone.utc).isoformat(),'candidate_count':len(cand),'unique_groups':len(groups),'training_pool_IDs':len(allrows),'full_original_dictionaries':len(cand),'semantic_reviewed':0,'challenge_body_read':False,'plan_sha256':digest(Q/'plan.json'),'candidate_sha256':digest(Q/'source-candidates.json'),'inventory_sha256':digest(Q/'inventory.json'),'sources_checked':len(plan['sources']),
     'implementation_sources':[{'path':str(ROOT/'scripts'/s),'sha256':digest(ROOT/'scripts'/s)} for s in ['prepare_relation_coverage_plan_20261009.py','inventory_relation_coverage_20261009.py','audit_relation_coverage_20261009.py']],'errors':errors}
with (Q/'cpu-independent-audit.json').open('x') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False));assert not errors
