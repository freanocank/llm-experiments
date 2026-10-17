"""Boundary/count invariants for every planned key mask, without a model."""
from routing import blocked_positions,SEEDS


for start,period in [(325,9),(177,30),(259,26),(171,20)]:
    for step in range(48):
        q=start+4*period-1+step
        loop,_=blocked_positions('loop',start,period,q)
        for mode,seed in [('prefix_recent',None)]+[('prefix_random',s) for s in SEEDS]:
            blocked,_=blocked_positions(mode,start,period,q,seed)
            assert len(blocked)==len(loop)==len(set(blocked))
            assert 0 not in blocked and all(0<k<start for k in blocked)
        target,keep=blocked_positions('restore_phase',start,period,q)
        for seed in SEEDS:
            control,other=blocked_positions('restore_random',start,period,q,seed)
            assert len(control)==len(target) and len(keep)==len(other)
            assert not set(keep).intersection(other)
            assert set(control).union(other)==set(loop)
        assert all(0<k<q for k in loop+target)
print('All 192 position cases and matched-control invariants PASS')
