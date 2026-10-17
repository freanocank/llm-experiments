"""Independent CPU readback of raw generation and input isolation; no scores."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
from collections import Counter
from pathlib import Path
from negative_refresh_support_v2_20261008 import ROOT, check_frozen, item, read, read_jsonl, save, sha, utc, verify
from mine_training_errors_20261004 import norm

OUT = ROOT/'reports/deployment-error-mining-round2-20261008'

def main():
    check_frozen()
    plan=read(OUT/'plan.json');verify(plan['inputs'])
    freeze=read(OUT/'generation-freeze.json');verify(freeze['files'])
    done=read(OUT/'generation-complete.json');verify(done['files'])
    assert read(OUT/'generation-manifest.json')['status']=='complete'
    assert done['optimizer_updates']==done['COMET_calls']==done['API_calls']==0
    candidates=read(OUT/'source-candidates.json');by_id={p['row']['segment_id']:p for p in candidates}
    ids=set(by_id);groups={p['row']['leakage_group_id'] for p in candidates}
    sources={norm(p['row']['source']) for p in candidates}
    assert len(ids)==len(groups)==len(sources)==64
    assert all(p['row']['split'] in ('train','reserve') and not p['row']['synthetic'] for p in candidates)
    isolation={}
    for name,path in [('dev200',ROOT/'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/valid.jsonl'),
                      ('exposed_regression300',ROOT/'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl')]:
        pop=read_jsonl(path)
        overlap={'ids':sorted(ids&{r['segment_id'] for r in pop}),
                 'groups':sorted(groups&{r.get('leakage_group_id',r.get('group_id')) for r in pop}),
                 'normalized_sources':sorted(sources&{norm(r['source']) for r in pop})}
        assert not any(overlap.values());isolation[name]={'checks':overlap,'rows':len(pop),'input':item(path)}
    old64=read(ROOT/'reports/deployment-error-mining-20261008/source-candidates.json')
    # Resolve the historical package through its frozen protocol, never a guessed fallback.
    old58cfg=read(ROOT/'configs/error_coverage_20261004.json')
    old58=read_jsonl(ROOT/old58cfg['arms']['dpo']['package']/'canonical/train_sft.jsonl')
    for name,pop in [('previous64',[p['row'] for p in old64]),('old58',old58)]:
        assert not ids&{r['segment_id'] for r in pop}
        assert not groups&{r['leakage_group_id'] for r in pop}
        assert not sources&{norm(r['source']) for r in pop}
        isolation[name]={'id_group_normalized_source_overlap':0}
    challenge=ROOT/'data/prepared/ek2-real-v0.1/ids/challenge.jsonl';meta=read_jsonl(challenge)
    assert all(set(r)=={'segment_id','leakage_group_id'} for r in meta)
    assert not ids&{r['segment_id'] for r in meta};assert not groups&{r['leakage_group_id'] for r in meta}
    isolation['challenge_identity_only']={'id_overlap':0,'group_overlap':0,'body_read':False,'normalized_body_checked':False,'input':item(challenge)}
    review=read(OUT/'source-review.json');assert review['candidate_file_sha256']==sha(OUT/'source-candidates.json')
    assert len(review['rows'])==64 and all(r['full_source_and_project_target_actually_read'] and not r['human_gold'] and not r['target_rewritten'] for r in review['rows'])
    kept=[r['segment_id'] for r in review['rows'] if r['decision']=='KEEP_FOR_GENERATION']
    prompts=read_jsonl(OUT/'generation-prompts.jsonl');raw=read_jsonl(OUT/'generated-candidates.jsonl')
    assert [p['segment_id'] for p in prompts]==kept and len(prompts)==27 and len(raw)==54
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit',local_files_only=True,trust_remote_code=False)
    policy=read(ROOT/'data/prepared/ek2-expanded-sft-v2-lore-ui/prompt.json')
    for p in prompts:
        r=by_id[p['segment_id']]['row']
        assert (p['source'],p['project_target'],p['group_id'])==(r['source'],r['target'],r['leakage_group_id'])
        assert tok.apply_chat_template(p['messages'],tokenize=True,return_dict=False,add_generation_prompt=True,**policy['chat_template_kwargs'])==p['tokens']
    counts={}
    for arm in ['G_parent','batch2_dpo']:
        rows=[x for x in raw if x['arm']==arm]
        assert [x['segment_id'] for x in rows]==kept
        assert [x['arm_index'] for x in rows]==list(range(1,28))
        c={'rows':27,'eos':0,'caps':0,'empty':0,'exceptions':0}
        for x in rows:
            assert x['generator']==plan['generators'][arm]
            assert x['output_tokens']==len(x['generated_token_ids'])<=512
            assert tok.decode(x['generated_token_ids'],skip_special_tokens=False)==x['raw_text']
            assert x['stop_reason'] in ('eos','max_tokens','exception')
            if x['stop_reason']=='eos': assert x['stop_token_id'] in (248044,248046)
            c['eos']+=x['stop_reason']=='eos';c['caps']+=x['stop_reason']=='max_tokens'
            c['empty']+=not x['raw_text'].strip();c['exceptions']+=x['stop_reason']=='exception'
            assert (x['failure_traceback'] is not None)==(x['stop_reason']=='exception')
        assert c==done['counts'][arm];counts[arm]=c
    paths=[OUT/p for p in ['plan.json','source-candidates.json','source-review.json','generation-freeze.json','generation-prompts.jsonl','generated-candidates.jsonl','generation-complete.json','generation-manifest.json']]
    save(OUT/'generation-independent-audit.json',dict(utc=utc(),status='PASS_FULL54_RAW_TOKEN_AND_IDENTITY_READBACK_SEMANTIC_REVIEW_PENDING',
        counts=counts,isolation=isolation,source_and_reference_strings_unchanged=True,all_raw_token_decodes_exact=True,
        files=[item(p) for p in paths],auditor=item(Path(__file__)),human_gold=False,challenge_body_read=False,training_updates=0,API_calls=0),exclusive=True)
    batches=OUT/'output-review-chunks';batches.mkdir()
    for start in range(0,len(prompts),3):
        block=[]
        for p in prompts[start:start+3]:
            pair=[dict(output_index=i+1,arm=x['arm'],output=x['raw_text'],stop=x['stop_reason']) for i,x in enumerate(raw) if x['segment_id']==p['segment_id']]
            block.append(dict(source_review_index=p['review_index'],segment_id=p['segment_id'],source=p['source'],project_target=p['project_target'],outputs=pair))
        save(batches/f'{start//3+1:02}.json',block,exclusive=True)
    print({'status':'PASS_FULL54_RAW_READBACK_NOT_YET_SEMANTIC_REVIEW','counts':counts})

if __name__=='__main__':main()
