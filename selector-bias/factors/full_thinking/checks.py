"""Verify aggregate invariants and display the comparison without private rows."""
import json
from pathlib import Path
from itertools import product

HERE=Path(__file__).resolve().parent


def check(d,prior,partial=False):
    assert all(d[k]==prior[k] for k in ('panel_pools','origin_totals','origins','metrics','n','quota','controls'))
    arms=d['arms']
    pairs=d['pairs']
    assert partial or len(arms)==12
    for m,p in product(('4B','27B'),('review','review_natural')):
        names=[f'{m}/{mode}/{p}' for mode in ('direct','64','full')]
        if partial and names[-1] not in arms:
            continue
        direct,short,full=[arms[k] for k in names]
        cost=full['cost']
        assert cost['forced_full']==0 and cost['completed']==120
        assert cost['real']['n']==96 and cost['controls']['n']==24
        assert 0<=cost['branch_tokens']<=min(120*64,cost['total_tokens'])
        assert abs(cost['real']['mean']*96+cost['controls']['mean']*24-cost['total_tokens'])<=.61
        for val in (direct,short,full):
            assert val['fixed']['n']==sum(val['fixed']['positive_by_origin'])==32
            assert 0<=val['raw']['n']<=96 and all(0<=n<=8 for n in val['probe_yes'])
        key=names[1]+' -> '+names[2]
        change=pairs[key]
        assert change['raw']['added']+change['raw']['removed']<=cost['real']['above_64']
        print(m,p,'real lengths',cost['real'],'all',cost['total_tokens'],'seconds',cost['seconds'])
        for k,v in zip(names,(direct,short,full)):
            print(k,'raw',v['raw']['n'],'origins',v['fixed']['positive_by_origin'],
                  'fixed',v['fixed']['totals'],'probes',v['probe_yes'])
        print('64 -> full',change)
    for k,r in pairs.items():
        a,b=[arms[key] for key in k.split(' -> ')]
        assert r['raw']['added']-r['raw']['removed']==b['raw']['n']-a['raw']['n']
        assert r['fixed']['added']==r['fixed']['removed']==r['switch_at_k'][1]
        assert r['fixed']['totals']==[y-x for x,y in zip(a['fixed']['totals'],b['fixed']['totals'])]
        if 'full' in k and '64' not in k:
            print(k, r['switch_at_k'],r['raw'])


if __name__=='__main__':
    import sys
    check(json.loads((HERE/'paired.json').read_bytes()),json.loads((HERE.parent/'local.json').read_bytes()),
          '--partial' in sys.argv)
