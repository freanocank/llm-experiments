"""Independent CPU readback of budgets, full output populations and metrics."""
import math
import numpy as np
from collections import Counter
from sacrebleu.metrics import BLEU,CHRF
from replay_pilot_support_20260927 import *

def main():
    check_frozen();config=read(PROTOCOL);summary=read(REPORT/'summary.json')
    verify(read(REPORT/'analysis-manifest.json')['files'])
    initial=[];total_outputs=0
    pairs=read(ROOT/'data/prepared/ek2-replay-paired-v1-20260927/paired_order.json')['pairs']
    original={r['segment_id']:r for r in read_jsonl(ROOT/'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/train_sft.jsonl')}
    for pair in pairs:
        a,b=[original[pair[k]] for k in ['targeted','random_matched']]
        assert a['module']==b['module'] and a['tokens']['supervised']==b['tokens']['supervised']==pair['supervised_tokens']
    for arm,spec in config['arms'].items():
        run=ROOT/spec['run'];manifest=read(run/'run-manifest.json');assert manifest['status']=='complete';verify(manifest['files'])
        train=read_jsonl(run/'logs/train_steps.jsonl');assert [r['step'] for r in train]==list(range(1,257))
        assert [r['segment_id'] for r in train]==[r[arm] for r in pairs]
        assert sum(r['supervised_tokens'] for r in train)==13616
        assert all(math.isfinite(r['loss']) and math.isfinite(r['gradient_norm_before_clip']) for r in train)
        assert all(abs(r['learning_rate']-2.5e-6)<1e-11 for r in train)
        result=read(run/'outputs/result.json');assert result['selected_step']==256 and result['parent_sha256']==config['initializer_sha256']
        for checkpoint in result['checkpoints']:verify(checkpoint['files'])
        initial.append(result['initial_valid_loss'])
        for f in ['technical-probe-audit.json','reload-check.json']:assert read(run/'outputs'/f)['status']=='PASS'
        for split,n in [('dev200',200),('regression300',300)]:
            rr=read_jsonl(run/f'outputs/{split}.jsonl');assert len(rr)==n and len({r['segment_id'] for r in rr})==n
            total_outputs+=len(rr)
    assert abs(initial[0]-initial[1])<=1e-7 and total_outputs==1000
    bootstrap=np.load(REPORT/'bootstrap.npz');checks=[]
    for split,info in summary['splits'].items():
        rows=read(REPORT/f'{split}.comparison.json');assert len(rows)==info['records']
        refs=[r['reference'] for r in rows]
        arms=list(rows[0]['translations'])
        groups=sorted({r['group_id'] for r in rows});idx=[[i for i,r in enumerate(rows) if r['group_id']==g] for g in groups]
        draws=np.random.default_rng(42).integers(0,len(groups),(2000,len(groups)))
        for arm in arms:
            texts=[r['translations'][arm] for r in rows];cs=[r['COMET'][arm] for r in rows]
            for metric,scorer in [('BLEU',BLEU(tokenize='zh',smooth_method='exp',effective_order=False)),('chrF',CHRF(char_order=6,word_order=0,beta=2))]:
                v=scorer.corpus_score(texts,[refs]).score;assert abs(v-info['metrics'][metric][arm])<1e-10
                for sample in [1,511,1555]:
                    inds=[i for gi in draws[sample] for i in idx[gi]]
                    public=scorer.corpus_score([texts[i] for i in inds],[[refs[i] for i in inds]]).score
                    assert abs(public-bootstrap[f'{split}__{metric}__{arm}'][sample])<1e-10
            if all(c is not None for c in cs):assert abs(sum(cs)/len(cs)-info['metrics']['COMET'][arm])<1e-10
            else:assert all(c is None for c in cs) and info['metrics']['COMET'][arm] is None
        for metric in ['COMET','BLEU','chrF']:
            diff=info['comparisons'][metric]['pairs']['targeted_minus_random_matched']
            if diff['delta'] is not None:
                a=bootstrap[f'{split}__{metric}__targeted'];b=bootstrap[f'{split}__{metric}__random_matched']
                assert np.allclose(np.quantile(a-b,[.025,.975]),diff['ci95'],rtol=0,atol=1e-12)
        checks.append({'split':split,'records':len(rows),'systems':len(arms),'all_public_metrics_recomputed':True})
    receipt={'status':'PASS','utc':utc(),'training_steps_per_arm':256,'supervised_tokens_per_arm':13616,
        'full_new_outputs':total_outputs,'same_parent':True,'initial_loss_difference':initial[1]-initial[0],
        'exact_pairwise_module_target_token_matching':True,'fixed_final_step':256,'all_1000_outputs_retained':True,
        'new_COMET_scores':summary['actual_new_COMET_scores'],'no_partial_system_COMET_means':True,
        'public_bootstrap_spotcheck_draws':[1,511,1555],'checks':checks,'challenge_opened':False,
        'scope':'EXPLORATORY_POST_TEST_REPAIR','human_review':'NOT_RUN','summary_file':item(REPORT/'summary.json')}
    save(REPORT/'independent-audit.json',receipt,exclusive=True);print(json.dumps(receipt),flush=True)

if __name__=='__main__':main()
