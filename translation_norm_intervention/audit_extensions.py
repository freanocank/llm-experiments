"""Independent model-free design, tokenizer, first-logit and geometry audit."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from transformers import AutoTokenizer

from extension_support import load_cases, seal, verify_inputs, write_json


def logprobs(x):
    x=x.astype(np.float64); maximum=x.max()
    return x-(maximum+np.log(np.exp(x-maximum).sum()))


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--model',type=Path,required=True)
    args=p.parse_args();run=args.run.resolve();repository=Path.cwd().resolve()
    verify_inputs(run,repository)
    protocol=json.loads((run/'frozen/protocol.json').read_text());kind=protocol['kind']
    cases={c['id']:c for c in load_cases(run)}
    tokenizer=AutoTokenizer.from_pretrained(args.model,local_files_only=True,use_fast=True)
    vocab=json.loads((args.model/'config.json').read_text())['vocab_size']
    manifest=json.loads((run/'run-manifest.json').read_text());eos=set(manifest['generation']['eos_token_ids'])
    rows=[json.loads(x) for x in (run/'results.jsonl').read_text().splitlines()]
    failures=[];count=0;max_first_error=0.;max_kl_error=0.
    def check(name,ok,**details):
        nonlocal count
        count+=1
        if not ok:failures.append({'name':name,**details})
    expected=set()
    starters={'bank_finance_01','bank_river_01','bat_sport_01','bat_animal_01','crane_machine_01','crane_bird_01'}
    for case in cases.values():
        cid=case['id'];expected.add(f'{cid}__baseline__clean__LNone__a1.0')
        check('prompt_hash',hashlib.sha256(case['prompt'].encode()).hexdigest()==case['prompt_sha256'],sample=cid)
        check('tokenizer_replay',tokenizer.encode(case['prompt'],add_special_tokens=False)==case['input_ids'],sample=cid)
        a,b=case['target_char_range']
        check('source_alignment',case['prompt'][a:b]==case['lemma'] and tokenizer.decode([case['input_ids'][case['target_position']]]).strip()==case['lemma'],sample=cid)
        check('positions',case['function_position']<case['target_position']<case['readout_position']==len(case['input_ids'])-1,sample=cid)
        for setting in protocol['settings']:
            layer,alpha=setting['layer'],setting['alpha']
            if kind=='restoration':
                sites=[(layer,'source','restoration'),(15,'readout','restoration')]
                if cid in starters:sites.append((27,'final_readout','positive_control'))
                for node,role,phase in sites:
                    for mode in ['none','norm','direction','full']:
                        expected.add(f'{cid}__{phase}__{role}_n{node}_{mode}__L{layer}__a{alpha}')
            else:
                for site in (['target','function_word','readout'] if case['split']=='validation' else ['target']):
                    expected.add(f'{cid}__fixed_transfer__{site}__L{layer}__a{alpha}')
    ids=[r['record_id'] for r in rows]
    check('complete_design',set(ids)==expected and len(ids)==len(set(ids))==protocol['expected_records'],actual=len(ids),expected=len(expected))
    baselines={};no_restoration={}
    for row in rows:
        cid=row['sample_id'];case=cases[cid]
        with np.load(run/row['array_file']) as array:
            first=array['logits'].copy()
            check('finite_full_logits',first.shape==(vocab,) and bool(np.isfinite(first).all()),record=row['record_id'])
            lp=logprobs(first);generation=row['generation'];tokens=generation['token_ids'];scores=generation['token_logprobs']
            check('greedy_first',bool(tokens) and tokens[0]==int(first.argmax()),record=row['record_id'])
            error=abs(scores[0]-float(lp[tokens[0]]));max_first_error=max(max_first_error,error)
            check('generation_first_lp',error<1e-9,record=row['record_id'])
            check('generation_lengths',len(tokens)==len(scores) and len(tokens)<=protocol['max_new_tokens'] and bool(np.isfinite(scores).all()),record=row['record_id'])
            check('generation_stop',(generation['stop_reason']=='eos')==(tokens[-1] in eos) and (tokens[-1] in eos or len(tokens)==protocol['max_new_tokens']),record=row['record_id'])
            check('decoded_output',generation['text']==tokenizer.decode(tokens,skip_special_tokens=True) and generation['raw_text']==tokenizer.decode(tokens,skip_special_tokens=False),record=row['record_id'])
            check('prompt_binding',row['prompt_sha256']==case['prompt_sha256'],record=row['record_id'])
            if kind!='sentence':
                for name,s in row['candidates'].items():
                    check('candidate_ids',s['token_ids']==case['candidate_ids'][name],record=row['record_id'])
                    check('candidate_first_lp',abs(s['token_logprobs'][0]-lp[s['token_ids'][0]])<1e-9,record=row['record_id'])
                    check('candidate_arithmetic',abs(sum(s['token_logprobs'])-s['total_logprob'])<1e-9 and abs(s['mean_logprob']*len(s['token_ids'])-s['total_logprob'])<1e-9,record=row['record_id'])
                correct,competing=row['candidates']['correct'],row['candidates']['competing']
                check('candidate_margin',abs(correct['total_logprob']-competing['total_logprob']-row['candidate_margin'])<1e-9,record=row['record_id'])
                check('mean_margin',abs(correct['mean_logprob']-competing['mean_logprob']-row['mean_candidate_margin'])<1e-9,record=row['record_id'])
            if row['phase']=='baseline':baselines[cid]=(first,lp,row)
            else:
                clean,clean_lp,base=baselines[cid]
                kl=float((np.exp(clean_lp)*(clean_lp-lp)).sum())
                error=abs(kl-row['distribution_vs_baseline']['kl_clean_to_changed']);max_kl_error=max(max_kl_error,error)
                check('independent_kl',error<1e-9,record=row['record_id'])
                check('max_logit_error',abs(float(np.abs(clean-first).max())-row['distribution_vs_baseline']['max_logit_error'])<1e-9,record=row['record_id'])
                check('output_change_flag',row['output_changed']==(tokens!=base['generation']['token_ids']),record=row['record_id'])
                hook=row['hook']
                check('radial_hook',hook['interventions']==1 and hook['hook_calls']==1 and abs(hook['norm_ratio']/row['alpha']-1)<=.006 and hook['cosine_before_after']>=.99998,record=row['record_id'])
                if kind!='sentence':
                    check('candidate_delta',abs(row['candidate_margin']-base['candidate_margin']-row['delta_candidate_margin'])<1e-9,record=row['record_id'])
                if kind=='restoration':
                    before,after,target=[array[k].astype(np.float64) for k in ['restore_before','restore_after','restore_clean']]
                    mode=row['restore_mode'];expected_norm=np.linalg.norm(target if mode in {'norm','full'} else before)
                    direction=target if mode in {'direction','full'} else before
                    cosine=float(np.dot(after,direction)/(np.linalg.norm(after)*np.linalg.norm(direction)))
                    check('independent_restoration_geometry',abs(np.linalg.norm(after)/expected_norm-1)<1e-6 and cosine>=.999999,record=row['record_id'])
                    check('restoration_once',row['restoration']['calls']==1,record=row['record_id'])
                    if mode in {'none','full'}:check('exact_restore',np.array_equal(after,target if mode=='full' else before),record=row['record_id'])
                    if mode=='none':
                        key=(cid,row['layer'],row['alpha'])
                        if key in no_restoration:check('no_restore_site_identity',np.array_equal(no_restoration[key],first),record=row['record_id'])
                        else:no_restoration[key]=first
                    if row['restore_role']=='final_readout' and mode=='full':
                        check('architectural_first_logit_positive_control',np.array_equal(first,clean),record=row['record_id'])
    runtime=json.loads((run/'technical-checks.json').read_text())
    check('runtime_checks',runtime['status']=='PASS' and all(x['passed'] for x in runtime['checks']))
    for item in runtime['checks']:
        if item['name']=='cached_vs_full_recompute':
            with np.load(run/item['array_file']) as pair:
                error=float(np.abs(pair['cached']-pair['uncached']).max())
                check('independent_cache_gate',error<=.25 and abs(error-item['max_error'])<1e-9,label=item['label'])
    report={'status':'PASS' if not failures else 'FAIL','checks':count,'records':len(rows),'errors':failures,
            'max_first_lp_recompute_error':max_first_error,'max_kl_recompute_error':max_kl_error,
            'scope':'Frozen hashes; complete design; tokenizer replay; raw first logits, KL, score arithmetic, outputs, restoration geometry and saved cache pairs.',
            'limits':'Later-token scores are measured outputs, not independently re-inferred. No independent human semantic audit. Reused exposed cases are not a new independent test.'}
    write_json(run/'independent-audit.json',report)
    if failures:raise AssertionError(failures[:5])
    seal(run,repository,validation='NUMERICAL_DESIGN_PASS_HUMAN_SEMANTICS_NOT_RUN')
    print(json.dumps({k:v for k,v in report.items() if k not in ['scope','limits','errors']}))


if __name__=='__main__':main()
