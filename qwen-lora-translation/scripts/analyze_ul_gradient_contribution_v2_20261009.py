"""Independent CPU-only readback of full gradients, norms and directions."""
from pathlib import Path
import json,hashlib,math,datetime,gc
import numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/ul-gradient-contribution-v2-20261009'
def read(p):return json.loads(Path(p).read_text())
def item(p):
    p=Path(p);return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def verify(f):assert item(f['path'])['sha256']==f['sha256'],f['path']
def stats(dparts,uparts,alpha):
    sums={k:[] for k in ['d2','u2','du','c2','cd']}
    keys=sorted(dparts[0][0]);assert len(keys)==496
    for key in keys:
        d=sum(weight*g[key].astype(np.float64) for g,weight in dparts)
        u=sum(weight*g[key].astype(np.float64) for g,weight in uparts)
        c=d+alpha*u
        for name,arr in [('d2',d*d),('u2',u*u),('du',d*u),('c2',c*c),('cd',c*d)]:
            sums[name].append(float(np.sum(arr)))
    t={k:math.fsum(v) for k,v in sums.items()};dn,un,cn=math.sqrt(t['d2']),math.sqrt(t['u2']),math.sqrt(t['c2'])
    assert math.isclose(t['c2'],t['d2']+2*alpha*t['du']+alpha**2*t['u2'],rel_tol=1e-12,abs_tol=1e-10)
    assert math.isclose(t['cd'],t['d2']+alpha*t['du'],rel_tol=1e-12,abs_tol=1e-10)
    cosine=t['du']/(dn*un) if dn and un else None
    coschange=t['cd']/(dn*cn) if dn and cn else None
    if cosine is not None:assert -1-1e-12<=cosine<=1+1e-12
    angle=math.degrees(math.acos(max(-1.,min(1.,coschange)))) if coschange is not None else None
    clip_d=min(1.,1/(dn+1e-6));clip_c=min(1.,1/(cn+1e-6))
    return {'DPO_norm':dn,'UL_norm':un,'weighted_UL_norm':alpha*un,'weighted_UL_to_DPO_norm':alpha*un/dn if dn else None,
        'DPO_UL_dot':t['du'],'DPO_UL_cosine':cosine,'combined_norm':cn,'DPO_combined_cosine':coschange,
        'DPO_combined_angle_degrees':angle,'DPO_clip1_scale_float64':clip_d,'combined_clip1_scale_float64':clip_c,
        'UL_directional_derivative_negative_DPO':-t['du'],
        'UL_directional_derivative_negative_combined':-(t['du']+alpha*t['u2']),
        'UL_directional_derivative_clipped_negative_DPO':-clip_d*t['du'],
        'UL_directional_derivative_clipped_negative_combined':-clip_c*(t['du']+alpha*t['u2'])}
