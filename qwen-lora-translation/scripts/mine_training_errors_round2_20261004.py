"""Second bounded source batch, registered after sparse actual first-round errors."""
import hashlib
import json
import re
from collections import Counter
from independent_replay_support_20261004 import ROOT, check_frozen, read, read_jsonl, item, save, utc, verify
from mine_training_errors_20261004 import ORIGINAL, POOL, BASE, ADAPTER, features, norm, OUT as FIRST

OUT=ROOT/'reports/training-error-mining-round2-20261004'


def main():
    check_frozen();verify(read(FIRST/'generation-freeze.json')['files'])
    assert read(FIRST/'preference-review.json')['accepted']==3 and not OUT.exists()
    preference=ROOT/'data/prepared/ek2-coverage-preference-v2-20261003/preference-pairs.json'
    replay=ROOT/'data/prepared/ek2-independent-replay-20261004/canonical/train_sft.jsonl'
    known=ROOT/'reports/independent-replay-queue-20261004/selection-candidates.json'
    holdpaths=[ORIGINAL/'ids'/f'{s}.jsonl' for s in ['valid','test','challenge']]
    evaluation=[POOL/'canonical/valid.jsonl',ROOT/'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl']
    blocks=read(preference)+read_jsonl(replay);hold=[r for p in holdpaths for r in read_jsonl(p)]
    previous=[p['row'] for p in read(FIRST/'source-candidates.json')]
    forbidden_ids={r['segment_id'] for r in blocks+hold+previous}
    forbidden_ids.update(r['segment_id'] for r in read(known)['exclusions'])
    forbidden_groups={r.get('leakage_group_id',r.get('group_id')) for r in blocks+hold+previous}
    forbidden_sources={norm(r['source']) for r in blocks+previous}
    forbidden_sources.update(norm(r['source']) for p in evaluation for r in read_jsonl(p))
    previous_reviews=[]
    for folder in ['semantic-preference-mining-20260928','coverage-preference-mining-20261003']:
        for path in sorted((ROOT/'reports'/folder).glob('review-round*.json')):
            values=read(path)
            if isinstance(values,list):
                forbidden_ids.update(r['segment_id'] for r in values);previous_reviews.append(path)
    assert None not in forbidden_groups
    annotation=ORIGINAL/'annotations.jsonl'
    inputs=[item(p) for p in [annotation,preference,replay,known,*holdpaths,*evaluation,*previous_reviews,FIRST/'source-candidates.json',FIRST/'source-review.json',FIRST/'preference-review.json',FIRST/'accepted-candidates.json',POOL/'prompt.json',BASE/'model.safetensors',ADAPTER/'adapters.safetensors',ADAPTER/'adapter_config.json']]
    pool_ids={r['segment_id'] for r in read_jsonl(POOL/'canonical/train_sft.jsonl')}
    eligible=[];seen=set()
    with annotation.open() as stream:
        for line in stream:
            split=re.search(r'"split"\s*:\s*"([^"\\]+)"',line)
            if not split or split[1] not in ['train','reserve']:continue
            sid=re.search(r'"segment_id"\s*:\s*"([^"\\]+)"',line)
            assert sid
            if sid[1] in forbidden_ids:continue
            row=json.loads(line);normalized=norm(row['source'])
            if row['leakage_group_id'] in forbidden_groups or normalized in forbidden_sources or normalized in seen:continue
            if row['selection_status']!='eligible_auto_screened' or row['synthetic'] or row['tokens']['complete']>800 or not 40<=row['source_visible_word_count']<=160:continue
            seen.add(normalized);eligible.append((row,features(row)))
    priority=lambda pair:hashlib.sha256(('training-errors24-round2-20261004:'+pair[0]['segment_id']).encode()).hexdigest()
    picked=[];ids=set();groups=set()
    def take(predicate,n,category):
        found=0
        for row,f in sorted(eligible,key=priority):
            if found==n:break
            if row['segment_id'] in ids or row['leakage_group_id'] in groups or not predicate(f):continue
            picked.append({'review_index':len(picked)+1,'retrieval_category':category,'cues':f,'row':row,'already_in_6928_SFT':row['segment_id'] in pool_ids,'assistant_source_review':'PENDING','human_gold':False});ids.add(row['segment_id']);groups.add(row['leakage_group_id']);found+=1
        assert found==n,(category,found,n)
    take(lambda f:f['words']>=80 and len(f['dynamic_roots'])>=2,8,'long_multiple_entities')
    take(lambda f:f['words']<80 and len(f['dynamic_roots'])>=2 and f['condition_negation_cue'],8,'condition_multiple_entities')
    take(lambda f:f['words']>=80 and f['condition_negation_cue'],8,'long_condition_negation')
    verify(inputs);assert len(picked)==len(groups)==24;OUT.mkdir()
    save(OUT/'plan.json',{'utc':utc(),'status':'REGISTERED_BEFORE_SOURCE_REVIEW_AND_GENERATION','hypothesis':'First17 diagnostics produced only3 concrete preferences. Compound multi-entity/condition and long-text source cues may retrieve additional material errors; risk cues are not gold labels.',
        'rows':24,'quotas':dict(Counter(p['retrieval_category'] for p in picked)),'selection':'SHA priority, group cap1,40–160 visible source words, max800 complete original tokens. First32 and their groups plus old reviewed IDs/preferences/replay/holdout identity and group/source exclusions. No model quality score used.',
        'inputs':inputs,'generator_adapter':str(ADAPTER.relative_to(ROOT)),'generator_choice':'Same frozen pure effective-batch2 DPO44 as diagnostic; no regression promotion.',
        'source_review':'Read full originals, retain unchanged adequate project targets, quarantine omissions/role/condition errors or context/revision uncertainty. No rewrites.',
        'negative_review':'Actual EOS model outputs only. Accept a distinct source-supported material error with adequate original. Style/terminology similarity alone not enough.',
        'combined_minimum_from_round1_unchanged':{'new_source_supported_pairs':8,'actual_role_or_condition_error_pairs':3,'long80_error_pairs':3},
        'generation':'Same frozen prompt/native greedy512; retain every full output and token including capped/empty failures. No COMET/API.',
        'next_training':'NOT_REGISTERED_OR_STARTED; register controlled fixed-budget comparison only if unchanged combined quality/coverage minimum passes.',
        'automatic_monitoring':False,'new_API_calls':0,'challenge_body_read':False,'targets_rewritten':False,'human_gold':False},exclusive=True)
    save(OUT/'source-candidates.json',picked,exclusive=True)
    save(OUT/'profile.json',{'utc':utc(),'status':'SOURCE_REVIEW_PENDING','selected_rows':24,'groups':24,'quotas':dict(Counter(p['retrieval_category'] for p in picked)),'selected_already_in_6928_SFT':sum(p['already_in_6928_SFT'] for p in picked),'eligible_before_cue_quotas':len(eligible),'challenge_body_read':False},exclusive=True)
    print(read(OUT/'profile.json'))


if __name__=='__main__':main()
