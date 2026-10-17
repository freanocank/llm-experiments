"""Independent CPU verification of complete saved vocabulary vectors."""
import hashlib
import json
import math
from pathlib import Path
from datetime import datetime, timezone
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'reports/generation-precision-path-20261009'
def read(p): return json.loads(Path(p).read_text())
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''): h.update(b)
    return h.hexdigest()
def save(p,x):
    with Path(p).open('x') as f: json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def check_files(items):
    for x in items: assert sha(x['path']) == x['sha256'], x['path']

def main():
    assert not (OUT/'independent-audit-v2.json').exists()
    plan=read(OUT/'plan.json'); freeze=read(OUT/'execution-freeze.json'); rows=read(OUT/'inputs.json')['rows']
    check_files(plan['sources']); check_files(freeze['files'])
    assert [r['segment_id'] for r in rows] == plan['segment_ids']
    checks=[]; counts=0; max_error=0.; matched=0; conditions={}
    for condition in plan['conditions']:
        key=condition['key']; directory=OUT/key; complete=read(directory/'complete.json')
        assert complete['condition']==condition and complete['status']=='COMPLETE_INDEPENDENT_AUDIT_PENDING'
        assert complete['parameter_digest_before']==complete['parameter_digest_after']
        assert complete['sequences']==8 and complete['vectors']==874
        assert complete['peak_metal_GiB'] <= plan['observed_peak_stop_GiB']
        assert all(complete[k]==0 for k in ['optimizer_updates','new_translations','API_calls','COMET_calls'])
        check_files(complete['results']);check_files(complete['full_logit_files'])
        condition_rows=[]
        for row in rows:
            r=read(directory/(row['segment_id']+'.json'))
            tokens=row['fixed_teacher_forced_tokens']; assert r['forced_token_ids']==tokens and r['prompt_token_ids']==row['prompt']['tokens']
            with np.load(r['vectors']['path'],allow_pickle=False) as archive: matrix=archive['logits']
            assert matrix.dtype==np.float32 and matrix.shape==(len(tokens),248320)
            assert list(matrix.shape)==r['shape'] and len(r['positions'])==len(tokens) and np.isfinite(matrix).all()
            differences=[]; errors=[]
            for j,(token,position) in enumerate(zip(tokens,r['positions'])):
                v=matrix[j].astype(np.float64); maximum=float(v.max()); lse=maximum+math.log(float(np.exp(v-maximum).sum()))
                argmax=int(v.argmax()); rank=1+int(np.count_nonzero(v>v[token])); margin=maximum-float(np.partition(v,-2)[-2])
                assert position['position']==j and position['captured_token_id']==token and position['argmax_token_id']==argmax
                assert position['captured_token_rank']==rank and position['captured_argmax_matches']==(argmax==token)
                # Recorded margin is a float32 subtraction. Reconstruct that exact storage value.
                assert position['top2_logit_margin']==float(np.float32(margin))
                assert abs(position['top2_logit_margin']-margin)<=plan['logp_audit_tolerance']
                for value,tid in [(position['captured_token_logp'],token),(position['argmax_logp'],argmax)]:
                    error=abs(value-(float(v[tid])-lse));max_error=max(max_error,error);errors.append(error)
                    assert math.isfinite(value) and error<=plan['logp_audit_tolerance'],(key,row['segment_id'],j,error)
                if argmax!=token: differences.append(j)
                if key=='native_tf32_1': assert argmax==token; matched+=1
                counts+=1
            assert r['first_argmax_disagreement']==(differences[0] if differences else None)
            assert r['argmax_disagreements']==len(differences)
            condition_rows.append({'segment_id':row['segment_id'],'positions':len(tokens),'disagreements':len(differences),'first_disagreement':differences[0] if differences else None,'minimum_top2_margin':min(p['top2_logit_margin'] for p in r['positions'])})
            checks.append({'condition':key,'segment_id':row['segment_id'],'vectors':len(tokens),'maximum_logp_error':max(errors),'source_sha256':sha(directory/(row['segment_id']+'.json'))})
        conditions[key]={'rows':condition_rows,'argmax_disagreements':sum(r['disagreements'] for r in condition_rows),'sequences_with_disagreements':sum(r['disagreements']>0 for r in condition_rows),'seconds':complete['seconds'],'peak_metal_GiB':complete['peak_metal_GiB'],'promotion':complete['promotion'],'dtypes':complete['dtypes']}
    assert counts==3496 and matched==874 and len(checks)==32
    result={'status':'PASS','audit_version':2,'prior_audit_failure':'margin-audit-failure-diagnosis.json','exact_margin_check':'float32 representation exact; CPU64 discrepancy reported separately; logp tolerance unchanged','utc':datetime.now(timezone.utc).isoformat(),'plan_sha256':sha(OUT/'plan.json'),'execution_freeze_sha256':sha(OUT/'execution-freeze.json'),'full_vocabulary_vectors':counts,'native_original_argmax_exact':matched,'sequences':32,'maximum_CPU64_logp_error':max_error,'checks':checks,'conditions':conditions,'optimizer_updates':0,'new_translations':0,'COMET_calls':0,'API_calls':0,'limits':plan['limitations']}
    save(OUT/'independent-audit-v2.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='checks'},ensure_ascii=False))

if __name__=='__main__':main()
