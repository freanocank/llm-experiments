"""Read-only next-direction inventory: cues are candidates, never semantic gold labels."""
import re
import unicodedata
from collections import Counter
from independent_replay_support_20261004 import *


def norm(text):return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())
def group(row):return row.get('group_id',row.get('leakage_group_id'))


def main():
    check_frozen();cfg=read(PROTOCOL)
    paths=[ROOT/'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/train_sft.jsonl',
           ROOT/cfg['arms']['control']['package']/'preference-pairs.json',
           ROOT/cfg['replay_package']/'canonical/train_sft.jsonl',
           ROOT/cfg['arms']['control']['package']/'canonical/valid.jsonl',
           ROOT/cfg['regression_prompts']]
    sources=[item(p) for p in paths]
    pool=read_jsonl(paths[0]);assert len(pool)==6928
    blockers=read(paths[1])+read_jsonl(paths[2])+read_jsonl(paths[3])+read_jsonl(paths[4])
    ids={r['segment_id'] for r in blockers};groups={group(r) for r in blockers};texts={norm(r['source']) for r in blockers}
    assert None not in groups and all(group(r) is not None for r in pool)
    eligible=[r for r in pool if r['segment_id'] not in ids and group(r) not in groups and norm(r['source']) not in texts]
    def counts(rows):
        icons=[r for r in rows if re.search(r'@[A-Za-z0-9_]+!',r['source'])]
        multiple=[r for r in icons if len(re.findall(r'@[A-Za-z0-9_]+!',r['source']))>1]
        different=[r for r in multiple if len(set(re.findall(r'@[A-Za-z0-9_]+!',r['source'])))>1]
        matched=[r for r in different if Counter(re.findall(r'@[A-Za-z0-9_]+!',r['source']))==Counter(re.findall(r'@[A-Za-z0-9_]+!',r['target']))]
        return {'rows':len(rows),'groups':len({group(r) for r in rows}),
            'any_icon_rows':len(icons),'multiple_icon_occurrence_rows':len(multiple),
            'different_icon_combination_rows':len(different),
            'combination_icon_counters_match_rows':len(matched),
            'combination_icon_counters_match_groups':len({group(r) for r in matched}),
            'combination_counter_match_candidate_ids':[r['segment_id'] for r in matched]}
    verify(sources)
    payload={'utc':utc(),'status':'READ_ONLY_CUE_INVENTORY_NO_SELECTION_OR_TRAINING',
        'sources':sources,'whole_original_pool':counts(pool),'disjoint_remaining_pool':counts(eligible),
        'exclusion':'Exclude ID, inherited group and NFKC/casefold/space-normalized source overlap with preference44, replay44, dev200 and exposed regression300.',
        'limitations':['Literal counter matching is not semantic, reference-version or gameplay correctness.',
                      'No candidate was promoted into a new training package or automatically labeled as a correct target.',
                      'All remaining rows were already in the parent SFT corpus. Challenge100 was not opened.']}
    save(QUEUE/'next-training-coverage-inventory.json',payload,exclusive=True)
    print({k:{a:b for a,b in payload[k].items() if not a.endswith('_ids')} for k in ['whole_original_pool','disjoint_remaining_pool']})


if __name__=='__main__':main()
