"""Post hoc template overlap check, no model calls or selection based on success."""
import json,sys,hashlib
from collections import defaultdict
import probe,numpy as np
from stats import read,index,D,OPP,IDS,mean,margin,O
def template(r):
    s=''.join(c if c in '#|-.?@G+' else '.' for row in r['grids']['north'] for c in row)
    return hashlib.sha256(s.encode()).hexdigest()
def predict(x,allowed):
    classes,folds,_=probe.design()
    allowed=np.array([k in allowed for k,g in probe.ROWS])
    pred=np.full(len(x),-1)
    for k in range(6):
        train=(folds!=k)&allowed
        test=(folds==k)&allowed
        xx=x[train]
        mu=xx.mean(axis=0)
        z=xx-mu
        y=np.eye(4)[classes[train]]
        gram=z@z.T
        ridge=float(np.mean(np.diag(gram)))
        w=np.linalg.solve(gram+ridge*np.eye(len(gram)),y-y.mean(axis=0))
        val=(x[test]-mu)@z.T@w+y.mean(axis=0)
        pred[test]=(val>=val.max(axis=1,keepdims=True)-probe.EPS).argmax(axis=1)
    assert (pred[allowed]>=0).all() and (pred[~allowed]==-1).all()
    return dict(n=int(allowed.sum()),correct=int((pred==classes).sum()),
                maps_all_four=int((pred==classes).reshape(-1,4).all(axis=1).sum()))
def compute():
    shapes=defaultdict(list)
    for r in read('maps'):shapes[template(r)].append(r['id'])
    shared={k:v for k,v in shapes.items() if len(v)>1}
    hold=[i for i in IDS if not any(i in v and any(j.startswith('d') for j in v) for v in shared.values())]
    assert len(hold)==43 and all(len(set(hold)&set(v))<=1 for v in shapes.values())
    x=index(read('executions'),('id','goal','arm'))
    a=index(read('neutral')); b=index(read('binding'),('id','goal','mark'))
    z=index(read('transfer'),('id','goal','kind'))
    pos=mean(margin(a[i,g],g) for i in hold for g in D)
    tr=mean(z[i,g,'random'+str(j)]['margin']-z[i,g,'patch']['margin'] for i in hold for g in D for j in range(3))
    base=sum(x[i,g,'raw']['success'] for i in hold for g in D)
    after=sum(x[i,g,'calibrated']['success'] for i in hold for g in D)
    bind=mean(margin(b[i,g,k],g) for k in ('G','X') for i in hold for g in D)
    features=probe.features()[0]['L24_O16']
    assert predict(features,IDS)['correct']==192
    return dict(design='Post hoc. Keep #|-.?@G+ in the north goal view, replace other visible cells by dots. This approximates room layout only. Omit all test maps with a dev template. No refitting of deployed offsets; rerun ridge within the retained sample and original folds.',
          template_groups=shared,distinct_across_dev_and_test=len(shapes),held_out_test_ids=hold,
          maps=len(hold),tasks=len(hold)*4,raw_arrivals=base,centered_arrivals=after,position=pos,transfer=tr,
          arrival=(after-base)/(4*len(hold)),binding=bind,refitted_L24_O16=predict(features,hold))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    p=O/'layout_check.json'
    v=compute()
    if sys.argv[1:]==['--create']:
        with p.open('x') as f:json.dump(v,f,indent=2);f.write('\n')
    else:assert v==json.loads(p.read_text())
    print('PASS',json.dumps({k:x for k,x in v.items() if k not in ['design','template_groups','held_out_test_ids']}))
