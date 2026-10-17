import argparse
import statistics
from seed44_half_mix_20261014 import *


def tokens(split):
    from transformers import AutoTokenizer
    cfg=read(PROTOCOL);check_frozen()
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    path=generation_path('dpo',0,split);verify(read(path.with_suffix('.complete.json'))['files'])
    rr=read_jsonl(path);source=read(ROOT/'reports/seed44-semantic-20261014'/f'{split}.comparison.json')
    assert len(rr)==len(source)==(200 if split=='dev200' else 300)
    for r,s in zip(rr,source):
        assert (r['segment_id'],r['group_id'])==(s['segment_id'],s['group_id'])
        assert tok.decode(r['generated_token_ids'],skip_special_tokens=False)==r['raw_text']
        assert len(r['generated_token_ids'])==r['output_tokens']<=512 and r['failure_traceback'] is None
        assert r['stop_reason'] in ['eos','max_tokens']
    save(QUEUE/f'{split}.token-audit.json',{'status':'PASS','rows':len(rr),'all_full_token_decodes_exact':True,'file':item(path)},exclusive=True)


def metrics():
    import sacrebleu
    cfg=read(PROTOCOL);check_frozen();key=cfg['result_key'];count=0
    for split in ['dev200','regression300']:
        assert read(QUEUE/f'{split}.token-audit.json')['status']=='PASS'
        rr=read(REPORT/f'{split}.comparison.json');ss=read(REPORT/f'{split}.summary.json');raw=read_jsonl(generation_path('dpo',0,split));sc=read(REPORT/f'{split}.new-scores.json')
        assert len(rr)==len(raw)==len(sc)==(200 if split=='dev200' else 300)
        for a,b,c in zip(rr,raw,sc):assert a['segment_id']==b['segment_id']==c['segment_id'] and a['translations'][key]==b['raw_text'].strip() and a['COMET'][key]==c['COMET']
        for system in rr[0]['translations']:
            hyp=[r['translations'][system] for r in rr];refs=[r['reference'] for r in rr];cs=[r['COMET'][system] for r in rr]
            values={'COMET':statistics.mean(cs) if all(c is not None for c in cs) else None,
                    'BLEU':sacrebleu.corpus_bleu(hyp,[refs],tokenize='zh',smooth_method='exp',use_effective_order=False).score,
                    'chrF':sacrebleu.corpus_chrf(hyp,[refs],char_order=6,word_order=0,beta=2).score}
            for m,value in values.items():
                v=ss['metrics'][m][system];assert (v is None and value is None) or (v is not None and value is not None and abs(v-value)<1e-10)
                count+=1
    save(QUEUE/'full500-independent-audit.json',{'status':'PASS','utc':utc(),'full_outputs':500,'full_COMET_scores':500,
        'aggregate_values_recomputed':count,'all_raw_tokens_and_score_links_verified':True,'new_optimizer_updates':0,'new_API_calls':0,
        'semantic_review':'PENDING','files':[item(REPORT/f'{s}.summary.json') for s in ['dev200','regression300']]},exclusive=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('op',choices=['tokens','metrics']);p.add_argument('--split',choices=['dev200','regression300']);a=p.parse_args()
    if a.op=='tokens':tokens(a.split)
    else:metrics()
