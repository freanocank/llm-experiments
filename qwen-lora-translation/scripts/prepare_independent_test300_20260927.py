"""Open the already frozen test only after recording the execution protocol."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
import random
import shutil
import sys
import traceback
from importlib import metadata

from independent_test_support_20260927 import *
from corpus_rules import normalized
from final_eval_support import sample_ids

def main():
    p = protocol()
    assert p['status'] == 'PREREGISTERED_BEFORE_TEST_TEXT_ACCESS'
    assert not RUN.exists(), 'Do not overwrite a prior attempt'
    for directory in (RUN/'inputs',RUN/'outputs',RUN/'logs',REPORT,QUEUE):
        directory.mkdir(parents=True,exist_ok=True)
    save(RUN/'run-manifest.json',{'status':'preparing','protocol_sha256':sha(PROTOCOL),
        'created_utc':utc(),'training_updates':0,'test_population':300},exclusive=True)
    verify(p['required_files'])
    for c in p['candidates']:
        assert sha(ROOT/c['adapter']) == c['sha256']
    event('hash_preflight_passed_before_test_text_access')
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True, trust_remote_code=False)
    metric_tok = AutoTokenizer.from_pretrained('/home/researcher/Models/metrics/xlm-roberta-large-tokenizer',local_files_only=True)
    event('test_opened_for_fixed_execution_and_integrity_checks',reference_access='alignment and capacity only; no model or prompt changes')
    source = rows(PACKAGE/'evaluation/test.inputs.jsonl')
    refs = rows(PACKAGE/'evaluation/test.references.jsonl')
    canonical = rows(PACKAGE/'canonical/test.jsonl')
    assert len(source)==len(refs)==len(canonical)==300
    assert len({r['segment_id'] for r in source})==300
    base_prompt = read(PACKAGE/'prompt.json')
    ready, scoring, capacities = [], [], []
    for index,(s,r,c) in enumerate(zip(source,refs,canonical),1):
        assert s['segment_id']==r['segment_id']==c['segment_id']
        assert s['source']==r['source']==c['source']
        assert r['reference']==c['target']
        assert s['leakage_group_id']==c['leakage_group_id'] and s['split']=='test'
        messages=s['messages']
        assert [m['role'] for m in messages]==['system','user']
        assert messages[0]['content']==base_prompt['system']
        tokens=tok.apply_chat_template(messages, tokenize=True,return_dict=False,
            add_generation_prompt=True,**base_prompt['chat_template_kwargs'])
        assert len(tokens)+512<=4096, 'Unmodified prompt exceeds local capacity'
        prompt={'index':index,'segment_id':s['segment_id'],'group_id':s['leakage_group_id'],
            'source':s['source'],'module':s['module'],'context':s['context'],
            'messages':messages,'tokens':tokens,'split':'test'}
        ready.append(prompt)
        scoring.append({k:v for k,v in prompt.items() if k not in ('messages','tokens')})
        scoring[-1].update(reference=r['reference'],key=c['key'])
        capacities.append({'segment_id':s['segment_id'],'source':len(metric_tok.encode(s['source'],add_special_tokens=True)),
            'reference':len(metric_tok.encode(r['reference'],add_special_tokens=True)),'local_prompt':len(tokens)})
    # No row removal or replacement is permitted if any isolation check fails.
    audits={}
    test_sets={'id':{r['segment_id'] for r in canonical},'group':{r['leakage_group_id'] for r in canonical},
               'normalized_source':{normalized(r['source']) for r in canonical}}
    for name,path in p['training_and_development_files'].items():
        others=rows(ROOT/path)
        other_sets={'id':{r['segment_id'] for r in others},'group':{r['leakage_group_id'] for r in others},
                    'normalized_source':{normalized(r['source']) for r in others}}
        audits[name]={'count':len(others),'intersections':{k:sorted(test_sets[k]&other_sets[k]) for k in test_sets}}
    capacity_ok=all(r['source']<=512 and r['reference']<=512 for r in capacities)
    leakage_ok=all(not values for a in audits.values() for values in a['intersections'].values())
    save(RUN/'inputs/preflight.json',{'utc':utc(),'source_ref_capacity_pass':capacity_ok,'leakage_pass':leakage_ok,
        'audits':audits,'capacity':capacities,'test_schema':list(source[0]),'reference_schema':list(refs[0]),
        'groups':len(test_sets['group']),'challenge_opened':False},exclusive=True)
    assert leakage_ok, 'Test overlaps a training or development set; no test rows removed'
    assert capacity_ok, 'Full source/reference exceeds frozen COMET capacity; no truncation or exclusion'
    for filename,values in [('prompts.jsonl',ready),('scoring_rows.jsonl',scoring)]:
        with (RUN/'inputs'/filename).open('x') as stream:
            for value in values:
                stream.write(json.dumps(value,ensure_ascii=False)+'\n')
    cost=10*sum(reserve_usd(api_payload(r['messages'])) for r in ready)
    save(RUN/'inputs/budget-preflight.json',{'nominal_requests':3000,'first_attempt_reservation_usd':cost,
        'hard_cap_usd':p['api']['hard_cap_usd'],'peak_rates_usd_per_million':{'input':0.3,'output':1.2},
        'estimate_is_not_invoice':True},exclusive=True)
    assert cost<=p['api']['hard_cap_usd'], 'Nominal first-attempt conservative reservation exceeds budget'
    rng=random.Random(42)
    review_ids=sample_ids(ready,60,rng)
    assignments=[]
    for identity in review_ids:
        names=[r['system'] for r in p['candidates']]+['DS_01'];rng.shuffle(names)
        assignments.append({'segment_id':identity,'candidate_to_cell':dict(zip('ABCDE',names))})
    save(RUN/'inputs/blind-review-assignment.json',{'sampling':'source module x source word length, proportional, seed42',
        'before_output_access':True,'assignments':assignments,'human_review_status':'NOT_RUN'},exclusive=True)
    versions={name:metadata.version(name) for name in ('transformers','sacrebleu','unbabel-comet','torch','numpy')}
    save(RUN/'inputs/evaluation-environment.json',{'python':sys.version,'versions':versions},exclusive=True)
    paths=[PROTOCOL,*[Path(i['path']) for i in p['required_files']]]
    for candidate in p['candidates']:
        paths += [ROOT/candidate['adapter'],(ROOT/candidate['adapter']).parent/'adapter_config.json']
    paths += [ROOT/v for v in p['training_and_development_files'].values()]
    paths += sorted((RUN/'inputs').glob('*.json*'))
    # Freeze generation and preparation code now; scoring code is fixed before model outputs.
    paths += [ROOT/'scripts'/name for name in p['generation_source_files']]
    unique=sorted(set(paths))
    save(RUN/'inputs/freeze.json',{'utc':utc(),'files':[item(x) for x in unique]},exclusive=True)
    save(RUN/'run-manifest.json',{'status':'prepared','created_utc':read(RUN/'run-manifest.json')['created_utc'],
        'protocol_sha256':sha(PROTOCOL),'freeze_sha256':sha(RUN/'inputs/freeze.json'),
        'test_population':300,'test_groups':len(test_sets['group']),'training_updates':0,'challenge_opened':False})
    event('preflight_complete',records=300,groups=len(test_sets['group']),conservative_first_attempt_usd=cost,
          max_source_metric_tokens=max(r['source'] for r in capacities),max_reference_metric_tokens=max(r['reference'] for r in capacities))

if __name__=='__main__':
    try:main()
    except BaseException:
        if (RUN/'logs').exists():
            (RUN/'logs/preparation-failure.txt').write_text(traceback.format_exc())
        raise
