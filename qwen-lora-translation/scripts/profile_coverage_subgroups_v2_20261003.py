"""Descriptive source-pattern slices; no endpoint selection or gold labels."""
import re
from sacrebleu.metrics import BLEU, CHRF
from coverage_dpo_support_v2_20261003 import *


def main():
    assert read(REPORT/'independent-audit.json')['status'] == 'PASS'
    systems = ['old27_sft','old27_dpo','sft','dpo','DS_01']
    output = []
    for split in ['dev200','regression300']:
        rows = read(REPORT/f'{split}.comparison.json')
        categories = {
            'source_whitespace_words80':lambda s:len(s.split())>=80,
            'multiple_dynamic_roots':lambda s:len(set(re.findall(r'\[([A-Za-z_][A-Za-z_0-9]*)\.',s)))>=2,
            'condition_or_negation_word_cue':lambda s:bool(re.search(r'\b(unless|only if|if|except|without|neither|no longer|not|cannot|never)\b',s,re.I)),
        }
        for category, condition in categories.items():
            selected = [r for r in rows if condition(r['source'])]
            if not selected:continue
            metrics = {}
            for key in systems:
                scores = [r['COMET'][key] for r in selected]
                texts = [r['translations'][key] for r in selected]
                refs = [[r['reference'] for r in selected]]
                metrics[key] = {'COMET':sum(scores)/len(scores) if all(v is not None for v in scores) else None,
                    'BLEU':BLEU(tokenize='zh').corpus_score(texts,refs).score,
                    'chrF':CHRF().corpus_score(texts,refs).score}
            output.append({'split':split,'cue':category,'rows':len(selected),
                'groups':len({r['group_id'] for r in selected}),
                'segment_ids':[r['segment_id'] for r in selected],'metrics':metrics})
    save(REPORT/'descriptive-source-patterns.json',{'utc':utc(),'plan':item(QUEUE/'descriptive-slice-plan.json'),
        'rows':output,'source_patterns_are_not_gold_labels':True,'overlapping_categories':True,
        'no_endpoint_reselection':True,'not_inferential_subgroup_proof':True,
        'DS_01_is_single_cached_round_not_ten_round_mean':True},exclusive=True)


if __name__=='__main__':main()
