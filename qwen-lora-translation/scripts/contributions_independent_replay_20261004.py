"""Describe score sensitivity without turning model-score deltas into human error labels."""
from independent_replay_support_20261004 import *


def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    result={}
    for split in ['dev200','regression300']:
        rows=read(REPORT/f'{split}.comparison.json')
        assert all(r['COMET'][key] is not None for r in rows for key in ['mixed','batch2_dpo'])
        ranked=[]
        for r in rows:
            ranked.append({'segment_id':r['segment_id'],
                           'delta_COMET':r['COMET']['mixed']-r['COMET']['batch2_dpo'],
                           'translations_identical':r['translations']['mixed']==r['translations']['batch2_dpo']})
        net=sum(r['delta_COMET'] for r in ranked)
        magnitude=sum(abs(r['delta_COMET']) for r in ranked)
        by_magnitude=sorted(ranked,key=lambda r:(-abs(r['delta_COMET']),r['segment_id']))
        result[split]={'rows':len(rows),'identical_outputs':sum(r['translations_identical'] for r in ranked),
            'COMET_delta_sum':net,'COMET_delta_mean':net/len(rows),
            'COMET_absolute_delta_sum':magnitude,
            'largest_absolute_score_changes':[{**r,
                'fraction_of_net_change':None if net==0 else r['delta_COMET']/net,
                'fraction_of_absolute_changes':None if magnitude==0 else abs(r['delta_COMET'])/magnitude}
                for r in by_magnitude[:10]],
            'positive_score_rows':sum(r['delta_COMET']>0 for r in ranked),
            'negative_score_rows':sum(r['delta_COMET']<0 for r in ranked)}
    save(REPORT/'score-sensitivity.json',{'status':'DESCRIPTIVE_SCORE_CHANGES_NOT_HUMAN_QUALITY_RATES',
        'splits':result,'caveats':['Equal or changed wording is not equivalent to equal or changed quality.',
        'The signed fraction of a net change can exceed one when other rows move in the opposite direction.',
        'Single-reference COMET changes are not verified error corrections. All rows remain in the score.']},exclusive=True)
    print(result)


if __name__=='__main__':main()
