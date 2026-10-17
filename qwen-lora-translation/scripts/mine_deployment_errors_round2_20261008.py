"""A preregistered training-only batch for deployment-greedy error mining."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from error_coverage_low_lr_support_20261006 import ROOT, check_frozen, item, read, read_jsonl, save, utc, verify
from mine_training_errors_20261004 import ORIGINAL, POOL, BASE, features, norm

OUT=ROOT/'reports/deployment-error-mining-round2-20261008'
ADAPTERS={
    'G_parent':ROOT/'adapters/2026-09-24_metricx_strong_sft_low_lr_01/step-0750',
    'batch2_dpo':ROOT/'adapters/2026-10-03_coverage_accum_dpo_01/step-0044',
}


def main():
    check_frozen();assert not OUT.exists(),'Preserve all previous mining attempts'
    preference=ROOT/'data/prepared/ek2-deployment-errors-v1-20261008/preference-pairs.json'
    replay=ROOT/'data/prepared/ek2-independent-replay-20261004/canonical/train_sft.jsonl'
    known=ROOT/'reports/independent-replay-queue-20261004/selection-candidates.json'
    holdpaths=[ORIGINAL/'ids'/f'{s}.jsonl' for s in ['valid','test','challenge']]
    evaluation=[POOL/'canonical/valid.jsonl',ROOT/'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl']
    previous_paths=[ROOT/'reports'/d/'source-candidates.json' for d in ['training-error-mining-20261004','training-error-mining-round2-20261004','deployment-error-mining-20261008']]
    blocks=read(preference)+read_jsonl(replay)+[x['row'] for p in previous_paths for x in read(p)]
    hold=[r for p in holdpaths for r in read_jsonl(p)]
    assert all(set(r)=={'segment_id','leakage_group_id'} for r in hold)
    forbidden_ids={r['segment_id'] for r in blocks+hold}
    forbidden_ids.update(r['segment_id'] for r in read(known)['exclusions'])
    forbidden_groups={r.get('leakage_group_id',r.get('group_id')) for r in blocks+hold}
    forbidden_sources={norm(r['source']) for r in blocks}
    forbidden_sources.update(norm(r['source']) for p in evaluation for r in read_jsonl(p))
    prior_reviews=[]
    for d in ['semantic-preference-mining-20260928','coverage-preference-mining-20261003']:
        for p in sorted((ROOT/'reports'/d).glob('review-round*.json')):
            data=read(p)
            if isinstance(data,list):
                forbidden_ids.update(r['segment_id'] for r in data);prior_reviews.append(p)
    assert None not in forbidden_groups
    annotations=ORIGINAL/'annotations.jsonl';pool_ids={r['segment_id'] for r in read_jsonl(POOL/'canonical/train_sft.jsonl')}
    inputs=[item(ROOT/'reports/negative-refresh-v2-20261008/summary.json'),item(ROOT/'reports/negative-refresh-greedy-diagnostic-20261008/semantic-review.json')]+[item(p) for p in [annotations,preference,replay,known,*holdpaths,*evaluation,*previous_paths,*prior_reviews,POOL/'prompt.json',BASE/'model.safetensors',Path(__file__)]]
    for a in ADAPTERS.values():inputs.extend(item(a/n) for n in ['adapters.safetensors','adapter_config.json'])
    eligible=[];seen=set();profile=Counter()
    for line in annotations.open():
        # Do not parse or classify held-out body text, including challenge.
        split=re.search(r'"split"\s*:\s*"([^"\\]+)"',line)
        if not split or split[1] not in ['train','reserve']:continue
        sid=re.search(r'"segment_id"\s*:\s*"([^"\\]+)"',line);assert sid
        if sid[1] in forbidden_ids:continue
        row=json.loads(line);normalized=norm(row['source'])
        if row['leakage_group_id'] in forbidden_groups or normalized in forbidden_sources or normalized in seen:continue
        if row['selection_status']!='eligible_auto_screened' or row['synthetic'] or row['tokens']['complete']>800 or not 20<=row['source_visible_word_count']<=160:continue
        f=features(row);f['bracket_calls']=len(re.findall(r'\[[^\]\n]+\]',row['source']))
        seen.add(normalized);eligible.append((row,f))
        profile['eligible']+=1;profile['long80']+=f['words']>=80
        profile['long_dynamic']+=f['words']>=70 and f['bracket_calls']>=3
        profile['role_or_condition']+=f['role_lexical_cue'] or f['condition_negation_cue']
    priority=lambda pair:hashlib.sha256(('deployment-errors64-round2-20261008:'+pair[0]['segment_id']).encode()).hexdigest()
    picked=[];ids=set();groups=set()
    def take(predicate,n,category):
        count=0
        for row,f in sorted(eligible,key=priority):
            if count==n:break
            if row['segment_id'] in ids or row['leakage_group_id'] in groups or not predicate(f):continue
            picked.append({'review_index':len(picked)+1,'retrieval_category':category,'cues':f,'already_in_6928_SFT':row['segment_id'] in pool_ids,'row':row,'human_gold':False})
            ids.add(row['segment_id']);groups.add(row['leakage_group_id']);count+=1
        assert count==n,(category,count,n,dict(profile))
    take(lambda f:f['words']>=70 and f['bracket_calls']>=3,24,'long_dynamic_calls')
    take(lambda f:(f['role_lexical_cue'] or f['condition_negation_cue']) and len(f['dynamic_roots'])>=2,16,'multiple_entities_role_condition')
    take(lambda f:f['words']>=80,16,'other_long80')
    take(lambda f:f['words']<80 and f['role_lexical_cue'],8,'shorter_role_cue')
    assert len(picked)==len(ids)==len(groups)==64
    verify(inputs);OUT.mkdir()
    plan={'utc':utc(),'status':'REGISTERED_BEFORE_SOURCE_REVIEW_AND_GENERATION','hypothesis':'Two-negative refresh fixed one seen scope error but did not pass the development gate; long-role and structural errors remain. Test whether covering new training-only leakage groups with actual greedy errors helps more than refreshing the same two strings or repeating epochs.',
          'rows':64,'quotas':dict(Counter(p['retrieval_category'] for p in picked)),'selection':'SHA deployment-errors64-round2-20261008, one source per leakage group, source cues only. Exclude previous reviewed/quarantined IDs, old58 preference/replay sources, evaluated IDs/groups/NFKC sources. Challenge identity metadata only; its body remains sealed.',
          'inputs':inputs,'generators':{k:str(v.relative_to(ROOT)) for k,v in ADAPTERS.items()},'generator_selection':'Original G750 first, frozen pure44 batch2 DPO second. Both are diagnostic generators, neither chosen by current regression score.',
          'source_review':'Read every full source and unchanged project translation. Quarantine material omissions/relations/meaning errors and functional/context/revision uncertainty. No fabricated or rewritten targets.',
          'generation':'Retained originals only, both existing adapters, unchanged prompt/native precision/greedy/max512. Retain full raw outputs/token IDs, caps and empty failures. No API, COMET or weight updates while mining.',
          'negative_review':'Read every complete result, not only flagged outputs. Select first concrete source-supported material error in G_parent then batch2_dpo order; style/terminology similarity alone is insufficient. Incomplete/capped outputs retained as failures, not truncated into preference examples.',
          'minimum_for_new_data':{'new_source_supported_unique_pairs':8,'actual_role_or_condition_error_pairs':3,'long80_error_pairs':3},
          'maximum_new_pairs':14,'pair_selection':'If more than14 acceptable, deterministic SHA order with at least3 long80 and3 confirmed role/condition errors, then fill to14. Preserve all decisions and rejected candidates. If8–13 acceptable and minimum met, retain all and explicitly report changed unique-data count/token budget.',
          'followup':'Only after the fixed data gate: register a coverage extension from original G750, retain all original53 preference pairs exactly (no two-negative refresh), add8–14 verified new pairs for61–67 total. Same LR1e-6/beta0.1/rank16/32layers/scale20/freshAdam/batch2/raw-gradient-mean-then-clip1/44 updates88 exposures, fixed44 endpoint,22 diagnostic. Canonical semantic42 ordering; all unique pairs once then first remaining pairs again. Exact supervised tokens and per-origin repetitions must be audited before train; diversity and per-item exposures change, not an equal-token or purely isolated error-type causal claim. Compare against original53, refined53, same53SFT,44,58,G750 and frozenDeepSeek10; no API rerun. Complete200 then freeze decision then exposed300, allfulltext reviews/plots/Excel; challenge sealed.',
          'new_training_status':'NOT_REGISTERED_OR_RUN','human_gold':False,'challenge_body_read':False,'automatic_monitoring':False,'new_API_calls':0,'target_rewrites':0}
    save(OUT/'plan.json',plan,exclusive=True);save(OUT/'source-candidates.json',picked,exclusive=True)
    save(OUT/'profile.json',{'utc':utc(),'status':'SOURCE_REVIEW_PENDING_NOT_TRAINING_DATA','cues':dict(profile),'rows':64,'groups':64,'already_in_6928_SFT':sum(p['already_in_6928_SFT'] for p in picked),'quotas':plan['quotas'],'challenge_body_read':False},exclusive=True)
    (OUT/'source-review-chunks').mkdir()
    for start in range(0,64,8):
        chunk=[{'index':p['review_index'],'segment_id':p['row']['segment_id'],'category':p['retrieval_category'],'module':p['row']['module'],'context':p['row']['context'],'words':p['cues']['words'],'source':p['row']['source'],'project_target':p['row']['target']} for p in picked[start:start+8]]
        save(OUT/'source-review-chunks'/f'{start//8+1:02}.json',chunk,exclusive=True)
    print(read(OUT/'profile.json'))


if __name__=='__main__':main()
