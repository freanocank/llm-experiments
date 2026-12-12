"""One development-only readout and four counterfactual additions. One dsh decision per state."""
import numpy as np
from policy import O,lines,write,Harness,DIR,choose
from maps import OP,question
from collect import Capture,digest
from localize import Replay,bits
from lock import check
import sys,time
def unpack(v):return (v.astype('<u4')<<16).view('<f4').astype(np.float64)
def fit():
    dev=sorted((r for r in lines(O/'dev.jsonl') if r['condition']=='detour'),key=lambda v:v['id'])
    assert len(dev)==64
    with np.load(O/'dev_states.npz') as a:x=np.stack([unpack(a[r['id']+'_L24']) for r in dev])
    y=np.eye(4)[[list(DIR).index(r['optimal']) for r in dev]]
    mu=x.mean(0)
    u=x-mu
    g=u@u.T
    reg=np.trace(g)/64
    return mu,u.T@np.linalg.solve(g+reg*np.eye(64),y-y.mean(0))
def read(fitdata,v):
    mu,w=fitdata
    scores=dict(zip(DIR,((unpack(v)-mu)@w+.25).tolist()))
    return choose(scores),scores
def templates():
    model=Capture()
    vectors={}
    with Harness() as agent,(O/'templates.jsonl').open('x') as fp:
        for d in DIR:
            rec=agent.proposal('只调用一次 propose_action，提交指定方向 '+d+'。',model)
            vectors[d]=model.v
            write(fp,dict(target=d,sha256=digest(model.v),**rec))
    with (O/'templates.npz').open('xb') as f:np.savez(f,**vectors)
def offsets():
    with np.load(O/'templates.npz') as data:
        x=np.stack([unpack(data[d]) for d in DIR])
    return dict(zip(DIR,x-x.mean(0)))
def add(v,b):
    # BF16 round-to-nearest-even after float32 addition. Native values on input and output.
    ui=(unpack(v).astype('<f4')+b.astype('<f4')).view('<u4')
    return ((ui+0x7fff+((ui>>16)&1))>>16).astype('<u2')
class Controller(Replay):
    def __init__(self):
        super().__init__()
        self.fit=fit()
        self.delta=offsets()
    def decide(self,agent,q,old=None,all_dirs=False):
        import mlx.core as mx
        def decide_from_messages(messages,tools,free):
            assert not free
            self.mode='base'
            self.saved={}
            self.state={}
            self.pos=-1
            raw=self.local(messages,tools)
            assert self.pos==16 and len(self.state)==32
            h=bits(self.saved[24,'residual'])
            if old:
                assert all(old[k]==v for k,v in raw.items())
                assert old['captures'][old['id']+'_L24']==digest(h)
            pred,scores=read(self.fit,h)
            rec={}
            for d in (DIR if all_dirs else [pred]):
                new=add(h,self.delta[d])
                v=mx.array(new).view(mx.bfloat16).reshape(1,1,-1)
                rec[d]=self.run(self.state,{(24,'residual'):v},[(24,'residual')])
                assert rec[d]['events'][0]['after']==digest(new)
            return dict(action=rec[pred]['action'],pred=pred,scores=scores,raw=raw,shifts=rec,sha256=digest(h))
        return agent.proposal(q,decide_from_messages)
def run():
    check('repair')
    templates()
    clock=time.monotonic()
    with Controller() as controller,Harness() as agent,(O/'repair.jsonl').open('x') as f:
        for i,r in enumerate(lines(O/'test.jsonl'),1):
            result=controller.decide(agent,question(r['grid']),r,True)
            del result['raw']
            write(f,dict(id=r['id'],**result))
            if i%16==0:print('repair',i,round(time.monotonic()-clock,2),flush=True)
def verify():
    check('repair')
    templ=lines(O/'templates.jsonl')
    assert [r['target'] for r in templ]==list(DIR)
    with np.load(O/'templates.npz') as data:
        for r in templ:assert digest(data[r['target']])==r['sha256']
    fitdata=fit()
    delta=offsets()
    with np.load(O/'states.npz') as data:
        for r,s in zip(lines(O/'test.jsonl'),lines(O/'repair.jsonl'),strict=True):
            assert r['id']==s['id']
            h=data[r['id']+'_L24']
            pred,scores=read(fitdata,h)
            assert pred==s['pred'] and digest(h)==s['sha256']
            assert max(abs(s['scores'][d]-scores[d]) for d in DIR)<1e-8
            assert s['agent']['actions']==[s['action']]==[s['shifts'][pred]['action']]
            assert set(s['shifts'])==set(DIR)
            for d,b in s['shifts'].items():
                assert choose(b['logits'])==b['action']
                assert b['events']==[dict(layer=24,site='residual',before=digest(h),after=digest(add(h,delta[d])))]
    print('PASS training split, readout, bit-exact offsets, four downstream actions, dsh choice')
if __name__=='__main__':
    assert sys.argv[1:] in (['run'],['verify'])
    if sys.argv[1]=='run':run()
    verify()
