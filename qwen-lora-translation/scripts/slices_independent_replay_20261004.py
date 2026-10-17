"""Descriptive source-cue slices after complete audit; overlapping slices are not additive."""
import re
from sacrebleu.metrics import BLEU,CHRF
from independent_replay_support_20261004 import *

def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    summaries={}
    rules={'all':lambda s:True,'source_icon':lambda s:bool(re.search(r'@[A-Za-z0-9_]+!',s)),
        'source_multiple_icons':lambda s:len(re.findall(r'@[A-Za-z0-9_]+!',s))>1,
        'source_long80':lambda s:len(s.split())>=80,'condition_negation_cue':lambda s:bool(re.search(r'\b(if|unless|not|never|cannot|without|only)\b',s,re.I))}
    for split in ['dev200','regression300']:
        rows=read(REPORT/f'{split}.comparison.json');d={}
        for name,rule in rules.items():
            pop=[r for r in rows if rule(r['source'])];n=len(pop)
            if not pop: d[name]={'rows':0,'groups':0,'metrics':None};continue
            refs=[r['reference'] for r in pop];metrics={}
            for key in ['batch2_dpo','mixed']:
                texts=[r['translations'][key] for r in pop];scores=[r['COMET'][key] for r in pop]
                metrics[key]={'COMET':None if any(s is None for s in scores) else sum(scores)/n,
                    'BLEU':BLEU(tokenize='zh',smooth_method='exp',effective_order=False).corpus_score(texts,[refs]).score,
                    'chrF':CHRF(char_order=6,word_order=0,beta=2).corpus_score(texts,[refs]).score}
            differences={m:None if any(metrics[k][m] is None for k in metrics) else metrics['mixed'][m]-metrics['batch2_dpo'][m] for m in ['COMET','BLEU','chrF']}
            d[name]={'rows':n,'groups':len({r['group_id'] for r in pop}),'metrics':metrics,'mixed_minus_pure':differences,
                'segment_ids':[r['segment_id'] for r in pop],'no_statistical_superiority_claim':True}
        summaries[split]=d
    save(REPORT/'source-cue-slices.json',{'scope':'DESCRIPTIVE_OVERLAPPING_SOURCE_CUES_NOT_HUMAN_ERROR_TYPES',
        'slices':summaries,'limitations':['Slices overlap and are not additive.','Small source-icon slices are case probes, not general error rates or independent superiority tests.','Source word-count is whitespace-based; cue labels are not verified gameplay roles.','Evaluation slices are not used to copy references into training.']},exclusive=True)
    print({split:{k:{'rows':v['rows'],'differences':v.get('mixed_minus_pure')} for k,v in d.items()} for split,d in summaries.items()})

if __name__=='__main__':main()
