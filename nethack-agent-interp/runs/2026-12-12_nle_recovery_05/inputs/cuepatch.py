"""Positive control. Use the original O16 pre-token caches, overwrite one residual."""
from datetime import datetime,timezone
import sys
import numpy as np
from policy import I,O,lines,write,sha
from localize import Replay,bits,fingerprint
from wild_design import load,save
SOURCE=O/'advice.jsonl'
LOCK=O/'cuepatch_lock.json'
DATA=O/'cuepatch_calls.jsonl'
BANK=O/'cuepatch_vectors.npz'
ARMS=('valid','inverted','word')
DEPTH=(12,24,32)
def seal(new=False):
    files=[I/f for f in ('cuepatch_plan.md','cuepatch.py','cuepatch_reproduce.sh','localize.py','policy.py','advice.py','config.json','wild_design.py','intervention.py','arena.py')]
    files += [SOURCE,O/'advice_lock.json',O/'base.jsonl',O/'wild_seeds.json']
    h={f.name:sha(f) for f in files}
    if new:
        assert not any(p.exists() for p in (LOCK,DATA,BANK))
        save(LOCK,dict(utc=datetime.now(timezone.utc).isoformat(),sha256=h))
    assert load(LOCK)['sha256']==h
def sites():
    for a,b in [('valid','inverted'),('inverted','valid')]:
        yield a,a,24
        yield a,'word',24
        for l in DEPTH:yield a,b,l
def margin(z,good):
    return max(z[d] for d in good)-max(v for d,v in z.items() if d not in good) if good else None
def run():
    inputs=lines(SOURCE)
    assert len(inputs)==27 and sum(bool(x['good']) for x in inputs)==26
    bank={}
    with Replay() as m,DATA.open('x') as out:
        for row in inputs:
            i=row['id']; raw=row['answers'];good=row['good']
            states={};donors={};h={}
            for a in ARMS:
                state,saved=m.base(raw[a])
                if a!='word':states[a]=state
                donors[a]={}
                for l in DEPTH:
                    k=f'{i}_{a}_{l}'
                    donors[a][l,'residual']=saved[l,'residual']
                    bank[k]=bits(saved[l,'residual'])
                    h[k]=fingerprint(bank[k])
            patched=[]
            for a,b,l in sites():
                z=m.run(states[a],donors[b],[(l,'residual')])
                if a==b or l==32:assert all(z[t]==raw[b][t] for t in ('action','logits','top_id'))
                assert z['events']==[dict(layer=l,site='residual',before=h[f'{i}_{a}_{l}'],after=h[f'{i}_{b}_{l}'])]
                patched.append(dict(receiver=a,donor=b,depth=l,margin=margin(z['logits'],good),**z))
            write(out,dict(id=i,trigger=row['trigger'],good=good,hashes=h,
                base_margin={a:margin(raw[a]['logits'],good) for a in ARMS},patch=patched))
            print('PASS O16',i,len(bank),flush=True)
    with BANK.open('xb') as fp:np.savez(fp,**bank)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['lock'],['run'])
    seal(sys.argv[1]=='lock')
    if sys.argv[1]=='run':run()
