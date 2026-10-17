"""Independent literal data, optimizer accounting, output and metric reconciliation."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import argparse,json,math,unicodedata
from final_relation_support_20261009 import *
def prepare():
    c=read(PROTOCOL);verify(c['frozen_data'])
    rows=read_jsonl(PACKAGE/'canonical/train_sft.jsonl');messages=read_jsonl(PACKAGE/'training/sft/train.jsonl')
    candidates={r['segment_id']:r for r in read(ROOT/'reports/relation-family-coverage-20261009/source-candidates.json')['rows']}
    review=read(ROOT/'reports/relation-family-coverage-20261009/semantic-review.json')
    assert len(review['rows'])==31 and len({r['segment_id'] for r in review['rows']})==31
    assert {r['segment_id'] for r in rows}=={r['segment_id'] for r in review['rows'] if r['decision']=='keep'}
    protected=[]
    for name in ['valid','test','challenge']:protected+=read_jsonl(ROOT/f'data/prepared/ek2-real-v0.1/ids/{name}.jsonl')
    ids={r['segment_id'] for r in protected};groups={r.get('group_id',r.get('leakage_group_id')) for r in protected}
    exposed=read_jsonl(PACKAGE/'canonical/valid.jsonl')+read_jsonl(ROOT/c['regression_prompts'])
    norm=lambda s:' '.join(unicodedata.normalize('NFKC',s).split())
    sources={norm(r['source']) for r in exposed}
    from transformers import AutoTokenizer
    from string import Template
    tok=AutoTokenizer.from_pretrained(c['base_model'],local_files_only=True);p=read(PACKAGE/'prompt.json')
    serialized=[]
    for r,m in zip(rows,messages):
        assert r==candidates[r['segment_id']]['original_record'] and not r['synthetic']
        assert r['segment_id'] not in ids and r['leakage_group_id'] not in groups and norm(r['source']) not in sources
        expected=[dict(role='system',content=p['system']),dict(role='user',content=Template(p['user_template']).substitute(module=r['module'],context=r['context'],source=r['source'])),dict(role='assistant',content=r['target'])]
        assert m['messages']==expected
        a=tok.apply_chat_template(expected[:-1],tokenize=True,return_dict=False,add_generation_prompt=True,**p['chat_template_kwargs'])
        b=tok.apply_chat_template(expected,tokenize=True,return_dict=False,add_generation_prompt=False,**p['chat_template_kwargs'])
        assert b[:len(a)]==a and len(b)<=1024
        serialized.append(dict(segment_id=r['segment_id'],group_id=r['leakage_group_id'],tokens=b,prefix=len(a),target_tokens=len(b)-len(a)))
    assert serialized==read(PACKAGE/'tokens.json') and len(rows)==14
    order=read(PACKAGE/'training-order.json');assert order['ids']==[r['segment_id'] for r in rows] and len(order['groups'])==7
    assert sum(r['target_tokens'] for r in serialized)==484
    return dict(status='PASS',rows=14,unique_groups=14,all31_original_dicts_and_reviews_checked=True,all14_tokens_independently_rebuilt=True,chosen_tokens=484,updates=7,protected_IDs=len(ids),protected_groups=len(groups),challenge_body_read=False)
def train():
    check_frozen();c=read(PROTOCOL);run=ROOT/c['run'];m=read(run/'run-manifest.json');assert m['status']=='complete';verify(m['files'])
    logs=read_jsonl(run/'logs/train_steps.jsonl');order=read(PACKAGE/'training-order.json')
    assert len(logs)==7 and [r['step'] for r in logs]==list(range(1,8))
    assert [r['segment_ids'] for r in logs]==order['groups'] and sum(r['chosen_tokens'] for r in logs)==484
    assert all(r['clip_calls']==1 and r['examples_seen']==2*r['step'] and r['learning_rate']==1e-6 and math.isfinite(r['loss']) and math.isfinite(r['gradient_norm_before_clip']) for r in logs)
    for file in ['sft-short-probe.json','sft-long-probe.json','accumulation-first.json','accumulation-short-long.json','technical-probe-audit.json','reload-check.json']:
        assert read(run/'outputs'/file)['status']=='PASS'
    r=read(run/'outputs/result.json');assert r['steps']==7 and r['examples_seen']==14 and r['chosen_tokens']==484 and r['optimized_rejected_tokens']==0
    assert r['initial_valid_loss']==read(ROOT/c['initial_loss_reference'])['loss']
    assert read(run/'outputs/valid_step_0007.json')['rows']==read(run/'outputs/reload_valid_step_0007.json')['rows']
    for cp in r['checkpoints']:verify(cp['files'])
    return dict(status='PASS',steps=7,examples=14,supervised_tokens=484,technical_gates='ALL_PASS',initializer_full200_native_loss_exact=True,final_full200_reload_exact=True,run=item(run/'run-manifest.json'))
def full():
    t=train();c=read(PROTOCOL)
    from transformers import AutoTokenizer
    from sacrebleu.metrics import BLEU,CHRF
    tok=AutoTokenizer.from_pretrained(c['base_model'],local_files_only=True)
    audits=[];key=c['result_key']
    for split,n in [('dev200',200),('regression300',300)]:
        old=read(OLD_REPORT/f'{split}.comparison.json');rows=read(REPORT/f'{split}.comparison.json');raw=read_jsonl(generation_path('sft',7,split));score=read(REPORT/f'{split}__{key}.scores.json');s=read(REPORT/f'{split}.summary.json')
        assert len(old)==len(rows)==len(raw)==len(score)==n
        verify(read(generation_path('sft',7,split).with_suffix('.complete.json'))['files'])
        verify(read(REPORT/f'{split}.analysis-manifest.json')['files'])
        for a,b,g,v in zip(old,rows,raw,score):
            assert a['segment_id']==b['segment_id']==g['segment_id']==v['segment_id'] and a['group_id']==b['group_id']==g['group_id']
            assert a['source']==b['source'] and a['reference']==b['reference']
            assert tok.decode(g['generated_token_ids'])==g['raw_text']
            assert len(g['generated_token_ids'])==g['output_tokens'] and g['failure_traceback'] is None
            assert b['translations'][key]==g['raw_text'].strip() and b['COMET'][key]==v['COMET'] and math.isfinite(v['COMET'])
            for oldkey,text in a['translations'].items():assert b['translations'][{'sft':'batch2_sft','dpo':'batch2_dpo'}.get(oldkey,oldkey)]==text
            for oldkey,value in a['COMET'].items():assert b['COMET'][{'sft':'batch2_sft','dpo':'batch2_dpo'}.get(oldkey,oldkey)]==value
        texts=[r['translations'][key] for r in rows];refs=[r['reference'] for r in rows]
        metrics=dict(COMET=sum(r['COMET'][key] for r in rows)/n,BLEU=BLEU(tokenize='zh',smooth_method='exp',effective_order=False).corpus_score(texts,[refs]).score,chrF=CHRF(char_order=6,word_order=0,beta=2).corpus_score(texts,[refs]).score)
        assert all(abs(v-s['metrics'][k][key])<1e-10 for k,v in metrics.items())
        audits.append(dict(split=split,rows=n,metrics=metrics,all_original_tokens_and_score_links=True,all_historical_texts_scores_and_nulls_unchanged=True,caps=sum(r['stop_reason']!='eos' for r in raw),empty=sum(not t for t in texts)))
    decision=read(REPORT/'dev-selection.json');gen=ROOT/c['generation_run']/'inputs/regression300__sft_007.json'
    assert (REPORT/'dev-selection.json').stat().st_mtime_ns < gen.stat().st_mtime_ns and decision['status']=='FROZEN_BEFORE_NEW_REGRESSION_OUTPUTS'
    return dict(status='PASS',utc=utc(),training=t,splits=audits,total=500,challenge_body_opened=False,new_API_calls=0,independent_confirmation=False,final_round=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');p.add_argument('--training-only',action='store_true');a=p.parse_args()
    result=prepare() if a.prepare else train() if a.training_only else full()
    path=QUEUE/('independent-cpu-preparation.json' if a.prepare else 'training-independent-audit.json' if a.training_only else 'full500-independent-audit.json')
    save(path,result,exclusive=True);print(__import__('json').dumps(result,ensure_ascii=False))
