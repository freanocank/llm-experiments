"""Write or verify the complete two-stage batch receipt after rechecking all results."""
from materials import *
if __name__=='__main__':
    locks=[verify(obj(B/(name+'_lock.json'))) for name in ('design','analysis','analysis_v2','prediction','exploration')]
    assert obj(B/'recheck.json')['status']=='PASS'
    assert sum(x['records'] for x in obj(B/'checks.json').values())==3840
    configs=[];runs=[]
    for stage in ['early','test']:
        for m in MODELS:
            f=B/(m+'_'+stage+'_run01')
            configs.append(obj(f/'settings.json'))
            runs.extend([f/'settings.json',f/'finished.json',f/'records.jsonl',B/(m+'_'+stage+'.log')])
    cfg=configs[0]
    dest=B/'run-manifest.json'
    rec=obj(ROOT/'.project/templates/run-manifest.json')
    rec.update(experiment_id='term-sense-interp',run_id=B.name,
        created_utc=obj(dest)['created_utc'] if dest.exists() else now(),status='complete',validation_status='passed',
        question='Does retaining an earlier margin and its change improve fixed-probability forecasts of competing-list hits on 60 new headwords?',
        baseline_run_id=PILOT.name,changes_from_baseline=['60 different target words with 240 new sources.','Historical ridge fits and two locked stages, with new length-matched prompt pairs.','Candidate continuation and vocabulary-gap rankings are auxiliary.'],
        code={'commit':locks[0]['git_head'],'dirty':True,'provenance':'Hashes pin local scripts. Analysis V2 fixes a field collision in an unused draft before outcomes.'},
        environment={'python':cfg['python'],'platform':cfg['platform'],'torch':cfg['torch'],'transformers':cfg['transformers'],'numpy':locks[0]['numpy'],'dependencies_file':None},
        model=[dict(id=c['model'][0],revision=c['model'][1],tokenizer_id=c['model'][0],tokenizer_revision=c['model'][1],eos=c['eos'],device=c['device'],dtype=c['dtype'],attention=c['attention']) for c in configs[:2]],
        command=[c['command'] for c in configs],
        notes=['The model checkpoints were never updated. Historic predictor fits use the earlier pilot only.','The design lock precedes all queries. Two additional analysis locks precede test generation. The prediction lock binds the two completed early runs before new G/E queries.','Exploration of first-token switches was added after Qwen test results and before Yi finished.','Identical outputs may be semantically inappropriate. All labels here are fixed-list matches. Human judgments are not present.','The run folders are immutable. Use a fresh ID for future studies.'])
    rec['generation'].update(do_sample=False,seed=cfg['seed'],eos_token_ids=[c['eos'] for c in configs[:2]],max_new_tokens=12,
                             other_stop_rules='Greedy argmax. Stop on a decoded newline token or EOS.',
                             postprocessing='Strip first line after excluding EOS.')
    inputs={x['path']:x for lock in locks[:3] for x in lock['files']}
    for name in ('design_lock.json','analysis_lock.json','analysis_v2_lock.json','input_audit.py','exploration_lock.json','alternatives.py','exploration.md','viewer.html.in','viewer.py','receipt.py','recheck.py'):
        i=info(B/name);inputs[i['path']]=i
    extra=info(PILOT/'packs.txt');inputs[extra['path']]=extra
    rec['inputs']=[inputs[k] for k in sorted(inputs)]
    rec['outputs']=[info(p) for p in runs]+[info(B/n) for n in ('predictions.jsonl','prediction_lock.json','input_audit.json','alternatives.json','checks.json','outcomes.csv','estimates.json','sensitivity.json','recheck.json','新词验证看板.html')]
    if dest.exists():assert obj(dest)==rec
    else:put(dest,rec)
    print('Verified',len(rec['inputs']),'inputs and',len(rec['outputs']),'outputs.')
