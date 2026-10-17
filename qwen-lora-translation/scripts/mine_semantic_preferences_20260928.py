"""Mine inspectable training-only preference candidates, without editing translations."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from replay_pilot_support_20260927 import ROOT, read_jsonl, save, item, utc

OUT = ROOT/'reports/semantic-preference-mining-20260928'
PATTERNS = {
    'negation_condition': r"\b(not|never|without|unless|neither|no longer|cannot|can't|don't|doesn't|won't|only if|instead)\b",
    'roles_causality': r'\b(by|allow|force|spare|prevent|grant|ask|promise|convince|persuade|offer|help|surrender|because|therefore)\b',
    'figurative_context': r'\b(hand|heart|mind|eyes|fire|blood|dream|soul|fate|head|back)\b',
}


def main():
    OUT.mkdir(exist_ok=False)
    plan = {'utc':utc(),'stage':'REGISTERED_BEFORE_CANDIDATE_REVIEW','source_scope':'original training-only GRPO1003 and seed42 historical rollouts',
        'selection':'Each source at most one candidate: highest cached MetricX raw value among full EOS nonempty outputs, not a truth label. Source length6-90 visible words. First32 per ordered cue stratum, descending cached MetricX raw then ID; deduplicate IDs. Fill remaining slots from next qualified candidates to96.',
        'review':'Accept only when original project translation is supported by source and historical candidate has a specific substantial semantic/terminology/structural defect. Reject stylistic-only preference, uncertain game context, faulty reference, incomplete output. Keep all original texts and reasons. Assistant labels are not human gold.',
        'sample_rule':'Use all accepted pairs up to64 in fixed hash order; require at least24 pairs or stop preference training to improve evidence. One pair per source; no target rewrite.',
        'possible_trial':'Same accepted project targets, initializer and training order: positive-only SFT versus standard DPO(beta0.1), fresh Adam LR1e-6, two passes. Only objective differs; DPO necessarily sees rejected completions and extra tokens. Freeze training protocol after review before updates.',
        'heldout':'No dev/regression/challenge answers used in mining; selected IDs/groups/source fingerprints must be checked after selection. Challenge contents stay sealed.',
        'new_API_calls':0,'new_model_generation':0,'new_model_downloads':0,'automatic_monitoring':False,
        'research':[{'url':'https://arxiv.org/abs/2305.18290','use':'standard binary DPO loss; not full paper replication'},
                    {'url':'https://aclanthology.org/2024.naacl-long.186/','use':'motivation for translation preference learning and accurate preference labels, not its Plackett-Luce implementation'},
                    {'url':'https://aclanthology.org/2021.tacl-1.45/','use':'negation cue is candidate retrieval, never a literal marker correctness rule'}]}
    save(OUT/'plan.json',plan,exclusive=True)
    original_path=ROOT/'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl'
    rollout_path=ROOT/'runs/2026-09-24_metricx_strong_sft_low_lr_01/outputs/rollouts.local.jsonl'
    original={r['segment_id']:r for r in read_jsonl(original_path)}
    pool=[];counts=Counter()
    for group in read_jsonl(rollout_path):
        r=original[group['segment_id']]
        assert r['source']==group['source'] and r['target']==group['reference'] and not r['synthetic']
        assert r['group_partition']=='train_grpo'
        counts['groups']+=1
        cues=[k for k,p in PATTERNS.items() if re.search(p,r['source'],re.I)]
        for k in cues:counts[k]+=1
        if not cues or not 6<=r['source_visible_word_count']<=90:continue
        candidates=[(i,c) for i,c in enumerate(group['candidates']) if c['stop_reason']=='eos' and c['raw_text'].strip() and c['raw_text'].strip()!=r['target'].strip() and c['completion_tokens_including_eos']<=180]
        if not candidates:continue
        i,c=max(candidates,key=lambda x:(x[1]['metricx_raw'],-x[0]))
        pool.append({'segment_id':r['segment_id'],'key':r['key'],'group_id':r['leakage_group_id'],'module':r['module'],
                     'source':r['source'],'project_target':r['target'],'rejected_candidate':c['raw_text'],'source_cues':cues,
                     'cached_metricx_raw':c['metricx_raw'],'cached_reward':c['reward'],'cached_advantage':c['advantage'],
                     'rollout_step':group['step'],'candidate_index':i,'chosen_provenance':'unaltered project translation','rejected_provenance':'unaltered historical model output',
                     'candidate_stop':c['stop_reason'],'decision':'NOT_REVIEWED'})
    pool.sort(key=lambda r:(-r['cached_metricx_raw'],r['segment_id']))
    chosen=[];ids=set()
    for cue in PATTERNS:
        selected=[r for r in pool if cue in r['source_cues'] and r['segment_id'] not in ids][:32]
        chosen.extend(selected);ids.update(r['segment_id'] for r in selected)
    for r in pool:
        if len(chosen)==96:break
        if r['segment_id'] not in ids:chosen.append(r);ids.add(r['segment_id'])
    for i,r in enumerate(chosen,1):r['review_index']=i
    save(OUT/'candidates.json',chosen,exclusive=True)
    save(OUT/'profile.json',{'utc':utc(),'original_rows':len(original),'counters':dict(counts),'eligible_sources':len(pool),'review_candidates':len(chosen),
         'sources':[item(original_path),item(rollout_path)],'synthetic_preferred_targets':0,'heldout_read_for_mining':False},exclusive=True)
    print(json.dumps({'profile':dict(counts),'eligible_sources':len(pool),'review_candidates':len(chosen)}))


if __name__=='__main__':main()
