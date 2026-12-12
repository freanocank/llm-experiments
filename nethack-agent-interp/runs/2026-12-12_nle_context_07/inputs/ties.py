"""Post-hoc finite sensitivity to every global top-score tie priority. No inference."""
import itertools,sys
from context import D,DIR,lines,load,save,O,sha,fixtures,DATA
from order import RAW
from meaning import R
DEST=O/'ties.json'
def evaluate(choices,order):
    def pick(scores):return max(order,key=lambda d:scores[d])
    changes=[];lost=[];gained=[];before=after=0
    for t,a,b in choices:
        aa=pick(a);bb=pick(b);goal=t['axis']
        before+=aa==goal;after+=bb==goal
        if aa!=bb:
            changes.append(t['id'])
            if aa==goal:lost.append(t['id'])
            if bb==goal:gained.append(t['id'])
    return dict(before=before,after=after,changed=changes,lost=lost,gained=gained,net=before-after)
def summary(data):
    priorities=list(itertools.permutations(D))
    outs=[evaluate(data,p) for p in priorities]
    out={}
    for k in ('before','after','changed','lost','gained','net'):
        counts=[len(z[k]) if isinstance(z[k],list) else z[k] for z in outs]
        out[k]=[min(counts),max(counts)]
        if isinstance(outs[0][k],list):
            out[k+'_all']=sorted(set.intersection(*[set(z[k]) for z in outs]))
    out['details']=[dict(priority=list(p),**z) for z,p in zip(outs,priorities)]
    out['default']=outs[priorities.index(tuple(sorted(D,key=DIR.get)))]
    return out
def compute():
    data=lines(DATA)
    yx={r['id']:r for r in lines(RAW)}
    same={r['id']:r['same'] for r in lines(R)}
    xs=fixtures()
    q={t['id']:t for t in xs if t['axis'] in ('north','south')}
    out=dict(files={p.name:sha(p) for p in (DATA,RAW,R)})
    for m in ('000','111'):
        pairs=[(q[r['id']],r) for r in data if r['id'] in q and r['mask']==m and r['style']=='fixed']
        assert len(pairs)==36
        out[m]=summary([(t,r['base']['logits'],r['edit']['logits']) for t,r in pairs])
    out['meaning']=summary([(t,r['base']['logits'],same[t['id']]['logits']) for t,r in pairs])
    for arm in ('same','edit'):
        for style in ('xy','yx'):
            sub=[]
            for t,r in pairs:
                if int(t['id'][1:])<12:continue
                a=t['id']
                z=yx[a] if style=='yx' else dict(r,same=same[a])
                sub.append((t,z['base']['logits'],z[arm]['logits']))
            assert len(sub)==30
            out[style+'_'+arm]=summary(sub)
    return out
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('create','verify')
    out=compute()
    if sys.argv[1]=='create':save(DEST,out)
    assert load(DEST)==out
    for k,v in list(out.items())[1:]:
        print(k,'changed',v['changed'],'lost',v['lost'],'gained',v['gained'],'net loss',v['net'],'always lost',v['lost_all'])