def main():
    assert not(OUT/'summary.json').exists()
    state=read(OUT/'state.json');assert state['status']=='RAW26_COMPLETE_CPU_AUDIT_PENDING'
    plan=read(OUT/'plan.json');data=read(OUT/'inputs.json');jobs=read(OUT/'jobs.json');records=[]
    for source in plan['sources']+read(OUT/'execution-freeze.json')['files']:verify(source)
    sourcepairs={p['segment_id']:p for p in read(plan['source_pairs']['path'])}
    assert all(p==sourcepairs[p['segment_id']] for p in data['pairs'])
    masks={r['segment_id']:r['mask'] for r in read(plan['masks']['path'])['rows']}
    assert all(data['masks'][s]==masks[s] for s in plan['segment_ids'])
    original_groups=read(ROOT/'runs/2026-10-08_deployment_round2_dpo_v2_01/inputs/training_order.json')['groups']
    assert all(g['ids']==original_groups[g['historic_step']-1] for g in plan['groups'])
    ref={r['segment_id']:r for r in read(plan['reference']['path'])['rows']}
    end={r['segment_id']:r for r in read(plan['endpoint_fit']['path'])['rows']}
    scalar_diffs=[];formula_diffs=[];parameters={};grad_norm_error=[]
    rows=[];batch=[];source_receipts=[]
    for point in ['G750','UL44']:
        loaded={}
        for i,job in enumerate(jobs):
            if job['point']!=point:continue
            folder=OUT/f'job-{i:02}';r=read(folder/'result.json');initial=read(folder/'initial-parameters.json')
            assert r['status']=='COMPLETE_RAW_GRADIENT_CPU_AUDIT_PENDING' and r['optimizer_updates']==0
            assert [r['point'],r['kind'],r['segment_id']]==[point,job['kind'],job['segment_id']]
            assert r['initial_parameter_digest']==r['final_parameter_digest']==initial['digest']
            assert r['peak_GiB']<=plan['stop_after_observed_peak_GiB']
            if point in parameters:assert parameters[point]==initial['digest']
            parameters[point]=initial['digest'];verify(r['gradient']);verify(r['plan']);verify(r['freeze'])
            with np.load(r['gradient']['path'],allow_pickle=False) as z:
                assert set(z.files)==set(initial['shapes']) and len(z.files)==496
                grads={k:z[k] for k in z.files}
            assert all(a.dtype==np.float32 and np.isfinite(a).all() and list(a.shape)==initial['shapes'][k] for k,a in grads.items())
            norm=math.sqrt(math.fsum(float(np.sum(a.astype(np.float64)**2)) for a in grads.values()))
            grad_norm_error.append(abs(norm-r['norm_float64']));assert math.isclose(norm,r['norm_float64'],rel_tol=1e-12,abs_tol=1e-10)
            sid=job['segment_id'];s=r['scalars'];loaded[(job['kind'],sid)]=grads
            if job['kind']=='DPO':
                expected=ref[sid] if point=='G750' else end[sid]
                for name in ['chosen_logp','rejected_logp']:
                    delta=abs(s[name]-expected[name]);scalar_diffs.append(delta);assert delta<=plan['logp_absolute_tolerance']
                margin=.1*((s['chosen_logp']-s['rejected_logp'])-(ref[sid]['chosen_logp']-ref[sid]['rejected_logp']))
                delta=abs(s['loss']-np.logaddexp(0.,-margin));formula_diffs.append(float(delta));assert delta<=plan['loss_absolute_tolerance']
            else:
                verify(r['full_vocabulary'])
                with np.load(r['full_vocabulary']['path'],allow_pickle=False) as n:
                    z=n['logits'];ids=n['ids'].astype(int);assert z.shape[0]==len(masks[sid]) and z.shape[1]==248320
                    assert ids.tolist()==[sourcepairs[sid]['rejected_tokens'][sourcepairs[sid]['prefix']+p] for p in masks[sid]]
                    p=np.exp(z-z.max(axis=1,keepdims=True));p/=p.sum(axis=1,keepdims=True)
                    bad=p[np.arange(len(ids)),ids];values=-np.log1p(-bad)
                    formula_diffs.append(abs(float(values.mean())-s['loss']));assert np.max(np.abs(values-n['actual_ul']))<1e-10
                    derivative=-bad[:,None]*p/(1-bad[:,None]);derivative[np.arange(len(ids)),ids]=bad;derivative/=len(ids)
                    assert np.max(np.abs(derivative-n['logit_gradient']))<1e-12
            records.append(r);source_receipts.append(item(folder/'result.json'))
        assert len(loaded)==13
        for sid in plan['masked_segment_ids']:
            rows.append({'point':point,'segment_id':sid,**stats([(loaded[('DPO',sid)],1.)],[(loaded[('UL',sid)],1.)],.1)})
        for group in plan['groups']:
            ds=[(loaded[('DPO',sid)],.5) for sid in group['ids']]
            us=[(loaded[('UL',sid)],.5) for sid in group['ids'] if masks[sid]]
            assert len(us)==1
            batch.append({'point':point,'historic_group_label':group['historic_step'],'segment_ids':group['ids'],
                'masked_segment_id':next(sid for sid in group['ids'] if masks[sid]),**stats(ds,us,.1)})
        del loaded;gc.collect()
    assert len(records)==26 and len(rows)==8 and len(batch)==10
    for source in plan['sources']+read(OUT/'execution-freeze.json')['files']:verify(source)
    summary={'status':'CPU_INDEPENDENT_AUDIT_PASS_INTERPRETATION_AND_ARCHIVE_PENDING','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'plan':item(OUT/'plan.json'),'inputs':item(OUT/'inputs.json'),'per_item':rows,'per_batch':batch,
        'gradient_sets':26,'full_tensors_read':26*496,'actual_max_Metal_peak_GiB':max(r['peak_GiB'] for r in records),
        'summed_child_elapsed_seconds':sum(r['elapsed_seconds'] for r in records),'optimizer_updates':0,'new_translations':0,'new_training_exposures':0,'COMET_calls':0,'API_calls':0,
        'max_same_graph_logp_difference':max(scalar_diffs),'max_independent_loss_difference':max(formula_diffs),
        'max_independent_gradient_norm_difference':max(grad_norm_error),'model_parameter_digests_unchanged':parameters,
        'source_receipts':source_receipts,'limitations':plan['limitations']+['Clip1 coefficients are CPU float64 reconstructions including the library epsilon1e-6; not claims of bit-exact FP32 historical Adam input.'],
        'compute_budget':{'DPO_gradient_evaluations':18,'UL_derivative_evaluations':8,'UL_VJP_model_passes':16,
            'DPO_actual_context_input_tokens':2*(plan['DPO_chosen_actual_input_tokens_per_point']+plan['DPO_rejected_actual_input_tokens_per_point']),
            'UL_actual_context_input_tokens_including_discarded_seed':2*plan['UL_two_VJP_actual_input_tokens_per_point'],
            'failed_attempt_not_in_these_totals':plan['repair']['failed_attempt']}}
    save(OUT/'summary.json',summary)
    save(OUT/'independent-audit.json',{'status':'PASS','utc':summary['utc'],'summary':item(OUT/'summary.json'),
        'gradient_sets':26,'tensors':26*496,'model_digests_before_after':'EXACT','all_frozen_sources':'PASS',
        'all_finite':True,'same_graph_logp_max_difference':max(scalar_diffs),'full_vocabulary_UL_derivative_and_loss':'PASS',
        'independent_norms_and_bilinear_identities':'PASS','challenge_body_opened':False,'new_model_updates':0})
    state.update(status=summary['status'],utc=summary['utc']);save(OUT/'state.json',state)
    print(json.dumps({k:summary[k] for k in ['status','gradient_sets','actual_max_Metal_peak_GiB','max_same_graph_logp_difference']}))
if __name__=='__main__':main()
