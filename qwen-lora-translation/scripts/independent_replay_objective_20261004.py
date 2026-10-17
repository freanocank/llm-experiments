"""Mean two DPO gradients plus one disjoint completion-mean CE gradient, then one clip."""
import gc
import math
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten, tree_unflatten
from accumulation_objective_20261003 import AccumulatedObjective

class IndependentReplayObjective:
    def __init__(self,model,config,reference,sequence_logp,sft_loss,weight):
        self.model=model;self.config=config;self.sft_loss=sft_loss;self.weight=weight
        self.dpo=AccumulatedObjective(model,'dpo',config,reference,sequence_logp,sft_loss)

    def replay_loss(self,model,row):
        return self.sft_loss(model,mx.array([row['tokens']],dtype=mx.int32),row['prefix'])

    def combined_loss(self,model,group,replay):
        return self.dpo.mean_loss(model,group)+self.weight*self.replay_loss(model,replay)

    def raw_gradients(self,group,replay):
        gradients,samples=self.dpo.raw_gradients(group)
        if self.weight==0:
            return gradients,samples,{'weight':0.,'loss':None,'optimized_tokens':0,'forward_calls':0,'segment_id':None}
        self.model.train()
        loss,replay_grad=nn.value_and_grad(self.model,self.replay_loss)(self.model,replay)
        mx.eval(loss,replay_grad)
        a,b=dict(tree_flatten(gradients)),dict(tree_flatten(replay_grad))
        assert a.keys()==b.keys() and len(a)==496
        finite=mx.all(mx.stack([mx.all(mx.isfinite(v)) for v in b.values()]));mx.eval(finite)
        assert bool(finite.item()) and math.isfinite(float(loss.item()))
        # Accumulate every component before clipping. No parameters/Adam are changed here.
        combined={k:a[k]+self.weight*b[k].astype(mx.float32) for k in a};mx.eval(combined)
        dpo_norm2=sum(float(mx.sum(v**2).item()) for v in a.values())
        replay_norm2=sum(float(mx.sum(v.astype(mx.float32)**2).item()) for v in b.values())
        dot=sum(float(mx.sum(a[k]*b[k].astype(mx.float32)).item()) for k in a)
        result={'weight':self.weight,'loss':float(loss.item()),'optimized_tokens':replay['target_tokens'],
            'forward_calls':1,'segment_id':replay['segment_id'],'group_id':replay['group_id'],
            'dpo_raw_gradient_norm':math.sqrt(dpo_norm2),'replay_raw_gradient_norm':math.sqrt(replay_norm2),
            'component_gradient_cosine':dot/math.sqrt(max(dpo_norm2*replay_norm2,1e-30))}
        del gradients,replay_grad,a,b,loss,finite;gc.collect();mx.clear_cache()
        return tree_unflatten(list(combined.items())),samples,result

    @staticmethod
    def compare(a,b,output,save,item,extra):
        a,b=dict(tree_flatten(a)),dict(tree_flatten(b));assert a.keys()==b.keys() and len(a)==496
        mx.eval(a,b)
        differences={k:float(mx.max(mx.abs(a[k]-b[k])).item()) for k in a}
        norm2=sum(float(mx.sum(a[k]**2).item()) for k in a)
        error2=sum(float(mx.sum((a[k]-b[k])**2).item()) for k in a)
        relative=math.sqrt(error2/max(norm2,1e-30))
        passed=math.isfinite(norm2) and norm2>0 and max(differences.values())<=1e-5 and relative<=1e-5
        result={'status':'PASS' if passed else 'FAIL','gradient_tensor_count':496,
            'gradient_max_absolute_difference':max(differences.values()),'gradient_relative_L2':relative,
            'gradient_differences':differences,'formal_optimizer_updates':0,'tolerance':1e-5,**extra}
        if not passed:
            for tag,tensors in [('accumulated',a),('independent',b)]:
                path=output.with_name(output.stem+'-'+tag+'.safetensors');mx.save_safetensors(str(path),tensors);result[tag+'_gradients']=item(path)
        save(output,result,exclusive=True);assert passed,'Numerical mismatch retained; do not widen tolerance'
        return item(output)

    def probe_short(self,group,replay,output,save,item):
        accumulated,samples,replay_record=self.raw_gradients(group,replay)
        loss,direct=nn.value_and_grad(self.model,self.combined_loss)(self.model,group,replay);mx.eval(loss,direct)
        expected=sum(x['loss'] for x in samples)/2+self.weight*replay_record['loss']
        difference=abs(float(loss.item())-expected)
        result=self.compare(accumulated,direct,output,save,item,{'type':'INDEPENDENT_THREE_LOSS_GRAPH_SHORTEST_COMPONENTS',
            'full_pair_inputs':group,'full_replay_input':replay,'loss_difference':difference,'samples':samples,'replay':replay_record,
            'peak_metal_gb':mx.get_peak_memory()/1e9,'long_joint_three_graph_not_run':True})
        assert difference<=1e-4
        del accumulated,direct,loss;gc.collect();mx.clear_cache();return result

    def probe_long_replay(self,replay,output,save,item):
        # Independent identity for the longest complete replay. No three long graphs are co-resident.
        self.model.train()
        loss,mean_grad=nn.value_and_grad(self.model,self.replay_loss)(self.model,replay)
        def summed(model,row):
            return -self.dpo.sequence_logp(model,mx.array([row['tokens']],dtype=mx.int32),row['prefix'])/row['target_tokens']
        second,sum_grad=nn.value_and_grad(self.model,summed)(self.model,replay);mx.eval(loss,mean_grad,second,sum_grad)
        result=self.compare(mean_grad,sum_grad,output,save,item,{'type':'LONGEST_REPLAY_CE_MEAN_VS_CE_SUM_DIV_TOKEN_COUNT',
            'full_replay_input':replay,'loss_difference':abs(float(loss.item())-float(second.item())),
            'peak_metal_gb':mx.get_peak_memory()/1e9,'long_joint_three_graph_not_run':True})
        assert abs(float(loss.item())-float(second.item()))<=1e-4
        del loss,second,mean_grad,sum_grad;gc.collect();mx.clear_cache();return result
