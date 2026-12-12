"""Post-hoc coordinate sufficiency control. NLE venv only. Reads no chars when deciding."""
import sys,json
from wild_engine import isolated,replay
from wild_design import O,I,D,check,save,load,sha
from wild_audit import inspect
def arithmetic(p,target):
    x,y=(a-b for a,b in zip(target,p))
    assert x or y
    if abs(x)>=abs(y):return 'east' if x>0 else 'west'
    return 'south' if y>0 else 'north'
def batches():
    instances=load(O/'wild_seeds.json')['fixtures']
    items=[]
    with isolated() as e:
        for t in instances:
            a=[]
            p=t['start']
            while len(a)<6:
                d=arithmetic(p,t['goal'])
                a.append(d)
                epi=replay(e,t,a)
                p=epi['steps'][-1]['position']
                if epi['status']!='active':break
            row=dict(id=t['id'],actions=a,episode=epi)
            row['score']=inspect(t,row)
            items.append(row)
    return items
def main():
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    check()
    data=batches()
    assert len(data)==8
    source=O/'wild_seeds.json'
    result=dict(scope='Post hoc. Handwritten coordinate-only greedy policy on the same seeds, longest axis first, x wins ties. No map or model.',
        cases=data,script_sha256=sha(I/'wild_arithmetic.py'),seed_file_sha256=sha(source),
        totals={q:sum(r['score'][q] for r in data) for q in ['success','attempts','no_move','repeat']})
    dest=O/'wild_arithmetic.json'
    if sys.argv[1]=='create':save(dest,result)
    assert load(dest)==result
    print('PASS native coordinate-only control',result['totals'])
if __name__=='__main__':main()
