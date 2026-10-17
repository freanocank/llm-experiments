"""Supplementary read-only identity, scorer-link and structural-evidence audit."""
from collections import Counter
import math
from replay_pilot_support_20260927 import *
from diagnose_replay_data_20260927 import findings

def main():
    audit=read(REPORT/'independent-audit.json')
    assert audit['status']=='PASS'
    config,summary=read(PROTOCOL),read(REPORT/'summary.json')
    capacity=read(REPORT/'capacity.json')['systems']
    sources=[item(REPORT/'summary.json'),item(REPORT/'independent-audit.json'),item(REPORT/'capacity.json')]
    cases=[];checks=[];count=0
    for split,oldfile in [('dev200','reports/strong-sft-grpo-low-lr-20260924/comparison.local.json'),('regression300','reports/independent-test300-20260927/comparison.local.json')]:
        path=ROOT/oldfile;old=read(path);rows=read(REPORT/f'{split}.comparison.json')
        sources.extend([item(path),item(REPORT/f'{split}.comparison.json')])
        assert len(old)==len(rows)
        for a,b in zip(old,rows):
            assert all(a[k]==b[k] for k in ['segment_id','group_id','source','reference','module'])
        systems=['G_parent','random_matched','targeted','SFT_S']
        for arm,spec in config['arms'].items():
            rawpath=ROOT/spec['run']/f'outputs/{split}.jsonl'
            raw=read_jsonl(rawpath);scorepath=REPORT/f'{split}__{arm}.scores.json';score=read(scorepath)
            sources.extend([item(rawpath),item(scorepath)])
            assert len(raw)==len(score)==len(rows)
            for x,y,z in zip(raw,score,rows):
                assert x['segment_id']==y['segment_id']==z['segment_id'] and x['group_id']==z['group_id']
                assert x['raw_text'].strip()==z['translations'][arm]
                assert y['COMET']==z['COMET'][arm]
                assert len(x['generated_token_ids'])==x['output_tokens']
                assert x['stop_reason'] in ['eos','max_tokens','length']
                assert all(isinstance(t,int) for t in x['generated_token_ids'])
                count+=1
            expected_none=bool(capacity[f'{split}__{arm}']['overflow'])
            assert all((x['COMET'] is None)==expected_none for x in score)
            assert all(v['COMET'] is None or math.isfinite(v['COMET']) for v in score)
            d=summary['splits'][split]['diagnostics'][arm]
            assert d['caps']==sum(x['stop_reason']!='eos' for x in raw)
            assert d['empty']==sum(not x['raw_text'].strip() for x in raw)
            checks.append({'split':split,'arm':arm,'rows':len(rows),'stop_reasons':dict(Counter(x['stop_reason'] for x in raw)),'raw_to_comparison_and_score_ids_equal':True})
        for r in rows:
            flags={arm:findings(r['source'],r['translations'][arm]) for arm in systems}
            assert all(flags[arm]==r['checks'][arm] for arm in systems)
            if any(v['syntax_review_flags'] or v['large_dynamic_repetition'] for v in flags.values()):
                cases.append({'split':split,'segment_id':r['segment_id'],'group_id':r['group_id'],'module':r['module'],'source':r['source'],'reference':r['reference'],
                    'translations':{a:r['translations'][a] for a in systems},'checks':flags,'model_review':'PENDING_CONTEXTUAL_ADJUDICATION','human_review':'NOT_RUN'})
    assert count==1000
    save(REPORT/'structural-review-cases.json',cases,exclusive=True)
    result={'status':'PASS','utc':utc(),'full_new_raw_outputs_linked':count,'checks':checks,'structural_review_items':len(cases),
        'review_counts_are_not_human_error_rates':True,'human_review':'NOT_RUN','sources':sources}
    save(REPORT/'output-link-audit.json',result,exclusive=True)
    print(json.dumps({k:v for k,v in result.items() if k!='sources'}),flush=True)

if __name__=='__main__':main()
