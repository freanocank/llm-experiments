"""Same UL value, with only the selected vocabulary normalization on CPU64.

The model, packed weights, DPO loss and all adapter updates remain unchanged FP32.
Float64 avoids cancellation in the independent UL versus CE gradient gate.
"""
import numpy as np
import mlx.core as mx
import mlx.nn as nn
from error_token_ul_objective_v2_20261009 import ErrorTokenULObjective as Original

class ErrorTokenULObjective(Original):
    def local_loss(self,model,pair):
        raw,targets=self.selected_logits(model,pair)
        with mx.stream(mx.cpu):
            z=raw.astype(mx.float64)
            excluded=mx.where(mx.arange(z.shape[-1])[None,:]==targets[:,None],-mx.inf,z)
            value=mx.mean(mx.logsumexp(z,axis=-1)-mx.logsumexp(excluded,axis=-1))
        return value,raw,targets

    def weighted_ce(self,model,pair,coefficient):
        raw,targets=self.selected_logits(model,pair)
        with mx.stream(mx.cpu):
            z=raw.astype(mx.float64)
            coefficient=mx.array(coefficient,dtype=mx.float64)
            # Explicit independent CE; avoid a second max-shift normalization.
            ce=mx.logsumexp(z,axis=-1)-mx.take_along_axis(z,targets[:,None],axis=-1).squeeze(-1)
            value=mx.mean(ce*mx.stop_gradient(coefficient))
        return value,raw,targets

    def independent_local(self,pair):
        (value,raw,targets),actual=nn.value_and_grad(self.model,self.local_loss)(self.model,pair)
        mx.eval(value,raw,targets,actual)
        with mx.stream(mx.cpu):
            z=raw.astype(mx.float64)
            excluded=mx.where(mx.arange(z.shape[-1])[None,:]==targets[:,None],-mx.inf,z)
            odds=mx.exp(mx.take_along_axis(z,targets[:,None],axis=-1).squeeze(-1)-mx.logsumexp(excluded,axis=-1))
            coefficient=mx.stop_gradient(-odds)
        mx.eval(coefficient)
        (weighted,replayed_raw,replayed_targets),expected=nn.value_and_grad(self.model,self.weighted_ce)(self.model,pair,np.asarray(coefficient))
        mx.eval(weighted,replayed_raw,replayed_targets,expected)
        assert bool(mx.array_equal(raw,replayed_raw).item()) and bool(mx.array_equal(targets,replayed_targets).item()), "UL and independent CE forward point differ"
        arr=np.asarray(raw).astype(np.float64);ids=np.asarray(targets).astype(int)
        maximum=arr.max(axis=1);all_lse=maximum+np.log(np.exp(arr-maximum[:,None]).sum(axis=1))
        lp=arr[np.arange(len(ids)),ids]-all_lse
        other=arr.copy();other[np.arange(len(ids)),ids]=-np.inf
        other_max=other.max(axis=1);other_lse=other_max+np.log(np.exp(other-other_max[:,None]).sum(axis=1))
        return float(value.item()),actual,expected,dict(logits=arr,ids=ids,logp=lp,probabilities=np.exp(lp),
            independent_ul=-np.log(-np.expm1(lp)),softplus_ul=np.logaddexp(0,arr[np.arange(len(ids)),ids]-other_lse),
            detached_coefficient=np.asarray(coefficient).astype(np.float64))
