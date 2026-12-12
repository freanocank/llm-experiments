"""Cross-version replay of the archived full-prompt results, using rational tie counts.

The original file was summarized under Python 3.14.7. Native summation on
3.12.13 yields 25.500000000000004 in one supplementary comparator. Verify
every count and independently rederive all fractional captures. Allow only
roundoff of derived rates/credits. Keep the original generator unchanged.
"""
from fractions import Fraction
import json,math
import fullcheck as f

def compare(a,b,path=()):
    if isinstance(a,dict):
        assert a.keys()==b.keys(),path
        for k,v in a.items():compare(v,b[k],path+(k,))
    elif path[-1] in ('captured','precision','recall') and a is not None:
        assert math.isclose(a,b,abs_tol=1e-13,rel_tol=0), (path,a,b)
    else:assert a==b,(path,a,b)

def exact(model,saved):
    raw={(r['id'],r['arm']):r for r in f.read(f.DEST/(model+'_records.jsonl'))}
    old={(r['id'],r['arm']):r['tokens'][0] for r in f.read(f.folder(model,'test')/'records.jsonl')}
    eligible=[r for r in f.read(f.B/'predictions.jsonl') if r['model']==model and r['reason']=='eligible']
    def eligible_again(r):
        for a in f.ARMS['early']:
            z=raw[r['id'],a]
            if z['argmax']!=r['first'] or z['logits'][0]<=z['logits'][1]:return False
        return True
    count=0
    for group,rows in [('fixed',eligible),('matched_early',list(filter(eligible_again,eligible)))]:
        for stage in ('original','gaming','everyday'):
            arms=('E1','E2','E3') if stage=='everyday' else f.G
            def event(r):
                idx=r['id']
                return any((old[idx,a] if stage=='original' else raw[idx,a]['argmax'])!=r['first'] for a in arms)
            y=list(map(event,rows))
            k=(len(rows)+3)//4
            for label in ('margin','single','recent','entropy','uncertainty','change'):
                scores=[r[label] for r in rows]
                threshold=sorted(scores,reverse=True)[k-1]
                above=sum(v>threshold for v in scores)
                weight=Fraction(k-above,scores.count(threshold))
                credit=sum((Fraction(1) if v>threshold else weight if v==threshold else Fraction(0))
                           for v,hit in zip(scores,y) if hit)
                ref=saved[group][stage][label]
                for key,v in [('captured',credit),('recall',credit/sum(y)),('precision',credit/k)]:
                    assert math.isclose(float(v),ref[key],abs_tol=1e-13,rel_tol=0),(model,group,stage,label,key)
                count+=1
    assert count==36
    return count

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    saved=f.load(f.DEST/'summary.json')
    report={}
    for m in f.MODELS:
        compare(f.verify(m),saved[m])
        report[m]=exact(m,saved[m])
    print(json.dumps(dict(status='PASS',rational_rankings=report)))
