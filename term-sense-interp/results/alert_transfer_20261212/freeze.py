"""Freeze the training source, fixed weights, study design and all prompt IDs before inference."""
from materials import *
from forecast import fit
import numpy as np
if __name__=='__main__':
    assert not (B/'design_lock.json').exists() and not list(B.glob('*_run*'))
    cases,packs,inputs=get_design()
    assert all(r['distinct'] for rs in inputs.values() for r in rs)
    assert all(len(rs)==1920 for rs in inputs.values())
    pilot=obj(PILOT/'run-manifest.json')
    assert info(PILOT/'outcomes.csv') in pilot['outputs']
    lines(B/'sentences.jsonl',cases)
    put(B/'packs.json',packs)
    put(B/'coefficients.json',fit())
    for m in MODELS:lines(B/(m+'_inputs.jsonl'),inputs[m])
    paths=[B/n for n in ('protocol.md','materials.py','run.py','forecast.py','freeze.py','example_pool.txt','ui.txt','rpg.txt','play.txt','sentences.jsonl','packs.json','coefficients.json','qwen_inputs.jsonl','yi_inputs.jsonl')]
    paths+=[FIRST/n for n in ('design.py','qwen_inputs.jsonl','sentences.jsonl')]+[PILOT/'run-manifest.json',PILOT/'outcomes.csv',OLD]
    put(B/'design_lock.json',dict(utc=now(),files=[info(p) for p in paths],numpy=np.__version__,
         git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),dirty=True))
    print('Locked',len(paths),'files and',sum(map(len,inputs.values())),'input sequences')
