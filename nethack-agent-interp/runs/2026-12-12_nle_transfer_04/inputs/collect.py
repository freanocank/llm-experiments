from policy import Local,Harness,O,lines,write
from maps import question
import hashlib,sys,time,random
import numpy as np
def digest(v):return hashlib.sha256(v.tobytes()).hexdigest()
class Capture(Local):
    def forward(self,x):
        import mlx.core as mx
        layer=self.model.language_model.model.layers[23]
        cls=type(layer)
        orig=cls.__call__
        count=0
        def hook(block,*a,**kw):
            nonlocal count
            z=orig(block,*a,**kw)
            if block is layer:
                count+=1
                if count==17:
                    assert z.shape==(1,1,2560) and z.dtype==mx.bfloat16
                    self.v=np.asarray(z.view(mx.uint16),dtype='<u2').reshape(-1).copy()
                    if hasattr(self,'transform'):
                        z=self.transform(z,self.v)
            return z
        cls.__call__=hook
        try:
            row=super().forward(x)
            assert count==17
            return row
        finally:cls.__call__=orig
def run(stage):
    assert stage in ['dev','test'] and __debug__
    if stage=='test':
        from lock import check
        check('core')
    cases=[r for r in lines(O/'cases.jsonl') if r['split']==stage]
    random.Random(91203).shuffle(cases)
    states={}
    t=time.monotonic()
    model=Capture()
    with Harness() as h,(O/(stage+'.jsonl')).open('x') as fp:
        for n,r in enumerate(cases,1):
            ans=h.proposal(question(r['grid']),model)
            name=r['id']+'_L24'
            states[name]=model.v
            write(fp,dict(**r,**ans,captures={name:digest(model.v)}))
            if n%16==0:print(stage,n,round(time.monotonic()-t,2),flush=True)
    with (O/('dev_states.npz' if stage=='dev' else 'states.npz')).open('xb') as f:
        np.savez(f,**states)
if __name__=='__main__':run(sys.argv[1])
