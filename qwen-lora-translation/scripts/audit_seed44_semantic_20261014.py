#!/usr/bin/env python3
"""Separate readback of Seed44 training budgets, sources, raw tokens and metrics."""
import argparse
import math

from seed44_semantic_support_20261014 import *


def training():
    check_frozen();cfg=read(PROTOCOL);run=ROOT/cfg['arms']['dpo']['run']
    manifest=read(run/'run-manifest.json');assert manifest['status']=='complete';verify(manifest['files'])
    result=read(run/'outputs/result.json');assert result['status']=='COMPLETE'
    assert result['steps']==44 and result['examples_seen']==88
    assert result['chosen_tokens']==7961 and result['optimized_rejected_tokens']==7788
    assert result['parent_sha256']==cfg['initializer_sha256']
    order=read(run/'inputs/training_order.json');declared=read(QUEUE/'training-order.json')
    assert order['ids']==declared['ids']
    steps=read_jsonl(run/'logs/train_steps.jsonl');assert [r['step'] for r in steps]==list(range(1,45))
    assert [i for r in steps for i in r['segment_ids']]==declared['ids']
    assert sum(r['chosen_tokens'] for r in steps)==7961 and sum(r['optimized_rejected_tokens'] for r in steps)==7788
    for r in steps:
        assert r['clip_calls']==1 and not r['clipping_before_accumulation'] and r['effective_batch_size']==2
        for k in ['loss','chosen_logp','rejected_logp','gradient_norm_before_clip']:assert math.isfinite(r[k])
    refs=read(run/'inputs/reference-logps.json');pairs=read(PACKAGE/'preference-pairs.json')
    verify([refs['parent'],refs['pairs']]);assert refs['parent']['sha256']==cfg['initializer_sha256']
    assert len(refs['rows'])==len(refs['new_cache_probes'])==61
    assert [r['segment_id'] for r in refs['rows']]==[p['segment_id'] for p in pairs]
    assert 'all61 fresh Seed44' in refs['reference_forward'] and refs['formal_updates']==0
    single=read(run/'outputs/all-objective-probes.json');accum=read(run/'outputs/all-accumulation-probes.json')
    assert single['status']==accum['status']=='PASS' and len(single['files'])==4 and len(accum['files'])==3
    for f in single['files']+accum['files']:
        verify([f]);r=read(f['path']);assert r['status']=='PASS'
        if 'gradient_identity_max_difference' in r:assert r['gradient_identity_max_difference']<=1e-5 and abs(r['DPO_at_parent']-math.log(2))<=1e-5
        else:assert r['gradient_max_absolute_difference']<=1e-5 and r['gradient_relative_L2']<=1e-5
    replay=read(run/'outputs/technical-probe-audit.json');assert replay['status']=='PASS' and replay['all_adapter_and_Adam_tensors_equal'] and replay['initializer_reset']
    assert read(run/'outputs/reload-check.json')['full200_validation_loss_difference']==0
    for cp in result['checkpoints']:verify(cp['files'])
    assert [cp['step'] for cp in result['checkpoints']]==[22,44]
    save(QUEUE/'training-audit.json',{'status':'PASS','utc':utc(),'updates':44,'exposures':88,'chosen_tokens':7961,'rejected_tokens':7788,
        'new_Seed44_reference_rows':61,'single_gradient_probes':4,'accumulation_probes':3,
        'formal_first_update_exact_replay':True,'full200_reload_difference':0,
        'result':item(run/'outputs/result.json'),'training_steps':item(run/'logs/train_steps.jsonl')},exclusive=True)
    print('TRAINING_READBACK_PASS',flush=True)


