"""Separate DPO and masked CE derivatives, combined before mean and clip."""
import gc
import math
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten, tree_unflatten
from accumulation_objective_20261003 import AccumulatedObjective

class SpanAnchoredObjective:
    def __init__(self, model, config, reference, sequence_logp, sft_loss, masks):
        self.model=model; self.config=config; self.masks=masks
        self.base=AccumulatedObjective(model,'dpo',config,reference,sequence_logp,sft_loss)
        self.alpha=config['focus_alpha']

    def focus_loss(self, model, pair):
        positions=self.masks[pair['segment_id']]
        assert positions and len(set(positions))==len(positions)
        tokens=self.base.tensor(pair['chosen_tokens']); prefix=pair['prefix']
        logits=model.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
        nll=nn.losses.cross_entropy(logits,tokens[:,prefix:],reduction='none')
        return mx.mean(mx.take(nll,mx.array(positions,dtype=mx.int32),axis=1))

    def independent_focus_loss(self, model, pair):
        tokens=self.base.tensor(pair['chosen_tokens']); prefix=pair['prefix']
        logits=model.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
        lp=nn.log_softmax(logits,axis=-1)
        correct=mx.take_along_axis(lp,tokens[:,prefix:][...,None],axis=-1).squeeze(-1)
        weights=[1.0 if i in self.masks[pair['segment_id']] else 0.0 for i in range(pair['chosen_target_tokens'])]
        return -mx.sum(correct*mx.array([weights],dtype=mx.float32))/sum(weights)

    @staticmethod
    def flat(grads):
        return {k:v.astype(mx.float32) for k,v in tree_flatten(grads)}

    def components(self,pair,alpha=None):
        a=self.alpha if alpha is None else alpha
        self.model.train()
        (loss,cp,rp),dg=nn.value_and_grad(self.model,self.base.single_loss)(self.model,pair)
        mx.eval(loss,cp,rp,dg)
        d=self.flat(dg); c=None; ce=0.0
        positions=self.masks[pair['segment_id']]
        if positions and a:
            self.model.train()
            cl,cg=nn.value_and_grad(self.model,self.focus_loss)(self.model,pair)
            mx.eval(cl,cg); ce=float(cl.item());c=self.flat(cg)
        r=self.base.reference[pair['segment_id']]
        cp=float(cp.item());rp=float(rp.item());dl=float(loss.item())
        margin=self.config['DPO_beta']*((cp-rp)-(r['chosen_logp']-r['rejected_logp']))
        assert abs(dl-(max(0,-margin)+math.log1p(math.exp(-abs(margin)))))<1e-4
        combined=d if c is None else {k:d[k]+a*c[k] for k in d}
        mx.eval(combined)
        finite=all(bool(mx.all(mx.isfinite(v)).item()) for v in combined.values())
        assert finite and all(math.isfinite(v) for v in [dl,ce,cp,rp,margin])
        record=dict(segment_id=pair['segment_id'],loss=dl+a*ce,dpo_loss=dl,focus_nll=ce,focus_alpha=a,
            focus_tokens=len(positions) if a else 0,focus_positions=positions if a else [],
            extra_focus_input_tokens=len(pair['chosen_tokens'])-1 if positions and a else 0,
            chosen_logp=cp,rejected_logp=rp,ref_chosen_logp=r['chosen_logp'],ref_rejected_logp=r['rejected_logp'],
            preference_margin=margin,chosen_tokens=pair['chosen_target_tokens'],rejected_tokens=pair['rejected_target_tokens'],
            optimized_rejected_tokens=pair['rejected_target_tokens'])
        return combined,record

    def raw_gradients(self,group,alpha=None):
        assert len(group)==2
        accumulator=None;records=[]
        for pair in group:
            grad,record=self.components(pair,alpha)
            accumulator={k:v/2 for k,v in grad.items()} if accumulator is None else {k:accumulator[k]+grad[k]/2 for k in accumulator}
            mx.eval(accumulator); records.append(record)
            del grad;gc.collect();mx.clear_cache()
        return tree_unflatten(list(accumulator.items())),records

    def compare(self,a,b,loss_a,loss_b,pairs,output,save,item,*,exact=False,label=''):
        a=self.flat(a);b=self.flat(b);assert a.keys()==b.keys() and len(a)==496
        mx.eval(a,b)
        diffs={k:float(mx.max(mx.abs(a[k]-b[k])).item()) for k in a}
        norm2=sum(float(mx.sum(v*v).item()) for v in a.values())
        error2=sum(float(mx.sum((a[k]-b[k])**2).item()) for k in a)
        relative=math.sqrt(error2/max(norm2,1e-30));ld=abs(loss_a-loss_b)
        all_finite=all(bool(mx.all(mx.isfinite(v)).item()) for v in list(a.values())+list(b.values()))
        exact_equal=all(bool(mx.array_equal(a[k],b[k]).item()) for k in a)
        passed=all_finite and math.isfinite(relative) and norm2>0 and max(diffs.values())<=1e-5 and relative<=1e-5 and ld<=1e-4
        if exact: passed=passed and exact_equal and ld==0
        result=dict(status='PASS' if passed else 'FAIL',label=label,formal_optimizer_updates=0,gradient_tensor_count=len(a),
            gradient_max_absolute_difference=max(diffs.values()),gradient_relative_L2=relative,loss_difference=ld,
            finite=all_finite,nonzero_gradient=norm2>0,exact_required=exact,all_tensors_exact=exact_equal,
            loss_tolerance=1e-4,absolute_tolerance=1e-5,relative_tolerance=1e-5,full_pair_inputs=pairs,
            full_masks={p['segment_id']:self.masks[p['segment_id']] for p in pairs},gradient_differences=diffs)
        if not passed:
            for name,values in [('actual',a),('independent',b)]:
                dest=output.with_name(output.stem+'-'+name+'.safetensors');mx.save_safetensors(str(dest),values);result[name]=item(dest)
        save(output,result,exclusive=True)
        assert passed,'Technical gradient identity failed; full tensors and inputs preserved'
        return item(output)

    def technical_probes(self,legacy,short,long,output,save,item):
        files=[]
        # Alpha zero uses the unmodified historical derivative, including its auxiliary logps.
        for label,pair in [('legacy',legacy),('new-short',short),('new-long',long)]:
            grad,rec=self.components(pair,0)
            (loss,cp,rp),old=nn.value_and_grad(self.model,self.base.single_loss)(self.model,pair)
            mx.eval(loss,cp,rp,old)
            assert rec['chosen_logp']==float(cp.item()) and rec['rejected_logp']==float(rp.item())
            files.append(self.compare(tree_unflatten(list(grad.items())),old,rec['loss'],float(loss.item()),[pair],
                output/f'alpha-zero-{label}.json',save,item,exact=True,label='alpha0 versus original DPO single'))
            del grad,old,loss,cp,rp;gc.collect();mx.clear_cache()
        group=[short,long]
        grad,recs=self.raw_gradients(group,0);old,oldrecs=self.base.raw_gradients(group)
        files.append(self.compare(grad,old,sum(r['loss'] for r in recs)/2,sum(r['loss'] for r in oldrecs)/2,group,
            output/'alpha-zero-group.json',save,item,exact=True,label='alpha0 versus original DPO accumulation'))
        del grad,old;gc.collect();mx.clear_cache()
        for label,pair in [('new-short',short),('new-long',long)]:
            a,ga=nn.value_and_grad(self.model,self.focus_loss)(self.model,pair)
            b,gb=nn.value_and_grad(self.model,self.independent_focus_loss)(self.model,pair)
            mx.eval(a,b,ga,gb)
            files.append(self.compare(ga,gb,float(a.item()),float(b.item()),[pair],output/f'focus-ce-{label}.json',save,item,label='masked CE versus independent logsoftmax gather'))
            del a,b,ga,gb;gc.collect();mx.clear_cache()
        # Deliberately differentiate DPO and focus separately; compare aggregation order.
        for label,group in [('legacy-long',[legacy,long]),('new-short-long',[short,long])]:
            actual,recs=self.raw_gradients(group)
            dpo,drecs=self.base.raw_gradients(group);expected=self.flat(dpo);ce_sum=0.0
            for pair in group:
                if self.masks[pair['segment_id']]:
                    loss,cg=nn.value_and_grad(self.model,self.independent_focus_loss)(self.model,pair)
                    mx.eval(loss,cg);cf=self.flat(cg);ce_sum+=float(loss.item())/2
                    expected={k:expected[k]+self.alpha*cf[k]/2 for k in expected};mx.eval(expected)
                    del loss,cg,cf;gc.collect();mx.clear_cache()
            files.append(self.compare(actual,tree_unflatten(list(expected.items())),sum(r['loss'] for r in recs)/2,
                sum(r['loss'] for r in drecs)/2+self.alpha*ce_sum,group,output/f'combined-mean-{label}.json',save,item,label='mean separately combined raw gradients versus independent components'))
            del actual,dpo,expected;gc.collect();mx.clear_cache()
        return files
