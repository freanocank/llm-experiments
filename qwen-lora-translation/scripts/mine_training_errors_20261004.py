"""A fixed training-only source batch; cues retrieve, never certify semantics."""
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from independent_replay_support_20261004 import ROOT, check_frozen, item, read, read_jsonl, save, utc, verify

OUT = ROOT/'reports/training-error-mining-20261004'
ORIGINAL = ROOT/'data/prepared/ek2-real-v0.1'
POOL = ROOT/'data/prepared/ek2-expanded-sft-v2-lore-ui'
ADAPTER = ROOT/'adapters/2026-10-03_coverage_accum_dpo_01/step-0044'
BASE = Path('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit')
TERRAIN_ID = 'EK2-49261bc916334d7e69cd'


def norm(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def features(row):
    source=row['source']
    return {
        'dynamic_roots':sorted(set(re.findall(r'\[([A-Za-z_][A-Za-z_0-9]*)\.',source))),
        'condition_negation_cue':bool(re.search(r'\b(unless|only if|if|except|without|neither|no longer|not|cannot|never)\b',source,re.I)),
        'role_lexical_cue':bool(re.search(r'\b(teacher|pupil|student|mentor|servant|master|subject|liege|vassal|ordered|orders|persuad|convinc|appoint|replac|betray|attack|defend|owner)\w*\b',source,re.I)),
        'words':row['source_visible_word_count'],
        'icons':re.findall(r'@[A-Za-z0-9_]+!',source),
    }


def main():
    check_frozen()
    assert not OUT.exists(), 'Never overwrite a source review or generation batch'
    prior_files=[];prior_ids=set()
    for folder in ['semantic-preference-mining-20260928','coverage-preference-mining-20261003']:
        for path in sorted((ROOT/'reports'/folder).glob('review-round*.json')):
            data=read(path)
            if isinstance(data,list):
                prior_ids.update(r['segment_id'] for r in data);prior_files.append(path)
    preference=ROOT/'data/prepared/ek2-coverage-preference-v2-20261003/preference-pairs.json'
    replay=ROOT/'data/prepared/ek2-independent-replay-20261004/canonical/train_sft.jsonl'
    hold_paths=[ORIGINAL/'ids'/f'{split}.jsonl' for split in ['valid','test','challenge']]
    known_exclusions=ROOT/'reports/independent-replay-queue-20261004/selection-candidates.json'
    blocks=read(preference)+read_jsonl(replay)
    hold=[r for p in hold_paths for r in read_jsonl(p)]
    forbidden_ids={r['segment_id'] for r in blocks+hold}|prior_ids
    forbidden_ids.update(r['segment_id'] for r in read(known_exclusions)['exclusions'])
    forbidden_groups={r.get('leakage_group_id',r.get('group_id')) for r in blocks+hold}
    evaluation=[POOL/'canonical/valid.jsonl',ROOT/'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl']
    forbidden_sources={norm(r['source']) for r in blocks}
    forbidden_sources.update(norm(r['source']) for p in evaluation for r in read_jsonl(p))
    assert None not in forbidden_groups
    annotations=ORIGINAL/'annotations.jsonl'
    inputs=[item(p) for p in [annotations,preference,replay,known_exclusions,*hold_paths,*evaluation,*prior_files,POOL/'prompt.json',BASE/'model.safetensors',ADAPTER/'adapters.safetensors',ADAPTER/'adapter_config.json']]
    original_pool_ids={r['segment_id'] for r in read_jsonl(POOL/'canonical/train_sft.jsonl')}
    eligible=[];profile=Counter();seen_sources=set()
    with annotations.open() as stream:
        for line in stream:
            # Held-out body text is never parsed or classified. Only identity
            # metadata above is used for blocking; challenge remains sealed.
            split=re.search(r'"split"\s*:\s*"([^"\\]+)"',line)
            if not split or split[1] not in ['train','reserve']:continue
            sid=re.search(r'"segment_id"\s*:\s*"([^"\\]+)"',line)
            assert sid
            if sid[1] in forbidden_ids:continue
            row=json.loads(line)
            if row['leakage_group_id'] in forbidden_groups or norm(row['source']) in forbidden_sources:continue
            if row['selection_status']!='eligible_auto_screened' or row['synthetic'] or row['tokens']['complete']>800:continue
            if row['segment_id']!=TERRAIN_ID and not 12<=row['source_visible_word_count']<=160:continue
            if norm(row['source']) in seen_sources:continue
            seen_sources.add(norm(row['source']));f=features(row)
            profile['eligible_disjoint_new_source']+=1
            for key,val in [('multiple_roots',len(f['dynamic_roots'])>=2),('condition_negation',f['condition_negation_cue']),('long80',f['words']>=80),('role_lexical_cue',f['role_lexical_cue'])]:profile[key]+=bool(val)
            eligible.append((row,f))
    picked=[];groups=set();picked_ids=set()
    priority=lambda pair:hashlib.sha256(('training-errors32-20261004:'+pair[0]['segment_id']).encode()).hexdigest()
    def take(predicate,count,category):
        n=0
        for row,f in sorted(eligible,key=priority):
            if n==count:break
            if row['segment_id'] in picked_ids or row['leakage_group_id'] in groups or not predicate(row,f):continue
            picked.append({'review_index':len(picked)+1,'retrieval_category':category,'cues':f,'already_in_6928_SFT':row['segment_id'] in original_pool_ids,'row':row,'assistant_source_review':'PENDING','human_gold':False})
            groups.add(row['leakage_group_id']);picked_ids.add(row['segment_id']);n+=1
        assert n==count,(category,n,count)
    take(lambda r,f:r['segment_id']==TERRAIN_ID,1,'four_terrain_structure')
    take(lambda r,f:len(f['dynamic_roots'])>=2 and f['words']<80,8,'multiple_entity_cue')
    take(lambda r,f:f['condition_negation_cue'] and f['words']<80,8,'condition_negation_cue')
    take(lambda r,f:f['words']>=80,8,'long80')
    take(lambda r,f:f['role_lexical_cue'],7,'role_lexical_cue')
    assert len(picked)==len(picked_ids)==len(groups)==32
    verify(inputs);OUT.mkdir()
    save(OUT/'plan.json',{
        'utc':utc(),'status':'REGISTERED_BEFORE_GENERATION_AND_REVIEW','hypothesis':'Additional real source-supported structure, actor/recipient and condition errors may be more useful than further repetition or unguided replay weight changes.',
        'rows':32,'quotas':dict(Counter(r['retrieval_category'] for r in picked)),'group_cap':1,
        'selection':'SHA priority fixed before outputs within source-cue strata; four-terrain candidate was previously source-reviewed and explicitly retained with an exception to the general12-word retrieval floor. All previous220 reviewed source IDs excluded, including adverse originals. Cues are retrieval signals, not gold labels.',
        'preparation_failure_retained':'reports/training-error-mining-prepare-attempt01-20261004/failure.json',
        'inputs':inputs,'generator_adapter':str(ADAPTER.relative_to(ROOT)),'generator_choice':'Previously frozen pure effective-batch2 DPO endpoint44; chosen as diagnostic output system, not promoted using exposed regression.',
        'generation':'Same frozen direct-translation prompt and local model/native precision, greedy max512, full raw outputs/tokens retained. No COMET-based candidate selection, no API.',
        'source_review':'Read every full source/project target before generation. Keep unaltered originals only if no clear material source error. Quarantine uncertainty, wrong originals, unknown functional transcreation or version mismatch; do not rewrite targets.',
        'preference_review':'Read every retained full source/original/generated output; accept only a concrete source-supported model error and adequate original translation. Similarity, style, automatic literal counters and model score alone never establish preference. Human gold false.',
        'minimum_for_coverage_training':{'new_source_supported_pairs':8,'actual_role_or_condition_error_pairs':3,'long80_error_pairs':3},
        'next_training':'NOT_REGISTERED_OR_STARTED. If sufficient, register a bounded same-initializer/fixed-budget comparison before updates; otherwise preserve failure and coverage limitation. Do not loosen standards or fabricate negatives.',
        'challenge_body_read':False,'evaluation_used_to_retrieve_training_rows':False,'automatic_monitoring':False,'new_API_calls':0,'target_rewrites':0},exclusive=True)
    save(OUT/'source-candidates.json',picked,exclusive=True)
    save(OUT/'profile.json',{'utc':utc(),'status':'SOURCE_REVIEW_PENDING_NOT_TRAINING_DATASET','eligible_cue_counts':dict(profile),'selected_rows':32,'selected_quotas':dict(Counter(p['retrieval_category'] for p in picked)),'groups':32,'previous_reviewed_ids_excluded':len(prior_ids),'selected_already_in_6928_SFT':sum(p['already_in_6928_SFT'] for p in picked),'held_out_used_only_for_isolation':True},exclusive=True)
    print(read(OUT/'profile.json'))


if __name__=='__main__':main()
