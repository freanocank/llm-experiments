"""Bounded extra review after the first96 yielded fewer than the predeclared24 pairs."""
import re
from mine_semantic_preferences_20260928 import OUT, PATTERNS
from replay_pilot_support_20260927 import ROOT, read, read_jsonl, save, utc


def main():
    old=read(OUT/'candidates.json');seen={r['segment_id'] for r in old}
    assert read(OUT/'review-round1-summary.json')['accepted']<24
    save(OUT/'round2-plan.json',{'utc':utc(),'additional_review_rows':32,'ranking':'same eligible candidate per source; descending cached MetricX raw then ID, excluding first96',
         'reason':'Insufficient reliable pairs at fixed initial criterion; expand evidence, not lower the bar.',
         'no_new_scores_or_heldout_selection':True,'minimum_pairs_unchanged':24},exclusive=True)
    original={r['segment_id']:r for r in read_jsonl(ROOT/'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl')}
    pool=[]
    for g in read_jsonl(ROOT/'runs/2026-09-24_metricx_strong_sft_low_lr_01/outputs/rollouts.local.jsonl'):
        r=original[g['segment_id']]
        if r['segment_id'] in seen:continue
        cues=[k for k,p in PATTERNS.items() if re.search(p,r['source'],re.I)]
        if not cues or not 6<=r['source_visible_word_count']<=90:continue
        candidates=[(i,c) for i,c in enumerate(g['candidates']) if c['stop_reason']=='eos' and c['raw_text'].strip() and c['raw_text'].strip()!=r['target'].strip() and c['completion_tokens_including_eos']<=180]
        if not candidates:continue
        i,c=max(candidates,key=lambda x:(x[1]['metricx_raw'],-x[0]))
        pool.append({'segment_id':r['segment_id'],'key':r['key'],'group_id':r['leakage_group_id'],'module':r['module'],'source':r['source'],
                     'project_target':r['target'],'rejected_candidate':c['raw_text'],'source_cues':cues,'cached_metricx_raw':c['metricx_raw'],
                     'cached_reward':c['reward'],'cached_advantage':c['advantage'],'rollout_step':g['step'],'candidate_index':i,
                     'chosen_provenance':'unaltered project translation','rejected_provenance':'unaltered historical model output',
                     'candidate_stop':c['stop_reason'],'decision':'NOT_REVIEWED'})
    chosen=sorted(pool,key=lambda r:(-r['cached_metricx_raw'],r['segment_id']))[:32]
    for i,r in enumerate(chosen,97):r['review_index']=i
    save(OUT/'candidates-round2.json',chosen,exclusive=True)
    for r in chosen:print({k:r[k] for k in ['review_index','source','project_target','rejected_candidate']})

if __name__=='__main__':main()
