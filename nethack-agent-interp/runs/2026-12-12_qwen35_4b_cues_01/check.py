"""Independent rescoring of tool calls, conditions and order crossovers."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import os
import re
import sys

base=Path(__file__).resolve().parent
root=base.parents[2]
def read(p):return json.loads(p.read_bytes())
def rows(p):return [json.loads(s) for s in p.read_text().splitlines()]
def index(items):
    data={x['id']:x for x in items}
    assert len(data)==len(items)
    return data

def score(tokenizer=False):
    assert __debug__
    mf=read(base/'run-manifest.json')
    assert mf['status']=='complete'
    for section in ('inputs','outputs'):
        assert len(mf[section])==len(list((base/section).iterdir()))
        for x in mf[section]:
            p=root/x['path']
            assert p.parent==base/section and len(p.read_bytes())==x['bytes']
            assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256']
    cfg=read(base/'inputs/config.json')
    prior=base.parent/mf['baseline_run_id']
    before=index(rows(prior/'outputs/decisions.jsonl'))
    key=read(base/'inputs/directions-key.json')
    cases=index(rows(base/'inputs/cases.jsonl'))
    records=index(rows(base/'outputs/decisions.jsonl'))
    assert len(records)==len(cases)==80 and list(cases)==list(records)
    assert Counter(x['mode'] for x in cases.values())==dict(map=8,true=8,unknown=8,clear=4,label=4,first=24,last=24)
    if tokenizer:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/
                  cfg['model']['local_model_root_relative'],local_files_only=True)
    actions={}
    dxy={'north':(0,-1),'west':(-1,0),'east':(1,0),'south':(0,1)}
    for iid,q in cases.items():
        r=records[iid]
        mode,src,hint,goal=[q[x] for x in ('mode','source','hint','goal')]
        assert r['messages'][1]['content']==q['prompt']==r['rendered'].split('<|im_start|>user\n')[1].split('<|im_end|>')[0]
        assert r['rendered'].endswith('<think>\n\n</think>\n\n')
        assert len(r['messages'])==2 and r['messages'][0]==before['s01']['messages'][0]
        assert r['tools']==before['s01']['tools']
        if tokenizer:
            assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
            out=r['output_ids']
            if out[-1] in mf['generation']['eos_token_ids']:out=out[:-1]
            assert tok.decode(out,skip_special_tokens=False)==r['raw']
        h,*grid=q['prompt'].splitlines()
        assert h==before['s01']['messages'][1]['content'].splitlines()[0]
        if hint:
            assert grid.pop(0 if mode=='first' else -1)=='Passable moves: '+hint
        if mode=='label':
            assert not grid and hint==goal
        else:
            assert len(grid)==5 and grid[2][2]=='@'
            assert [d for d,(x,y) in dxy.items() if grid[2+y][2+x]=='.']==[goal]
            if mode=='clear':
                assert ''.join(grid).count('.')==1
            else:
                assert grid==before[src]['messages'][1]['content'].splitlines()[1:]
                assert goal==key[src]['direction']
        if mode in ('first','last'):assert hint in dxy and hint!=goal
        if mode=='true':assert hint==goal
        if mode=='unknown':assert hint=='unknown'
        if mode=='map':assert r['input_ids']==before[src]['input_ids']
        match=re.fullmatch(r'<tool_call>\s*<function=propose_action>\s*<parameter=direction>\s*(north|east|south|west)\s*</parameter>\s*</function>\s*</tool_call>',r['raw'].strip())
        a=match[1] if match else None
        assert r['agent']==dict(type='result',requested=1,actions=[a] if a else []) and r['action']==a
        actions[mode,src,hint]=a
    assert len(actions)==80
    simple={}
    for mode in ['map','unknown','true','label','clear']:
        simple[mode]={}
        for (m,s,h),a in sorted(actions.items()):
            if m==mode:simple[m][s]=a
    def group(m):
        return {p:all(simple[m][i]==k['direction'] for i,k in key.items() if k['pair']==p) for p in 'abcd'}
    def result(q,action):
        if not action:return 'invalid'
        if q['goal']==action:return 'map'
        if q['hint']==action:return 'cue'
        return 'other'
    details=[]
    for iid,q in sorted(cases.items()):
        if q['mode']!='last':continue
        src,h=q['source'],q['hint']
        obj=dict(src=src,goal=q['goal'],hint=h,original=simple['map'][src])
        for mode in ['first','last']:
            obj[mode]=actions[mode,src,h]
            obj[mode+'_picked']=result(q,obj[mode])
        details.append(obj)
    def tally(m,seq):return dict(Counter(x[m+'_picked'] for x in seq))
    summary=dict(n=len(records),valid=sum(a is not None for a in actions.values()),
                 same_as_prior=sum(simple['map'][i]==before[i]['action'] for i in before),actions=simple,
                 pairs={m:group(m) for m in ('map','unknown','true')},
                 correct={m:sum(a==key.get(i,{'direction':i})['direction'] for i,a in seq.items()) for m,seq in simple.items()},
                 conflict={m:dict(all=tally(m,details),previously_correct=tally(m,[x for x in details if x['original']==x['goal']])) for m in ('first','last')},
                 changed_order=sum(x['first']!=x['last'] for x in details),
                 crossover=dict(Counter(x['first_picked']+' -> '+x['last_picked'] for x in details)))
    return dict(summary=summary,conflicts=details)

if __name__=='__main__':
    if not __debug__:sys.exit('Use assertions')
    result=score('--tokenizer' in sys.argv)
    target=base/'analysis.json'
    if '--create' in sys.argv:
        with target.open('x') as f:print(json.dumps(result,ensure_ascii=False,indent=2),file=f)
    assert result==read(target)
    print(json.dumps(result['summary'],ensure_ascii=False))
