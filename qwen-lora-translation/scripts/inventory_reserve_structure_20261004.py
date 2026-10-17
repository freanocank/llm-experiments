"""Inspect reserve-only structure cues; held-out records are skipped before body decoding."""
import re
import unicodedata
from collections import Counter
from independent_replay_support_20261004 import *


def norm(text):return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())


def main():
    check_frozen();cfg=read(PROTOCOL);original=ROOT/'data/prepared/ek2-real-v0.1'
    pool_path=ROOT/'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/train_sft.jsonl'
    annotations=original/'annotations.jsonl'
    idpaths=[original/'ids'/f'{split}.jsonl' for split in ['valid','test','challenge']]
    inputs=[item(annotations),item(pool_path),*[item(p) for p in idpaths]]
    blocked=read(ROOT/cfg['arms']['control']['package']/'preference-pairs.json')+read_jsonl(ROOT/cfg['replay_package']/'canonical/train_sft.jsonl')
    evaluation=[r for p in idpaths for r in read_jsonl(p)]
    forbidden_ids={r['segment_id'] for r in evaluation+blocked}
    forbidden_groups={r.get('leakage_group_id',r.get('group_id')) for r in evaluation+blocked}
    forbidden_sources={norm(r['source']) for r in blocked}
    forbidden_sources.update(norm(r['source']) for r in read_jsonl(ROOT/cfg['arms']['control']['package']/'canonical/valid.jsonl')+read_jsonl(ROOT/cfg['regression_prompts']))
    assert None not in forbidden_groups
    pool=read_jsonl(pool_path);already_ids={r['segment_id'] for r in pool}
    already_sources={norm(r['source']) for r in pool}
    counts=Counter();candidates=[]
    with annotations.open() as stream:
        for line in stream:
            # Read only the split/ID scalar from non-reserve lines. In particular,
            # no challenge source/target is parsed, retrieved or classified.
            split=re.search(r'"split"\s*:\s*"([^"\\]+)"',line)
            if not split or split[1]!='reserve':continue
            sid=re.search(r'"segment_id"\s*:\s*"([^"\\]+)"',line)
            assert sid
            if sid[1] in forbidden_ids or sid[1] in already_ids:continue
            row=__import__('json').loads(line)
            if row['leakage_group_id'] in forbidden_groups:continue
            source=norm(row['source'])
            if source in forbidden_sources or source in already_sources:continue
            counts['reserve_not_current_pool_and_evaluation_disjoint']+=1
            icons=re.findall(r'@[A-Za-z0-9_]+!',row['source'])
            if not icons:continue
            counts['any_icon']+=1
            if len(icons)<2:continue
            counts['multiple_icon_occurrences']+=1
            if len(set(icons))<2:continue
            counts['different_icon_combinations']+=1
            counters_match=Counter(icons)==Counter(re.findall(r'@[A-Za-z0-9_]+!',row['target']))
            eligible=row['selection_status']=='eligible_auto_screened' and not row['synthetic'] and row['tokens']['complete']<=1024 and counters_match
            counts['automatically_screened_capacity_and_icon_counter_match']+=eligible
            candidates.append({'segment_id':row['segment_id'],'group_id':row['leakage_group_id'],
                'module':row['module'],'source_icons':icons,'icon_counters_match':counters_match,
                'existing_selection_status':row['selection_status'],'existing_selection_reasons':row['selection_reasons'],
                'complete_tokens':row['tokens']['complete'],'candidate_only':eligible,'semantic_review':'NOT_RUN'})
    verify(inputs)
    save(QUEUE/'next-reserve-structure-inventory.json',{'utc':utc(),'status':'RESERVE_ONLY_INVENTORY_NOT_DATASET_OR_TRAINING',
        'inputs':inputs,'counts':dict(counts),'combination_candidates':candidates,
        'limitations':['Only reserve records were decoded; non-reserve records were skipped using split/ID metadata.',
                      'Challenge identities/groups were read to forbid their use, not their texts or outputs.',
                      'Heuristic screening and icon counter matching are not reference-version or semantic confirmation.',
                      'No new dataset, preference label, translation, optimizer update or API call was produced.']},exclusive=True)
    print(dict(counts));print('combination metadata',candidates)


if __name__=='__main__':main()
