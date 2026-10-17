"""Independent CPU read-back of full token likelihoods and registered masks."""
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'reports/error-span-diagnostic-20261009'

def read(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def item(p): return {'path': str(Path(p).resolve()), 'sha256': sha(p)}
def save(p,x):
    with Path(p).open('x') as f: f.write(json.dumps(x,ensure_ascii=False,indent=2)+'\n')

def main():
    plan = read(OUT/'plan.json')
    done = read(OUT/'complete.json')
    assert done['status'] == 'COMPUTE_COMPLETE_ANALYSIS_PENDING'
    for x in done['files']+plan['inputs']+read(OUT/'execution-inputs.json')['files']:
        assert sha(x['path']) == x['sha256'], x['path']
    mappings = {(r['segment_id'], r['arm']): r for r in read(OUT/'token-mapping.json')['rows']}
    rows = [json.loads(x) for x in (OUT/'likelihoods.jsonl').read_text().splitlines()]
    idx = {(r['model'],r['segment_id'],r['arm']):r for r in rows}
    assert len(rows) == len(idx) == 48
    assert set(idx) == {(model,s['segment_id'],arm) for model in plan['models'] for s in plan['rows'] for arm in ['chosen','rejected']}
    tolerance = 1e-10
    for r in rows:
        m = mappings[r['segment_id'],r['arm']]
        vals = r['token_logps']
        assert len(vals) == m['target_token_count']
        assert all(math.isfinite(v) and v <= 1e-6 for v in vals)
        mask = set(m['span_token_indices'])
        inside = [v for i,v in enumerate(vals) if i in mask]
        outside = [v for i,v in enumerate(vals) if i not in mask]
        for k,expected in [('full_sum_logp',math.fsum(vals)),('span_sum_logp',math.fsum(inside)),
                           ('span_mean_logp',math.fsum(inside)/len(inside)),('rest_sum_logp',math.fsum(outside)),
                           ('rest_mean_logp',math.fsum(outside)/len(outside))]:
            assert abs(r[k]-expected)<=tolerance,(r['segment_id'],k)
        assert abs(r['full_sum_logp']-r['span_sum_logp']-r['rest_sum_logp'])<=tolerance
        assert r['formula_difference']<=plan['acceptance']['cross_entropy_logsoftmax_sum_max_difference']
    comparisons=[]
    for s in plan['rows']:
        sid=s['segment_id']
        for new,old in [('uniform61','G750'),('priority61','G750'),('priority61','uniform61')]:
            result={'segment_id':sid,'label':s['label'],'new':new,'old':old,'rejected_region_role':s['rejected_span_role']}
            for arm in ['chosen','rejected']:
                a,b=idx[new,sid,arm],idx[old,sid,arm]
                for k in ['full_sum_logp','span_sum_logp','span_mean_logp','rest_sum_logp','rest_mean_logp']:
                    result[arm+'_'+k+'_change']=a[k]-b[k]
            comparisons.append(result)
    summary={'status':'PASS_FULL48_REDUCTIONS_SOURCES_AND_BOUNDARIES',
             'utc':datetime.now(timezone.utc).isoformat(),'models':list(plan['models']),'pairs':8,'complete_sequences':48,
             'native_only':True,'optimizer_updates':0,'new_generation':0,'independent_quality':False,
             'complete_tokens_scored':sum(r['complete_tokens'] for r in rows),
             'highest_reduction_difference':max(r['formula_difference'] for r in rows),
             'peak_metal_gib':done['peak_metal_gib'],'seconds':done['seconds'],
             'comparisons':comparisons,'sources':[item(OUT/'plan.json'),item(OUT/'likelihoods.jsonl'),item(OUT/'token-mapping.json'),item(OUT/'complete.json')]}
    save(OUT/'independent-audit.json',summary)
    with (OUT/'comparisons.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(comparisons[0]));w.writeheader();w.writerows(comparisons)
    for r in comparisons:
        if r['old']=='uniform61':
            print(r['label'], 'Cspan',round(r['chosen_span_mean_logp_change'],6),
                  'Rspan',round(r['rejected_span_mean_logp_change'],6),
                  'Cfull',round(r['chosen_full_sum_logp_change'],4),
                  'Rfull',round(r['rejected_full_sum_logp_change'],4))
    print(json.dumps({k:v for k,v in summary.items() if k not in ['comparisons','sources']},ensure_ascii=False))

if __name__=='__main__': main()
