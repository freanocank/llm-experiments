"""Independent NumPy readback of saved full-vocabulary vectors and protocol."""
import hashlib
import json
import math
from datetime import datetime,timezone
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/greedy-prefix-branch-diagnostic-20261009'
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(s) for s in Path(p).read_text().splitlines()]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def item(p):return {'path':str(Path(p).resolve()),'sha256':sha(p)}

def main():
    assert not (OUT/'independent-audit.json').exists(),'Retain old audit.'
    p,m,e,c=map(read,[OUT/'plan.json',OUT/'token-mapping.json',OUT/'execution-freeze.json',OUT/'complete.json'])
    verify=p['inputs']+e['files']+c['files']+c['full_logit_files']
    for x in verify:assert sha(x['path'])==x['sha256'],x['path']
    assert c['distinct_sequences']==56 and c['logical_scores']==64 and c['saved_branch_vocabulary_vectors']==416
    assert all(c[k]==0 for k in ['optimizer_updates','sampled_tokens','new_translation_generation','API_calls','COMET_calls'])
    records=lines(OUT/'likelihoods.jsonl');aliases=lines(OUT/'logical-aliases.jsonl')
    assert len(records)==56 and len(aliases)==8
    mapping={r['segment_id']:r for r in m['rows']};specs={r['segment_id']:r for r in p['rows']}
    indexed={(r['model'],r['segment_id'],r['branch']):r for r in records}
    assert len(indexed)==56 and {r['model'] for r in records}==set(p['models'])
    max_numeric=0.;max_formula=0.;checked_vectors=0;native_prefix_count=0;common_vectors_checked=0
    tolerance=p['numerics']['cross_entropy_logsoftmax_token_tolerance']
    for r in records:
        row=mapping[r['segment_id']];branch=r['branch'];actual=branch=='deployment'
        tokens=row['deployment_branch_token_ids'] if actual else row['project_branch_token_ids']
        assert r['prompt_tokens']==row['prompt_tokens'] and r['captured_prefix_tokens']==row['captured_prefix_token_ids']
        assert r['prescribed_branch_tokens']==tokens and r['branch_tokens']==len(tokens)
        assert len(r['prefix_argmax_ids'])==len(r['prefix_token_logps'])==len(row['captured_prefix_token_ids'])
        assert all(math.isfinite(x) for x in r['prefix_token_logps'])
        matrix=np.load(r['logits']['path'],mmap_mode='r')
        assert matrix.shape==(len(tokens),r['vocabulary_size']) and matrix.dtype==np.float32
        assert np.isfinite(matrix).all()
        assert len(r['branch_token_logps'])==len(r['branch_cross_entropies'])==len(r['branch_argmax_ids'])==len(tokens)
        for j,t in enumerate(tokens):
            vector=np.asarray(matrix[j],dtype=np.float64)
            lse=float(np.max(vector))+math.log(float(np.exp(vector-np.max(vector)).sum()))
            cpu=float(vector[t])-lse;observed=r['branch_token_logps'][j]
            err=abs(cpu-observed);max_numeric=max(max_numeric,err)
            assert err<=tolerance,(r['model'],r['segment_id'],branch,j,cpu,observed)
            assert int(np.argmax(vector))==r['branch_argmax_ids'][j]
            formula=abs(observed+r['branch_cross_entropies'][j]);max_formula=max(max_formula,formula)
            assert formula<=tolerance and formula==r['token_formula_absolute_differences'][j]
            checked_vectors+=1
        assert math.isclose(r['sum_logp'],math.fsum(r['branch_token_logps']),rel_tol=0,abs_tol=1e-12)
        assert math.isclose(r['mean_logp'],r['sum_logp']/len(tokens),rel_tol=0,abs_tol=1e-12)
        if r['model']=='span61':
            assert r['prefix_argmax_ids']==row['captured_prefix_token_ids']
            native_prefix_count+=len(row['captured_prefix_token_ids'])
            span_count=len(tokens) if actual else row['common_branch_tokens']
            assert r['branch_argmax_ids'][:span_count]==tokens[:span_count]
        if row['identical_branches']:
            assert branch=='deployment' and r['primary'] is None
        else:
            primary=r['primary'];idx=row['common_branch_tokens'];vector=matrix[idx]
            assert primary['vector_sha256']==hashlib.sha256(vector.tobytes()).hexdigest()
            assert primary['common_context_token_count']==len(row['prompt_tokens'])+len(row['captured_prefix_token_ids'])+idx
            assert primary['argmax']==int(np.argmax(vector))
            a=primary['deployment'];b=primary['project']
            assert a['token_id']==row['first_deployment_token_id'] and b['token_id']==row['first_project_token_id']
            vf=np.asarray(vector,dtype=np.float64);lse=float(vf.max())+math.log(float(np.exp(vf-vf.max()).sum()))
            for candidate in [a,b]:
                tid=candidate['token_id'];assert abs(float(vf[tid])-lse-candidate['logp'])<=tolerance
                assert candidate['rank']==1+int(np.count_nonzero(vector>vector[tid]))
                assert candidate['native_logit_float32']==float(vector[tid])
            assert primary['project_minus_deployment_logp']==b['logp']-a['logp']
            top=list(map(int,np.argsort(-vector,kind='stable')[:20]))
            assert [z['token_id'] for z in primary['top20']]==top
            for z in primary['top20']:assert z['logit']==float(vector[z['token_id']]) and abs(z['logp']-(vf[z['token_id']]-lse))<=tolerance
            if branch=='project':
                d=indexed[(r['model'],r['segment_id'],'deployment')]
                old=np.load(d['logits']['path'],mmap_mode='r')
                assert np.array_equal(old[:idx+1],matrix[:idx+1]),'Same prefix vectors not bit-identical'
                assert d['prefix_argmax_ids']==r['prefix_argmax_ids'] and d['prefix_token_logps']==r['prefix_token_logps']
                common_vectors_checked+=idx+1
    for a in aliases:
        row=mapping[a['segment_id']];assert row['identical_branches'] and row['deployment_branch_token_ids']==row['project_branch_token_ids']
        assert a['branch']=='project' and a['alias_of']=='deployment' and a['primary'] is None
        d=indexed[(a['model'],a['segment_id'],'deployment')]
        for key in ['sum_logp','mean_logp','branch_tokens','logits']:assert a[key]==d[key]
    assert checked_vectors==416
    summaries=[]
    for row in m['rows']:
        sid=row['segment_id'];entry={'segment_id':sid,'label':row['label'],'kind':row['kind'],'identical_control':row['identical_branches'],
            'source':specs[sid]['source'],'project_target':specs[sid]['project_target'],'full_deployed_translation':specs[sid]['full_deployed_translation'],
            'captured_prefix_text':row['captured_prefix_text'],'deployed_branch':row['deployment_branch_text_with_token_padding'],'project_branch':row['project_branch_text_with_token_padding'],
            'interpretation_limit':specs[sid]['limitation'],'models':{},'human_gold':False,'independent_accuracy':False}
        for model in p['models']:
            a=indexed[(model,sid,'deployment')];b=indexed.get((model,sid,'project'),a)
            entry['models'][model]={'primary':a['primary'],'deployment_sum_logp':a['sum_logp'],'project_sum_logp':b['sum_logp'],
                'deployment_mean_logp':a['mean_logp'],'project_mean_logp':b['mean_logp'],'deployment_tokens':a['branch_tokens'],'project_tokens':b['branch_tokens']}
        entry['span_minus_uniform_margin']=None if row['identical_branches'] else entry['models']['span61']['primary']['project_minus_deployment_logp']-entry['models']['uniform61']['primary']['project_minus_deployment_logp']
        summaries.append(entry)
    summary={'status':'NUMERICAL_AUDIT_PASS_SEMANTIC_INTERPRETATION_PENDING','utc':datetime.now(timezone.utc).isoformat(),'rows':summaries,'counts':{'rows':8,'models':4,'distinct_inputs':56,'logical_scores':64,'identical_controls':2,'branch_vectors':416},'source':[item(OUT/'plan.json'),item(OUT/'token-mapping.json'),item(OUT/'complete.json'),item(OUT/'likelihoods.jsonl')],'quality_scores_recomputed':False}
    with (OUT/'summary.json').open('x') as f:f.write(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    result={'status':'PASS','utc':datetime.now(timezone.utc).isoformat(),'distinct_inputs':56,'logical_branch_scores':64,'all_branch_full_vectors_recomputed':416,
        'max_float64_vs_MLX_logp_difference':max_numeric,'max_two_MLX_formula_difference':max_formula,'fixed_tolerance':tolerance,
        'span61_captured_prefix_argmaxes_verified':native_prefix_count,'prefix_mismatches':0,'common_prefix_vectors_exactly_verified':common_vectors_checked,
        'identical_branch_aliases':8,'sources_verified':len(verify),'inputs':[item(OUT/'plan.json'),item(OUT/'token-mapping.json'),item(OUT/'execution-freeze.json')],
        'summary':item(OUT/'summary.json'),'verifier':item(Path(__file__)),'optimizer_updates':0,'new_generation':0,'API_calls':0,'COMET_calls':0,'human_semantic_gold':False}
    with (OUT/'independent-audit.json').open('x') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