def tokens(split):
    check_frozen();cfg=read(PROTOCOL)
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    path=generation_path('dpo',44,split);complete=read(path.with_suffix('.complete.json'));verify(complete['files'])
    rr=read_jsonl(path);pp=read(ROOT/cfg['generation_run']/'inputs'/f'{split}.prompts.json')
    source=read(ROOT/'reports/deployment-round2-v2-20261008'/f'{split}.comparison.json')
    assert len(rr)==len(pp)==len(source)==(200 if split=='dev200' else 300)
    for r,p,s in zip(rr,pp,source):
        assert r['segment_id']==p['segment_id']==s['segment_id'] and r['group_id']==p['group_id']==s['group_id']
        assert tok.decode(r['generated_token_ids'],skip_special_tokens=False)==r['raw_text']
        assert len(r['generated_token_ids'])==r['output_tokens']<=512 and r['failure_traceback'] is None
        assert r['stop_reason'] in ('eos','max_tokens')
        if r['stop_reason']=='eos':assert r['stop_token_id'] in (248044,248046)
    save(QUEUE/f'{split}.token-audit.json',{'status':'PASS','utc':utc(),'rows':len(rr),'all_raw_tokens_exact':True,
        'all_source_ID_group_links':True,'caps':sum(r['stop_reason']!='eos' for r in rr),'file':item(path)},exclusive=True)
    print('TOKEN_READBACK_PASS',split,len(rr),flush=True)


def metrics():
    import statistics
    import sacrebleu
    check_frozen();cfg=read(PROTOCOL);key=cfg['result_key'];checked=0
    for split in ['dev200','regression300']:
        assert read(QUEUE/f'{split}.token-audit.json')['status']=='PASS'
        rows=read(REPORT/f'{split}.comparison.json');summary=read(REPORT/f'{split}.summary.json')
        scores=read(REPORT/f'{split}.new-scores.json');raw=read_jsonl(generation_path('dpo',44,split))
        assert len(rows)==len(scores)==len(raw)==(200 if split=='dev200' else 300)
        for r,s,o in zip(rows,scores,raw):
            assert r['segment_id']==s['segment_id']==o['segment_id']
            assert r['translations'][key]==o['raw_text'].strip() and r['COMET'][key]==s['COMET']
        for system in rows[0]['translations']:
            hyp=[r['translations'][system] for r in rows];ref=[r['reference'] for r in rows]
            calc={'BLEU':sacrebleu.corpus_bleu(hyp,[ref],tokenize='zh',smooth_method='exp',use_effective_order=False).score,
                  'chrF':sacrebleu.corpus_chrf(hyp,[ref],char_order=6,word_order=0,beta=2).score}
            cc=[r['COMET'][system] for r in rows]
            calc['COMET']=statistics.mean(cc) if all(x is not None for x in cc) else None
            for m,v in calc.items():
                expected=summary['metrics'][m][system]
                assert (v is None and expected is None) or (v is not None and expected is not None and abs(v-expected)<1e-10)
                checked+=1
        for m,cmp in summary['contrasts'].items():
            mm=summary['metrics'][m]
            for system in ['Seed44_parent','deployment61_dpo','SFT_S','G_parent']:
                delta=mm[key]-mm[system] if mm[key] is not None and mm[system] is not None else None
                assert delta==cmp[system]['delta']
    save(QUEUE/'full500-independent-audit.json',{'status':'PASS','utc':utc(),'new_full_outputs':500,'new_full_COMET_scores':500,
        'aggregate_values_recomputed':checked,'all_raw_tokens_audited':True,'all_score_links':True,'training_audit':item(QUEUE/'training-audit.json'),
        'no_challenge_evaluation':True,'new_API_calls':0,'human_semantic_review':'PENDING',
        'files':[item(REPORT/f'{s}.{suffix}.json') for s in ['dev200','regression300'] for suffix in ['summary','comparison','new-scores']]},exclusive=True)
    print('FULL500_METRIC_READBACK_PASS',checked,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('op',choices=['training','tokens','metrics']);p.add_argument('--split',choices=['dev200','regression300']);a=p.parse_args()
    if a.op=='tokens':assert a.split;tokens(a.split)
    else:{'training':training,'metrics':metrics}[a.op]()
