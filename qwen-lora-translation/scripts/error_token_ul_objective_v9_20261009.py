"""Exact first-order UL chain rule with host64 normalization and MLX pullback.

Only six fixed vocabulary rows need double precision. The complete language
model and its derivative remain FP32. A seed VJP and actual VJP are checked bit-for-bit
against the point used to calculate the cotangent. No straight-through loss or
clipped probability is used; the reported scalar is the actual UL, never the
discarded seed pullback.
"""
import math
import numpy as np
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten,tree_unflatten
from error_token_ul_objective_v2_20261009 import ErrorTokenULObjective as Original

class ErrorTokenULObjective(Original):
    @staticmethod
    def normalized(raw,ids):
        z=raw.astype(np.float64);ids=ids.astype(int);n=len(ids)
        maximum=z.max(axis=1)
        all_lse=maximum+np.log(np.exp(z-maximum[:,None]).sum(axis=1))
        other=z.copy();other[np.arange(n),ids]=-np.inf
        other_max=other.max(axis=1)
        other_exp=np.exp(other-other_max[:,None]);other_sum=other_exp.sum(axis=1)
        other_lse=other_max+np.log(other_sum)
        bad=z[np.arange(n),ids];odds=np.exp(bad-other_lse);p=odds/(1+odds)
        g=-p[:,None]*(other_exp/other_sum[:,None]);g[np.arange(n),ids]=p;g/=n
        lp=bad-all_lse
        ce_grad=np.exp(z-all_lse[:,None]);ce_grad[np.arange(n),ids]-=1
        coefficient=-np.exp(lp)/(-np.expm1(lp))
        independent=ce_grad*coefficient[:,None]/n
        ul=all_lse-other_lse;formula=-np.log(-np.expm1(lp))
        assert np.isfinite(g).all() and np.isfinite(independent).all() and np.isfinite(ul).all()
        assert np.all(p>0) and np.all(p<1) and np.all(g[np.arange(n),ids]>0)
        assert np.max(np.abs(g.sum(axis=1)))<1e-12
        assert np.max(np.abs(g-independent))<1e-12 and np.max(np.abs(ul-formula))<1e-12
        # Independent central finite differences in float64 at all selected bad
        # token coordinates, plus deterministic other-vocabulary coordinates.
        errors=[]
        def value(a):
            ma=a.max(axis=1);la=ma+np.log(np.exp(a-ma[:,None]).sum(axis=1))
            o=a.copy();o[np.arange(n),ids]=-np.inf;mo=o.max(axis=1)
            lo=mo+np.log(np.exp(o-mo[:,None]).sum(axis=1))
            return float((la-lo).mean())
        h=1e-4
        for row in range(n):
            for col in dict.fromkeys([int(ids[row]),*np.argsort(z[row])[-8:].tolist(),0,z.shape[1]-1]):
                plus=z.copy();minus=z.copy();plus[row,col]+=h;minus[row,col]-=h
                errors.append(abs((value(plus)-value(minus))/(2*h)-g[row,col]))
        assert max(errors)<1e-8
        return dict(logits=z,ids=ids,logp=lp,probabilities=np.exp(lp),independent_ul=formula,
            softplus_ul=np.logaddexp(0,bad-other_lse),detached_coefficient=coefficient,
            actual_ul=ul,logit_gradient=g,independent_logit_gradient=independent,
            finite_difference_errors=np.array(errors))

    def pullback_at(self,pair,cotangent):
        params=tree_flatten(self.model.trainable_parameters());keys=[k for k,_ in params];values=[v for _,v in params]
        def forward(*leaves):
            self.model.update(tree_unflatten(list(zip(keys,leaves))))
            return self.selected_logits(self.model,pair)[0]
        cotangent=mx.array(np.ascontiguousarray(cotangent,dtype=np.float32));mx.eval(cotangent)
        outputs,gradients=mx.vjp(forward,values,[cotangent]);mx.eval(outputs,gradients)
        self.model.update(tree_unflatten(list(zip(keys,values))))
        raw=outputs[0] if isinstance(outputs,(list,tuple)) else outputs
        assert len(keys)==496 and all(bool(mx.all(mx.isfinite(g)).item()) for g in gradients)
        return np.asarray(raw).copy(),tree_unflatten(list(zip(keys,gradients)))

    def primary_pullback(self,pair):
        self.model.train();raw,ids=self.selected_logits(self.model,pair)
        shape=raw.shape;mx.eval(ids);ids_np=np.asarray(ids).copy()
        # A nonzero detached seed establishes the same differentiated graph.
        # Its complete gradient is evaluated and discarded, never optimized.
        raw_np,discarded=self.pullback_at(pair,np.full(shape,.37,dtype=np.float32))
        del discarded
        numeric=self.normalized(raw_np,ids_np)
        replay,grads=self.pullback_at(pair,numeric['logit_gradient'])
        from pathlib import Path
        folder=Path(self.config.get('numeric_evidence_directory','reports/error-token-ul-cpu64-v9-20261009'))
        folder.mkdir(parents=True,exist_ok=True)
        import time
        dest=folder/f"point-{pair['segment_id']}-{time.time_ns()}.npz"
        if not np.array_equal(replay,raw_np):
            np.savez_compressed(dest,first=raw_np,replayed=replay,ids=ids_np,gradient=numeric['logit_gradient'])
            raise AssertionError('Two same-graph VJP forward points differ; full logits saved')
        return float(numeric['actual_ul'].mean()),grads,numeric

    def independent_local(self,pair):
        value,actual,numeric=self.primary_pullback(pair)
        replay,expected=self.pullback_at(pair,numeric['independent_logit_gradient'])
        assert np.array_equal(replay,numeric['logits'].astype(np.float32)), 'Independent CE pullback point drift'
        return value,actual,expected,numeric

    def components(self,pair,alpha=None):
        a=self.alpha if alpha is None else alpha
        self.model.train()
        (loss,cp,rp),dg=nn.value_and_grad(self.model,self.base.single_loss)(self.model,pair)
        mx.eval(loss,cp,rp,dg);d=self.flat(dg);u=None;ul=0.0
        positions=self.masks[pair['segment_id']]
        if positions and a:
            ul,ug,_=self.primary_pullback(pair);u=self.flat(ug)
        ref=self.base.reference[pair['segment_id']];cp=float(cp.item());rp=float(rp.item());dl=float(loss.item())
        margin=self.config['DPO_beta']*((cp-rp)-(ref['chosen_logp']-ref['rejected_logp']))
        assert abs(dl-(max(0,-margin)+math.log1p(math.exp(-abs(margin)))))<1e-4
        combined=d if u is None else {k:d[k]+a*u[k] for k in d};mx.eval(combined)
        assert all(bool(mx.all(mx.isfinite(v)).item()) for v in combined.values())
        assert all(math.isfinite(v) for v in [dl,ul,cp,rp,margin]) and ul>=0
        return combined,dict(segment_id=pair['segment_id'],loss=dl+a*ul,dpo_loss=dl,error_unlikelihood=ul,
            local_alpha=a,focus_tokens=len(positions) if a else 0,focus_positions=positions if a else [],
            extra_focus_input_tokens=len(pair['rejected_tokens'])-1 if positions and a else 0,
            extra_ul_discarded_pullback_input_tokens=len(pair['rejected_tokens'])-1 if positions and a else 0,
            chosen_logp=cp,rejected_logp=rp,ref_chosen_logp=ref['chosen_logp'],ref_rejected_logp=ref['rejected_logp'],
            preference_margin=margin,chosen_tokens=pair['chosen_target_tokens'],rejected_tokens=pair['rejected_target_tokens'],
            optimized_rejected_tokens=pair['rejected_target_tokens'])
