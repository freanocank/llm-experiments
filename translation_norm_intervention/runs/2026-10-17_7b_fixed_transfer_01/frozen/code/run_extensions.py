"""Execute one frozen fixed-condition extension, preserving failures and raw arrays."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
from pathlib import Path

import numpy as np
import torch

from extension_support import Evidence, load_cases, radial_checks, seal, verify_inputs, write_json
from model_ops import Engine, cache_arrays, distribution_difference, log_probabilities
from radial_intervention import RadialScale
from restoration import RestorableEngine, VectorHook
from streaming_cpu import StreamingCPUEngine


class Extension:
    def __init__(self,run,model):
        self.run=run;self.repository=Path.cwd().resolve()
        verify_inputs(run,self.repository)
        if (run/'results.jsonl').exists():raise FileExistsError('Use a new run ID')
        self.protocol=json.loads((run/'frozen/protocol.json').read_text())
        self.cases=load_cases(run);self.kind=self.protocol['kind']
        self.e=Evidence(run);self.e.status('loading_model')
        cls=StreamingCPUEngine if self.kind=='replication' else RestorableEngine if self.kind=='restoration' else Engine
        self.engine=cls(model,self.protocol)
        self.clean={};self.clean_logits={};self.clean_vectors={}

    def evaluate(self,case,layer=None,alpha=1.,position=None):
        if self.kind!='sentence':return self.engine.condition(case,layer,alpha,position)
        first,cache,hook=self.engine.prefill(case,layer,alpha,position)
        generated=self.engine.generate_cached(first,cache)
        return {'sample_id':case['id'],'lemma':case['lemma'],'sense':case['sense'],'split':case['split'],
                'prompt_sha256':case['prompt_sha256'],'layer':layer,'alpha':alpha,'hook':hook,
                'target_position':case['target_position'],'readout_position':case['readout_position'],
                'intervened_position':case['target_position'] if position is None else position,
                'generation':generated},first.numpy()

    def append(self,case,record,vector,phase,kind,**vectors):
        record.update(record_id=f"{case['id']}__{phase}__{kind}__L{record['layer']}__a{record['alpha']}",
                      phase=phase,condition_kind=kind)
        if phase!='baseline':
            base=self.clean[case['id']]
            record['distribution_vs_baseline']=distribution_difference(torch.from_numpy(self.clean_logits[case['id']]),torch.from_numpy(vector))
            record['output_changed']=record['generation']['token_ids']!=base['generation']['token_ids']
            if self.kind!='sentence':
                record['delta_candidate_margin']=record['candidate_margin']-base['candidate_margin']
                record['delta_mean_candidate_margin']=record['mean_candidate_margin']-base['mean_candidate_margin']
            radial_checks(self.e,record)
        self.e.append(record,vector,**vectors)

    def baseline(self,case):
        if case['id'] in self.clean:return
        if self.kind=='restoration':
            self.engine.restore_spec=None
            self.engine.capture_sites=sorted({(s['layer'],case['target_position']) for s in self.protocol['settings']}
                                             |{(15,case['readout_position']),(27,case['readout_position'])})
        record,vector=self.evaluate(case)
        if self.kind=='restoration':
            self.clean_vectors[case['id']]=self.engine.last_vectors.copy()
            self.engine.capture_sites=[]
        self.clean[case['id']]=record;self.clean_logits[case['id']]=vector.copy()
        self.append(case,record,vector,'baseline','clean')

    def qualify(self):
        for case in self.cases:
            if case['split']=='exploration':self.baseline(case)
        observations=[]
        for case in self.cases:
            if case['split']!='exploration':continue
            generation=self.clean[case['id']]['generation'];text=generation['text']
            compact=text.strip(' \n\r\t。.!！?？\"\'“”‘’')
            if self.kind=='sentence':
                passed=generation['stop_reason']=='eos' and sum('\u4e00'<=c<='\u9fff' for c in text)>=4
            else:passed=1<=len(compact)<=8 and all('\u4e00'<=c<='\u9fff' for c in compact)
            observations.append({'sample_id':case['id'],'text':text,'form_pass':passed})
        count=sum(x['form_pass'] for x in observations)
        write_json(self.run/'taskability.json',{'status':'QUALIFIED' if count>=30 else 'FAIL','passes':count,'total':36,
                   'interventions_before_qualification':0,'observations':observations,
                   'limit':'Form only; not semantic correctness. No cases are dropped.'})
        self.e.check('task_form_before_interventions',count>=30,passes=count,total=36)
        self.e.status('task_qualified',passes=count)

    def cache_probe(self,case,layer,alpha,spec=None,label='radial'):
        if self.kind=='restoration':self.engine.restore_spec=spec
        first,cache,_=self.engine.prefill(case,layer,alpha)
        if self.kind!='sentence':
            for candidate, tokens in case['candidate_ids'].items():
                cached=self.engine.score_cached(first,cache,tokens)
                ids=case['input_ids']+tokens
                indices=torch.arange(len(case['input_ids'])-1,len(ids)-1,device=self.engine.device)
                with ExitStack() as stack:
                    if spec is not None:
                        stack.enter_context(VectorHook(self.engine.model.model.layers[spec['node']],spec['position'],len(ids),spec['clean'],spec['mode']))
                    if layer is not None:
                        stack.enter_context(RadialScale(self.engine.model.model.layers[layer],case['target_position'],alpha,len(ids)))
                    logits=self.engine.forward(ids,keep=indices,use_cache=False).logits[0].detach().float().cpu()
                values=[float(log_probabilities(row)[token]) for row,token in zip(logits,tokens)]
                error=max(abs(a-b) for a,b in zip(cached['token_logprobs'],values))
                self.e.check('cached_candidate_logprob',error<=.25,label=label,layer=layer,alpha=alpha,candidate=candidate,max_error=error)
        prefix=case['candidate_ids']['correct'][:2]
        current=first
        for count in range(len(prefix)+1):
            ids=case['input_ids']+prefix[:count]
            with ExitStack() as stack:
                if spec is not None:
                    stack.enter_context(VectorHook(self.engine.model.model.layers[spec['node']],spec['position'],len(ids),spec['clean'],spec['mode']))
                if layer is not None:
                    stack.enter_context(RadialScale(self.engine.model.model.layers[layer],case['target_position'],alpha,len(ids)))
                rebuilt=self.engine.forward(ids,use_cache=False).logits[0,-1].detach().float().cpu()
            error=float((current-rebuilt).abs().max())
            name=f'{label}__L{layer}__a{alpha}__prefix{count}'
            path=self.run/'technical-arrays'/f'{name}.npz';path.parent.mkdir(exist_ok=True)
            np.savez_compressed(path,cached=current.numpy(),uncached=rebuilt.numpy())
            self.e.check('cached_vs_full_recompute',error<=.25,label=name,max_error=error,array_file=str(path.relative_to(self.run)))
            if count<len(prefix):
                out=self.engine.forward([prefix[count]],cache)
                current=out.logits[0,-1].detach().float().cpu();cache=out.past_key_values
        if self.kind=='restoration':self.engine.restore_spec=None

    def technical(self):
        case=self.cases[0];base=self.clean[case['id']];vector=self.clean_logits[case['id']]
        for layer in [3,7]:
            fresh,values=self.evaluate(case,layer,1.)
            same=np.array_equal(vector,values) and fresh['generation']==base['generation']
            if self.kind!='sentence':same=same and fresh['candidates']==base['candidates']
            self.e.check('identity_exact',same,layer=layer,max_error=float(np.abs(vector-values).max()))
        _,clean_cache,_=self.engine.prefill(case)
        saved=[(a.clone(),b.clone()) for a,b in cache_arrays(clean_cache)]
        for setting in self.protocol['settings']:
            layer,alpha=setting['layer'],setting['alpha']
            _,changed_cache,_=self.engine.prefill(case,layer,alpha)
            errors=[float((old[:,:,:case['target_position']]-new[:,:,:case['target_position']]).abs().max())
                    for pair,modified in zip(saved,cache_arrays(changed_cache)) for old,new in zip(pair,modified)]
            self.e.check('causal_prefix_kv_exact',max(errors)==0.,layer=layer,alpha=alpha,layer_errors=errors)
            self.cache_probe(case,layer,alpha)
        self.cache_probe(case,None,1.)

    def fixed_conditions(self):
        for case in self.cases:
            self.baseline(case)
            for setting in self.protocol['settings']:
                layer,alpha=setting['layer'],setting['alpha']
                sites=[('target',case['target_position'])]
                if case['split']=='validation':sites += [('function_word',case['function_position']),('readout',case['readout_position'])]
                for kind,position in sites:
                    row,vector=self.evaluate(case,layer,alpha,position)
                    self.append(case,row,vector,'fixed_transfer',kind)
            self.e.status('fixed_conditions',completed_case=case['id'])

    def restore_condition(self,case,setting,node,position,role,mode,phase):
        clean=self.clean_vectors[case['id']][node,position]
        spec={'node':node,'position':position,'clean':clean,'mode':mode}
        self.engine.restore_spec=spec
        row,vector=self.evaluate(case,setting['layer'],setting['alpha'])
        hook=self.engine.last_restore
        self.engine.restore_spec=None
        row.update(restoration=hook.evidence(),restore_node=node,restore_role=role,restore_mode=mode)
        after,before=hook.after,hook.before
        if mode in {'norm','full'}:ok=abs(float(after.norm()/clean.norm())-1)<=1e-6
        else:ok=abs(float(after.norm()/before.norm())-1)<=1e-6
        if mode in {'direction','full'}:ok=ok and float(torch.nn.functional.cosine_similarity(after,clean,dim=0))>=.999999
        else:ok=ok and float(torch.nn.functional.cosine_similarity(after,before,dim=0))>=.999999
        if mode=='full':ok=ok and torch.equal(after,clean)
        if mode=='none':ok=ok and torch.equal(after,before)
        self.e.check('restoration_geometry',ok,sample=case['id'],node=node,role=role,**hook.evidence())
        self.append(case,row,vector,phase,f'{role}_n{node}_{mode}',restore_before=before.numpy(),restore_after=after.numpy(),restore_clean=clean.numpy())
        if case is self.cases[0]:self.cache_probe(case,setting['layer'],setting['alpha'],spec,f'restore_{role}_n{node}_{mode}')

    def restoration(self):
        for case in self.cases:self.baseline(case)
        starters={f'{lemma}_{sense}_01' for lemma,sense in [('bank','finance'),('bank','river'),('bat','sport'),('bat','animal'),('crane','machine'),('crane','bird')]}
        for case in self.cases:
            for setting in self.protocol['settings']:
                sites=[(setting['layer'],case['target_position'],'source'),(15,case['readout_position'],'readout')]
                if case['id'] in starters:sites.append((27,case['readout_position'],'final_readout'))
                for node,position,role in sites:
                    for mode in self.protocol['restoration_modes']:
                        self.restore_condition(case,setting,node,position,role,mode,'positive_control' if role=='final_readout' else 'restoration')
            self.e.status('restoration',completed_case=case['id'])

    def run_all(self):
        self.qualify();self.technical()
        if self.kind=='restoration':self.restoration()
        else:self.fixed_conditions()
        self.e.check('complete_fixed_design',len(self.e.rows)==self.protocol['expected_records'],records=len(self.e.rows),expected=self.protocol['expected_records'])
        self.e.finish(self.engine)
        manifest=json.loads((self.run/'run-manifest.json').read_text())
        manifest['generation']['eos_token_ids']=sorted(self.engine.eos_ids);write_json(self.run/'run-manifest.json',manifest)
        seal(self.run,self.repository,validation='RUNTIME_CHECKS_PASS_INDEPENDENT_AUDIT_PENDING')


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--model',type=Path,required=True)
    a=p.parse_args();run=a.run.resolve()
    try:
        with torch.inference_mode():Extension(run,a.model).run_all()
    except Exception as error:
        write_json(run/'failure.json',{'status':'failed','type':type(error).__name__,'error':str(error)})
        write_json(run/'status.json',{'status':'failed','error':str(error)})
        seal(run,Path.cwd().resolve(),status='failed',validation='FAILED_RUNTIME_CHECK')
        raise


if __name__=='__main__':main()
