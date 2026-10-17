"""Read-only second calculation of shortlist, pair intervals and checkpoint identity."""
import numpy as np
from replay_dose_support_20260928_v2 import *

def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cfg=read(PROTOCOL);summary=read(REPORT/'summary.json');decision=read(REPORT/'dev-selection.json')
    for arm in cfg['arms']:
        for step in [64,128]:
            for split in ['dev200','regression300']:
                p=ROOT/cfg['generation_run']/f'inputs/{split}__{arm}_{step:03}.json';meta=read(p)
                assert meta['adapter']['path']==str(endpoint_path(arm,step)/'adapters.safetensors')
                verify([meta['adapter'],meta['protocol'],meta['source_rows']])
    for split,data in summary['splits'].items():
        bs=np.load(REPORT/f'{split}.bootstrap.npz')
        ds=[f'DS_{i:02}' for i in range(1,11)]
        draw=np.random.default_rng(20260927).integers(0,10,(2000,10))
        for metric in ['COMET','BLEU','chrF']:
            values=data['metrics'][metric];expected=data['comparisons'][metric]
            dmean=sum(values[k] for k in ds)/10
            assert abs(dmean-expected['DeepSeek10_mean'])<1e-12
            db=np.vstack([bs[f'{metric}__{k}'] for k in ds]);samples=np.array([np.mean(db[draw[i],i]) for i in range(2000)])
            for pair,record in expected['pairs'].items():
                a,b=pair.split('_minus_');ref=dmean if b=='DeepSeek10' else values[b]
                if values[a] is None or ref is None:
                    assert record['delta'] is None and record['ci95'] is None;continue
                assert abs(values[a]-ref-record['delta'])<1e-12
                rhs=samples if b=='DeepSeek10' else bs[f'{metric}__{b}']
                assert np.allclose(np.quantile(bs[f'{metric}__{a}']-rhs,[.025,.975]),record['ci95'],atol=1e-12,rtol=0)
    d=summary['splits']['dev200'];allowed=[]
    for k,v in decision['eligibility'].items():
        flags=d['diagnostics'][k];c=d['metrics']['COMET'][k];b=d['metrics']['BLEU'][k]
        ok=(c is not None and c>=d['metrics']['COMET']['G_parent'] and b>=d['metrics']['BLEU']['G_parent']
            and flags['caps']==flags['empty']==flags['large_dynamic_repetition']==0
            and flags['syntax_review_candidates']<=d['diagnostics']['G_parent']['syntax_review_candidates'])
        assert ok==v['eligible']
        if ok:allowed.append(k)
    allowed.sort(key=lambda k:(int(k.rsplit('_',1)[1]),-d['metrics']['COMET'][k],-d['metrics']['BLEU'][k],k))
    assert allowed==decision['eligible_order']
    assert decision['provisional_candidate']==(allowed[0] if allowed else None)
    save(REPORT/'decision-and-interval-audit.json',{'status':'PASS','utc':utc(),'selected':decision['provisional_candidate'],
        'dev_gates_independently_recomputed':True,'all_pair_differences_and_intervals_recomputed':True,
        'all8_generation_batches_used_correct_checkpoint':True,'original128_reused':True,
        'summary':item(REPORT/'summary.json'),'decision':item(REPORT/'dev-selection.json')},exclusive=True)
    print('Selection, every paired interval and all generation checkpoint identities verified.')

if __name__=='__main__':main()
