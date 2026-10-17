"""Read-only independent recomputation of every test score and selected bootstrap draws."""
import math
import statistics
from datetime import datetime
import numpy as np
from sacrebleu import corpus_bleu, corpus_chrf
from independent_test_support_20260927 import *
from corpus_rules import normalized,syntax_flags

def require(condition,message):
    if not condition:raise ValueError(message)

def close(a,b):
    if a is None or b is None:
        require(a is None and b is None,'Missing value was converted to a number')
        return
    require(math.isfinite(a) and math.isfinite(b) and abs(a-b)<1e-9,f'Numerical mismatch: {a}, {b}')

def main():
    frozen=check_frozen();verify(read(RUN/'inputs/analysis-freeze.json')['files'])
    summary=read(REPORT/'summary.json');verify(read(REPORT/'analysis-manifest.json')['files'])
    verify(read(RUN/'inputs/supplement-freeze.json')['files'])
    verify(read(RUN/'inputs/supplement-fix-freeze.json')['files'])
    withheld=read(REPORT/'supplementary-capacity-v2.json')['overflow']
    prompts=rows(RUN/'inputs/prompts.jsonl');data=read(REPORT/'comparison.local.json')
    canonical=rows(PACKAGE/'canonical/test.jsonl');reference=rows(PACKAGE/'evaluation/test.references.jsonl')
    require(len(data)==len(prompts)==len(canonical)==len(reference)==300,'Population count')
    require(len({r['segment_id'] for r in data})==300,'Duplicate identity')
    for d,p,c,r in zip(data,prompts,canonical,reference):
        require(d['segment_id']==p['segment_id']==c['segment_id']==r['segment_id'],'Identity alignment')
        require(d['source']==p['source']==c['source']==r['source'],'Source alignment')
        require(d['reference']==c['target']==r['reference'],'Reference alignment')
        require(d['group_id']==c['leakage_group_id'],'Group alignment')
    p=protocol();ts={k:{r[key] if k!='source' else normalized(r[key]) for r in data} for k,key in [('id','segment_id'),('group','group_id'),('source','source')]}
    for label,path in p['training_and_development_files'].items():
        training=rows(ROOT/path)
        for key,field in [('id','segment_id'),('group','leakage_group_id'),('source','source')]:
            values={r[field] if key!='source' else normalized(r[field]) for r in training}
            require(not ts[key]&values,f'{label} leakage in {key}')
    direct={};outputs={};refs=[r['reference'] for r in data];verified_api_requests=0
    for cell in cells():
        out=check_outputs(cell,prompts);outputs[cell]=out
        verify(read(RUN/f'outputs/{cell}.complete.json')['files'])
        scores=rows(REPORT/f'{cell}.scores.jsonl')
        values=[];texts=[]
        for i,(d,o,s) in enumerate(zip(data,out,scores)):
            require(o['raw_text'].strip()==d['translations'][cell],'Translation differs from original')
            require(s['segment_id']==d['segment_id'] and s['cell']==cell,'Score identity')
            if cell not in withheld:
                require(max(s['token_lengths'].values())<=510,'Scored COMET exceeds historical scorer guard')
                require(s['COMET'] is not None,'Complete system missing a score')
            else:
                require(s['COMET'] is None,'Withheld system was partly averaged')
            close(s['COMET'],d['COMET'][cell]);values.append(s['COMET']);texts.append(o['raw_text'].strip())
            require(syntax_flags(d['source'],texts[-1])==d['format_review_flags'][cell],'Format flags differ')
            if cell.startswith('DS_'):
                payload=api_payload(prompts[i]['messages']);request=json.dumps(payload,ensure_ascii=False).encode()
                require(hashlib.sha256(request).hexdigest()==o['payload_sha256'],'API prompt or settings differ')
                provider=o['provider_response'];choice=provider['choices'][0]
                require((choice['message'].get('content') or '')==o['raw_text'],'Provider text differs')
                require(choice['finish_reason']==o['stop_reason'],'Provider stop reason differs')
                require(not choice['message'].get('reasoning_content'),'Provider reasoning mode differed')
                usage=provider['usage'];require(usage==o['usage'],'Usage differs')
                require(usage['completion_tokens']<=512,'Provider completion exceeded frozen budget')
                bound=len(json.dumps(payload['messages'],ensure_ascii=False).encode())+256
                require(usage['prompt_tokens']<=bound,'Token budget reservation underestimated actual input')
                verified_api_requests+=1
        direct[cell]={'COMET':None if cell in withheld else statistics.fmean(values),'BLEU':corpus_bleu(texts,[refs],tokenize='zh',smooth_method='exp',use_effective_order=False).score,
            'chrF':corpus_chrf(texts,[refs],char_order=6,word_order=0,beta=2).score}
        for m,v in direct[cell].items():close(v,summary['metrics'][m][cell])
    require(verified_api_requests==3000,'API request population')
    ledger=rows(RUN/'logs/api-reservations.jsonl')
    reserved=math.fsum(r['reservation_usd'] for r in ledger)
    require(reserved<=5 and len(ledger)>=3000,'Hard API budget')
    close(reserved,summary['api_run']['conservative_reserved_usd'])
    successes={(c,r['segment_id'],r['attempt']) for c,values in outputs.items() if c.startswith('DS_') for r in values}
    entries={(r['cell'],r['segment_id'],r['attempt']) for r in ledger}
    require(len(entries)==len(ledger) and successes<=entries,'Every paid attempt recorded before completion')
    events=rows(RUN/'logs/events.jsonl')
    opened=min(datetime.fromisoformat(e['utc']) for e in events if e['phase']=='test_opened_for_fixed_execution_and_integrity_checks')
    require(datetime.fromisoformat(p['created_utc'])<opened,'Protocol was not frozen before opening test')
    first_output=min(datetime.fromisoformat(e['utc']) for e in events if e['phase'] in ('local_progress','api_progress'))
    require(datetime.fromisoformat(read(RUN/'inputs/analysis-freeze.json')['utc'])<first_output,'Analysis code freeze after outputs')
    # Independently replay selected bootstrap samples using only public corpus APIs.
    names=sorted({r['group_id'] for r in data});groups=[[i for i,r in enumerate(data) if r['group_id']==g] for g in names]
    draw=np.random.default_rng(42).integers(0,len(groups),(2000,len(groups)))
    repeat=np.random.default_rng(20260927).integers(0,10,(2000,10))
    stored=np.load(REPORT/'bootstrap.npz');cache={key:stored[key] for key in stored.files};require(np.array_equal(cache['repeat_draws'],repeat),'Repeat sampling differs')
    gs=['G_seed42','G_seed43','G_seed44'];ds=[f'DS_{i:02}' for i in range(1,11)]
    for iteration in (1,137,511,1023,1555,1998):
        indices=[i for g in draw[iteration] for i in groups[g]]
        sampled_refs=[refs[i] for i in indices]
        for cell in cells():
            sampled=[data[i]['translations'][cell] for i in indices]
            check={'BLEU':corpus_bleu(sampled,[sampled_refs],tokenize='zh',smooth_method='exp',use_effective_order=False).score,
                'chrF':corpus_chrf(sampled,[sampled_refs],char_order=6,word_order=0,beta=2).score}
            if cell not in withheld:check['COMET']=statistics.fmean(data[i]['COMET'][cell] for i in indices)
            for metric,value in check.items():close(value,float(cache[metric+'__'+cell][iteration]))
    both=[]
    for m in ('COMET','BLEU','chrF'):
        gmean=statistics.fmean(direct[c][m] for c in gs) if all(direct[c][m] is not None for c in gs) else None
        dmean=statistics.fmean(direct[c][m] for c in ds) if all(direct[c][m] is not None for c in ds) else None
        close(gmean,summary['comparisons'][m]['GRPO_mean']);close(dmean,summary['comparisons'][m]['DeepSeek_mean'])
        if gmean is None or dmean is None:
            require(summary['comparisons'][m]['delta'] is None and summary['comparisons'][m]['paired_group_plus_repeat_ci95'] is None,'Missing primary comparison was calculated')
            if m in ('COMET','BLEU'):both.append(False)
            continue
        differences=[]
        for b in range(2000):
            differences.append(statistics.fmean(float(cache[m+'__'+c][b]) for c in gs)-statistics.fmean(float(cache[m+'__'+ds[j]][b]) for j in repeat[b]))
        for actual,expected in zip(np.quantile(differences,[.025,.975]),summary['comparisons'][m]['paired_group_plus_repeat_ci95']):close(float(actual),expected)
        if m in ('COMET','BLEU'):both.append(min(np.quantile(differences,[.025,.975]))>0)
    winners=[c for c in gs if all(direct[c][m] is not None and all(direct[d][m] is not None for d in ds) and direct[c][m]>statistics.fmean(direct[d][m] for d in ds) for m in ('COMET','BLEU'))]
    require(winners==summary['point_winners_both_primary_metrics'],'Point winner rule differs')
    require((len(winners)==3 and all(both))==summary['stable_numeric_lead_rule_met'],'Primary rule differs')
    review=read(RUN/'inputs/blind-review-assignment.json')['assignments']
    require(len(review)==60 and len({r['segment_id'] for r in review})==60,'Blind sample size')
    require(all(set(r['candidate_to_cell'].values())==set(['SFT_S',*gs,'DS_01']) for r in review),'Blind candidate assignment')
    require(summary['actual_COMET_scores']==300*(14-len(withheld)),'Complete-system scored count')
    require(summary['primary_endpoint_status']=='NOT_COMPUTABLE_FULL_TEXT_OVERFLOW','Primary failure omitted')
    for cell,bad in withheld.items():
        ns=rows(REPORT/f'{cell}.scores.jsonl')
        observed={r['segment_id'] for r in ns if max(r['token_lengths'].values())>512}
        require(observed=={r['segment_id'] for r in bad},'Overflow identities changed')
    result={'status':'PASS','utc':utc(),'independent_records':300,'groups':len(groups),'full_text_scores':summary['actual_COMET_scores'],
        'score_records_with_explicit_nulls':4200,'withheld_systems':list(withheld),'primary_endpoint':'NOT_COMPUTABLE',
        'local_outputs':1200,'API_successes':3000,'API_attempts':len(ledger),'API_conservative_reserved_usd':reserved,
        'all_public_corpus_metrics_recomputed':direct,'bootstrap_public_API_spotcheck_iterations':[1,137,511,1023,1555,1998],
        'bootstrap_interval_2000_draws_recomputed':True,'frozen_sources_pass':True,'leakage_pass':True,
        'no_output_exclusions':True,'no_partial_system_COMET_mean':True,'no_truncation_in_scoring':True,'blind_sample_rows':60,
        'human_review':'NOT_RUN','challenge':'NOT_OPENED',
        'provider_models':summary['api_run']['returned_models'],
        'provider_model_identifier_consistent':len(summary['api_run']['returned_models'])==1,
        'limitations':['Model pretraining exposure unknown','Only23 held-out source groups','Three GRPO branches share one SFT','API alias and fingerprints recorded; exact backend weights not independently identifiable'],
        'files':[item(REPORT/'summary.json'),item(REPORT/'comparison.local.json'),item(PROTOCOL),item(Path(__file__))]}
    save(REPORT/'independent-audit.json',result,exclusive=True)
    print(json.dumps({k:v for k,v in result.items() if k not in ('all_public_corpus_metrics_recomputed','files')},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
