"""Separate DPO/UL differentiation on unchanged full rejected sequences.

UL excludes exactly the selected bad token from the vocabulary normalizer.
The independent gradient is a detached, negative weighted CE derivative.
"""
import gc
import math
import numpy as np
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_unflatten
from error_span_anchor_objective_20261009 import SpanAnchoredObjective
from accumulation_objective_20261003 import AccumulatedObjective


class ErrorTokenULObjective(SpanAnchoredObjective):
    def __init__(self,model,config,reference,sequence_logp,sft_loss,masks):
        self.model=model;self.config=config;self.masks=masks
        self.base=AccumulatedObjective(model,'dpo',config,reference,sequence_logp,sft_loss)
        self.alpha=config['local_alpha']

    def selected_logits(self,model,pair):
        positions=self.masks[pair['segment_id']]
        assert positions and len(set(positions))==len(positions)
        tokens=self.base.tensor(pair['rejected_tokens']);prefix=pair['prefix']
        logits=model.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
        selected=mx.take(logits[0],mx.array(positions,dtype=mx.int32),axis=0)
        targets=mx.take(tokens[0,prefix:],mx.array(positions,dtype=mx.int32),axis=0)
        return selected,targets

    def local_loss(self,model,pair):
        z,targets=self.selected_logits(model,pair)
        excluded=mx.where(mx.arange(z.shape[-1])[None,:]==targets[:,None],-mx.inf,z)
        all_lse=mx.logsumexp(z,axis=-1);other_lse=mx.logsumexp(excluded,axis=-1)
        return mx.mean(all_lse-other_lse),z,targets

    def weighted_ce(self,model,pair,coefficient):
        z,targets=self.selected_logits(model,pair)
        nll=nn.losses.cross_entropy(z,targets,reduction='none')
        return mx.mean(nll*mx.stop_gradient(coefficient))

    def components(self,pair,alpha=None):
        a=self.alpha if alpha is None else alpha
        self.model.train()
        (loss,cp,rp),dg=nn.value_and_grad(self.model,self.base.single_loss)(self.model,pair)
        mx.eval(loss,cp,rp,dg);d=self.flat(dg);u=None;ul=0.0
        positions=self.masks[pair['segment_id']]
        if positions and a:
            self.model.train()
            (value,z,targets),ug=nn.value_and_grad(self.model,self.local_loss)(self.model,pair)
            mx.eval(value,z,targets,ug);ul=float(value.item());u=self.flat(ug)
        ref=self.base.reference[pair['segment_id']]
        cp=float(cp.item());rp=float(rp.item());dl=float(loss.item())
        margin=self.config['DPO_beta']*((cp-rp)-(ref['chosen_logp']-ref['rejected_logp']))
        assert abs(dl-(max(0,-margin)+math.log1p(math.exp(-abs(margin)))))<1e-4
        combined=d if u is None else {k:d[k]+a*u[k] for k in d}
        mx.eval(combined)
        assert all(bool(mx.all(mx.isfinite(v)).item()) for v in combined.values())
        assert all(math.isfinite(v) for v in [dl,ul,cp,rp,margin]) and ul>=0
        return combined,dict(segment_id=pair['segment_id'],loss=dl+a*ul,dpo_loss=dl,
            error_unlikelihood=ul,local_alpha=a,focus_tokens=len(positions) if a else 0,
            focus_positions=positions if a else [],
            extra_focus_input_tokens=len(pair['rejected_tokens'])-1 if positions and a else 0,
            chosen_logp=cp,rejected_logp=rp,ref_chosen_logp=ref['chosen_logp'],ref_rejected_logp=ref['rejected_logp'],
            preference_margin=margin,chosen_tokens=pair['chosen_target_tokens'],rejected_tokens=pair['rejected_target_tokens'],
            optimized_rejected_tokens=pair['rejected_target_tokens'])

    def independent_local(self,pair):
        # Same full context, two separately differentiated objectives.
        (value,z,targets),actual=nn.value_and_grad(self.model,self.local_loss)(self.model,pair)
        mx.eval(value,z,targets,actual)
        excluded=mx.where(mx.arange(z.shape[-1])[None,:]==targets[:,None],-mx.inf,z)
        odds=mx.exp(mx.take_along_axis(z,targets[:,None],axis=-1).squeeze(-1)-mx.logsumexp(excluded,axis=-1))
        coefficient=mx.stop_gradient(-odds);mx.eval(coefficient)
        weighted,expected=nn.value_and_grad(self.model,self.weighted_ce)(self.model,pair,coefficient)
        mx.eval(weighted,expected)
        arr=np.asarray(z).astype(np.float64);ids=np.asarray(targets).astype(int)
        maximum=arr.max(axis=1);all_lse=maximum+np.log(np.exp(arr-maximum[:,None]).sum(axis=1))
        lp=arr[np.arange(len(ids)),ids]-all_lse
        independent=-np.log(-np.expm1(lp))
        other=arr.copy();other[np.arange(len(ids)),ids]=-np.inf
        other_max=other.max(axis=1);other_lse=other_max+np.log(np.exp(other-other_max[:,None]).sum(axis=1))
        softplus=np.logaddexp(0,arr[np.arange(len(ids)),ids]-other_lse)
        probability=np.exp(lp)
        return float(value.item()),actual,expected,dict(logits=arr,ids=ids,logp=lp,
            probabilities=probability,independent_ul=independent,softplus_ul=softplus,
            detached_coefficient=np.asarray(coefficient).astype(np.float64))

    def technical_probes(self,legacy,masked_pairs,output,save,item):
        assert len(masked_pairs)==4
        short=min(masked_pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))
        long=max(masked_pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))
        files=[]
        for label,pair in [('legacy',legacy),('new-short',short),('new-long',long)]:
            g,r=self.components(pair,0)
            (loss,cp,rp),old=nn.value_and_grad(self.model,self.base.single_loss)(self.model,pair)
            mx.eval(loss,cp,rp,old)
            assert r['chosen_logp']==float(cp.item()) and r['rejected_logp']==float(rp.item())
            files.append(self.compare(tree_unflatten(list(g.items())),old,r['loss'],float(loss.item()),[pair],
                output/f'alpha-zero-{label}.json',save,item,exact=True,label='alpha0 original DPO exact'))
            del g,old,loss,cp,rp;gc.collect();mx.clear_cache()
        group=[short,long];a,recs=self.raw_gradients(group,0);b,old=self.base.raw_gradients(group)
        files.append(self.compare(a,b,sum(r['loss'] for r in recs)/2,sum(r['loss'] for r in old)/2,group,
            output/'alpha-zero-group.json',save,item,exact=True,label='alpha0 original DPO accumulation exact'))
        del a,b;gc.collect();mx.clear_cache()
        for i,pair in enumerate(masked_pairs,1):
            value,actual,expected,numeric=self.independent_local(pair)
            dest=output/f'ul-{i}-logits.npz';np.savez_compressed(dest,**numeric)
            independent=float(numeric['independent_ul'].mean())
            value_ok=abs(value-independent)<=1e-4 and np.max(np.abs(numeric['independent_ul']-numeric['softplus_ul']))<=1e-10
            probability=numeric['probabilities']
            direction=bool(np.all(probability>0) and np.all(probability<1) and np.all(numeric['detached_coefficient']<0))
            # d UL / d z_bad = p_bad > 0. Descent therefore lowers the bad logit locally.
            save(output/f'ul-{i}-formula.json',dict(status='PASS' if value_ok and direction else 'FAIL',
                pair=pair,mask=self.masks[pair['segment_id']],full_selected_vocab_logits=item(dest),
                value=value,independent_value=independent,loss_difference=abs(value-independent),
                positive_bad_logit_derivatives=probability.tolist(),negative_detached_CE_weights=numeric['detached_coefficient'].tolist(),
                formula='-log(-expm1(logp)); softplus(bad-other_lse); derivative bad_logit=p_bad',formal_updates=0),exclusive=True)
            # compare writes all parameter gradients on failure before throwing.
            files.append(self.compare(actual,expected,value,independent,[pair],output/f'ul-gradient-{i}.json',save,item,
                label='stable UL versus detached negative weighted CE; all496 LoRA'))
            assert value_ok and direction,'UL formula/direction failure; complete pair and vocabulary logits saved'
            del actual,expected,numeric;gc.collect();mx.clear_cache()
        for label,group in [('legacy-long',[legacy,long]),('new-short-long',[short,long])]:
            actual,recs=self.raw_gradients(group)
            base,baserecs=self.base.raw_gradients(group);expected=self.flat(base);aux=0.0
            for pair in group:
                if self.masks[pair['segment_id']]:
                    value,ug,ind,numeric=self.independent_local(pair)
                    cf=self.flat(ind);aux+=float(numeric['independent_ul'].mean())/2
                    expected={k:expected[k]+self.alpha*cf[k]/2 for k in expected};mx.eval(expected)
                    del ug,ind,cf,numeric;gc.collect();mx.clear_cache()
            files.append(self.compare(actual,tree_unflatten(list(expected.items())),sum(r['loss'] for r in recs)/2,
                sum(r['loss'] for r in baserecs)/2+self.alpha*aux,group,output/f'combined-mean-{label}.json',save,item,
                label='raw separately differentiated UL+DPO mean before clip'))
            del actual,base,expected;gc.collect();mx.clear_cache()
        assert len(files)==10
        return files
