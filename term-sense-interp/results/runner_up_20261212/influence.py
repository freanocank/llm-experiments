"""Post hoc one-headword deletion diagnostic, independent of the bootstrap."""
from analyze import MODELS,dataset,by_arm,destination,G,report
import json
def main():
    allmodels={}
    for m in MODELS:
        rows,_=dataset(m)
        out={}
        for t in sorted({r['term'] for r in rows}):
            keep=[r for r in rows if r['term']!=t]
            g=by_arm(keep,G)
            d=destination(keep,G)[0]
            out[t]=dict(delta=d['delta'],second=d['second'],third=d['third'],den=d['queries'],
                        recall=g['margin']['recall'],vs_random=g['margin']['recall']-g['random'],
                        vs_single=g['margin']['recall']-g['single']['recall'])
        allmodels[m]=out
        for k in ('delta','recall','vs_random','vs_single'):
            v=[(r[k],t) for t,r in out.items()]
            print(m,k,min(v),max(v))
    report('influence.json',json.dumps(allmodels,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
