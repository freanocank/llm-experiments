"""Independent full-sequence log-softmax gradient check of completion-only SFT."""
import gc
import math
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten

def probe(model,pair,loss_fn,output,save,item):
    tokens=mx.array([pair['chosen_tokens']],dtype=mx.int32)
    def direct(model):
        logits=model.language_model(tokens[:,:-1]).logits.astype(mx.float32)
        lp=nn.log_softmax(logits,axis=-1)
        gathered=mx.take_along_axis(lp,tokens[:,1:][...,None],axis=-1).squeeze(-1)
        return -gathered[:,pair['prefix']-1:].sum()/pair['chosen_target_tokens']
    model.train()
    loss,grad=nn.value_and_grad(model,loss_fn)(model,tokens,pair['prefix'])
    independent,other=nn.value_and_grad(model,direct)(model)
    mx.eval(loss,independent,grad,other)
    a,b=dict(tree_flatten(grad)),dict(tree_flatten(other))
    assert a.keys()==b.keys() and len(a)==496
    diffs={k:float(mx.max(mx.abs(a[k].astype(mx.float32)-b[k].astype(mx.float32))).item()) for k in a}
    finite=all(bool(mx.all(mx.isfinite(x)).item()) for x in list(a.values())+list(b.values()))
    norm2=sum(float(mx.sum(x.astype(mx.float32)**2).item()) for x in a.values())
    err2=sum(float(mx.sum((a[k].astype(mx.float32)-b[k].astype(mx.float32))**2).item()) for k in a)
    relative=math.sqrt(err2/max(norm2,1e-30));delta=abs(float(loss.item())-float(independent.item()))
    passed=finite and math.isfinite(norm2) and norm2>0 and max(diffs.values())<=1e-5 and relative<=1e-5 and delta<=1e-4
    record={'status':'PASS' if passed else 'FAIL','segment_id':pair['segment_id'],'full_pair_input':pair,'formal_optimizer_updates':0,'finite_gradients':finite,'gradient_tensor_count':496,'loss':float(loss.item()),'direct_logsoftmax_completion_mean':float(independent.item()),'loss_difference':delta,'gradient_max_absolute_difference':max(diffs.values()),'gradient_relative_L2':relative,'gradient_differences':diffs,'complete_chosen_sequence':len(pair['chosen_tokens']),'completion_tokens_including_EOS':pair['chosen_target_tokens'],'absolute_tolerance':1e-5,'relative_tolerance':1e-5,'loss_tolerance':1e-4}
    if not passed:
        for label,values in [('sft',a),('independent',b)]:
            f=output.with_name(output.stem+'-'+label+'.safetensors');mx.save_safetensors(str(f),values);record[label+'_gradients']=item(f)
    save(output,record,exclusive=True)
    del loss,independent,grad,other,a,b,tokens;gc.collect();mx.clear_cache()
    assert passed,'SFT completion mask/gradient mismatch; full inputs and gradients saved.'
    return item(output)
