"""Keep DPO61 intact; select two different, frozen full sequences for UL only."""
import json,hashlib
from pathlib import Path
import mlx.core as mx
from error_token_ul_objective_v9_20261009 import ErrorTokenULObjective as FrozenUL

class ErrorTokenULObjective(FrozenUL):
    def __init__(self,model,config,reference,sequence_logp,sft_loss,masks):
        super().__init__(model,config,reference,sequence_logp,sft_loss,masks)
        info=config['auxiliary_contexts'];raw=Path(info['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==info['sha256']
        self.contexts={r['segment_id']:r for r in json.loads(raw)['rows']}
        assert len(self.contexts)==4
        self.context_calls={sid:0 for sid in self.contexts}

    def selected_logits(self,model,pair):
        c=self.contexts[pair['segment_id']]
        assert c['original_DPO_tokens']==pair['rejected_tokens']
        assert c['source']==pair['source'] and c['project_target']==pair['project_target']
        assert c['prefix']==pair['prefix'] and c['mask']==self.masks[pair['segment_id']]
        self.context_calls[pair['segment_id']]+=1
        tokens=self.base.tensor(c['conditioning_tokens']);prefix=c['prefix']
        logits=model.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
        selected=mx.take(logits[0],mx.array(c['mask'],dtype=mx.int32),axis=0)
        targets=mx.take(tokens[0,prefix:],mx.array(c['mask'],dtype=mx.int32),axis=0)
        return selected,targets

    def components(self,pair,alpha=None):
        combined,record=super().components(pair,alpha)
        if record['focus_tokens']:
            c=self.contexts[pair['segment_id']]
            record['extra_focus_input_tokens']=len(c['conditioning_tokens'])-1
            record['extra_ul_discarded_pullback_input_tokens']=len(c['conditioning_tokens'])-1
            record['UL_conditioning_refreshed']=c['refreshed']
            record['UL_conditioning_tokens_sha256']=hashlib.sha256(json.dumps(c['conditioning_tokens'],separators=(',',':')).encode()).hexdigest()
            record['UL_conditioning_target_ids']=c['target_token_ids']
        return combined,record
