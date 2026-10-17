"""Training-only literal coverage and frozen GRPO reward diagnostic."""
import json
from collections import Counter
from pathlib import Path
from critical_spans_20260928 import spans, matched_target_spans, review_flags
from sft_support import read_jsonl, sha, utc

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'reports/critical-span-diagnosis-20260928'


def main():
    OUT.mkdir(exist_ok=False)
    paths = {'SFT6928':'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/train_sft.jsonl',
             **{a:f'data/prepared/ek2-replay-paired-v1-20260927/{a}/canonical/train_sft.jsonl' for a in ['random_matched','targeted']}}
    profiles, samples, evidence, source_files = {}, [], [], []
    for name, rel in paths.items():
        path=ROOT/rel; source_files.append(path); rows=read_jsonl(path); counts=Counter()
        for row in rows:
            assert row['synthetic'] is False
            ss=spans(row['source']);ms=matched_target_spans(row['source'],row['target'])
            counts['rows']+=1; counts['rows_with_matched_literals']+=bool(ms)
            for kind in ['bracket','reference','icon','number']:
                counts[kind+'_rows']+=any(x['kind']==kind for x in ss)
                counts[kind+'_matched_spans']+=sum(x['kind']==kind for x in ms)
            if name=='targeted':
                samples.append({'segment_id':row['segment_id'],'source':row['source'],'reference':row['target'],'matched_spans':ms,'module':row['module']})
        profiles[name]=dict(counts)
    gp=ROOT/'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl';source_files.append(gp)
    original={r['segment_id']:r for r in read_jsonl(gp)}
    reward_counts={}
    for seed,name in [(42,'2026-09-24_metricx_strong_sft_low_lr_01'),(43,'2026-09-27_metricx_half_lr_seed43_train_01'),(44,'2026-09-27_metricx_half_lr_seed44_train_01')]:
        path=ROOT/'runs'/name/'outputs/rollouts.local.jsonl';source_files.append(path);counts=Counter()
        for group in read_jsonl(path):
            assert group['source']==original[group['segment_id']]['source'] and group['reference']==original[group['segment_id']]['target']
            for i,c in enumerate(group['candidates']):
                counts['candidates']+=1;f=review_flags(group['source'],c['raw_text'])
                kinds={x['kind'] for k in ['missing_literals','added_literals'] for x in f[k]}
                counts['literal_review_candidates']+=bool(kinds)
                counts['literal_review_and_positive_advantage']+=bool(kinds) and c['advantage']>0
                for k in kinds:counts[k+'_review_and_positive_advantage']+=c['advantage']>0
                if kinds and c['advantage']>0:
                    evidence.append({'seed':seed,'step':group['step'],'candidate_index':i,'segment_id':group['segment_id'],
                      'source':group['source'],'reference':group['reference'],'translation':c['raw_text'],
                      'reward':c['reward'],'advantage':c['advantage'],**f})
        assert counts['candidates']==4012
        reward_counts[str(seed)]=dict(counts)
    for name,obj in [('summary.json',{'utc':utc(),'profiles':profiles,'GRPO_candidate_audit':reward_counts,'sources':[{'path':str(p),'sha256':sha(p)} for p in source_files],
             'limits':['No semantic role classifier; original references are not independently certified.',
                       'Flags are review candidates; Chinese number words and grammar can justify differences.',
                       'No dev, regression or challenge text read by this diagnostic.'],
             'reference_rewrites':0,'new_model_scoring':0,'new_API_calls':0}),('targeted-training-literals.json',samples),('positive-advantage-review.json',evidence)]:
        (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'profiles':profiles,'GRPO_candidate_audit':reward_counts},ensure_ascii=False))


if __name__=='__main__':main()
