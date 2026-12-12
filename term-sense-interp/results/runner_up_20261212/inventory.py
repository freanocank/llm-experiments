"""Check target novelty from extracted headword lists. --original also checks the parent repository."""
from design import sig,read,B,ROOT,obj,sources,put
import sys,re
def extract():
    d={}
    for r in obj(B/'disjoint.json'):
        p=ROOT/r['source']
        assert sig(p)==r['sha256']
        d[r['sha256']]=sorted({v['term'].lower() for v in read(p)})
    return d
if __name__=='__main__':
    path=B/'previous_targets.json'
    if '--original' in sys.argv:
        d=extract()
        if not path.exists():put(path,d)
        assert obj(path)==d
    items=obj(path)
    current={r['term'] for r in sources()}
    assert len(items)==3 and len(current)==96
    for r in obj(B/'disjoint.json'):
        old=items[r['sha256']]
        assert len(set(old))==len(old)==r['previous']
        assert not current.intersection(old) and r['headword_overlap']==[]
        print('PASS',len(old),'earlier targets')
    demos=set(sum(obj(B/'packs.json').values(),[]))
    assert len(demos)==52
    for d in demos:
        assert not set(re.findall(r'\b[a-z]+\b',d.split('|')[0].lower())).intersection(current)
    print('PASS',len(demos),'distinct demonstrations')
