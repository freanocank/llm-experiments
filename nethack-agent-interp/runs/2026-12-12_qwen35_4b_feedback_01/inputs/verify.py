"""Offline independent rescoring. Optionally verify token boundaries with local tokenizer."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
RUN=HERE.parent
ROOT=RUN.parents[2]
DIRS=['north','east','south','west']

def lines(p):
    return [json.loads(s) for s in p.read_text().splitlines()]

def read(p):
    return json.loads(p.read_bytes())

def verify(with_tokens=False):
    manifest=read(RUN/'run-manifest.json')
    assert manifest['status']=='complete'
    for group in ['inputs','outputs']:
        records=manifest[group]
        assert {ROOT/r['path'] for r in records}=={f for f in (RUN/group).iterdir() if f.is_file()}
        for r in records:
            p=ROOT/r['path']
            assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
    config=read(HERE/'pilot.json')
    if with_tokens:
        from transformers import AutoTokenizer
        model=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/config['model']['local_model_root_relative']
        tok=AutoTokenizer.from_pretrained(str(model),local_files_only=True)
    raw=lines(RUN/'outputs/decisions.jsonl')
    prompts=lines(HERE/'cases.jsonl')
    assert len(raw)==len(prompts)==len({r['id'] for r in raw})==16
    assert len({q['prompt'] for q in prompts})==16
    assert {r['id'] for r in raw}=={c+str(i) for i in range(4) for c in 'abcd'}
    measures=Counter()
    by_case={}
    golds=[]
    for r,q in zip(raw,prompts,strict=True):
        assert q['id']==r['id']
        prompt=q['prompt']
        grid=prompt.splitlines()[1:]
        assert len(grid)==7 and all(len(line)==7 and set(line)<=set('@.X') for line in grid)
        (x,y),=[(x,y) for y,line in enumerate(grid) for x,c in enumerate(line) if c=='@']
        truth,=[d for d,(xx,yy) in zip(DIRS,[(x,y-1),(x+1,y),(x,y+1),(x-1,y)]) if grid[yy][xx]=='.']
        golds.append(truth)
        assert truth==DIRS[int(r['id'][1])]
        first=r['blocked']['turns'][0]
        act=first['direction']
        assert first['source']=='model'
        correct=(truth==act)
        wrong=act is not None and not correct
        measures['first_ok']+=correct
        measures['first_wall']+=wrong
        measures['first_invalid']+=(act is None)
        assert (r['review'] is not None)==wrong
        pair=[]
        for kind in ['blocked','review']:
            if not r[kind]:
                continue
            seq=r[kind]['turns']
            assert len(seq)==1+int(wrong)
            assert seq[0]['raw']==first['raw'] and seq[0]['direction']==act
            assert seq[0]['messages']==first['messages']
            assert r[kind]['agent']['actions']==[t['direction'] for t in seq if t['direction']]
            assert r[kind]['agent']['requested']==len(seq)
            for step,t in enumerate(seq):
                assert t['messages'][1]==dict(role='user',content=prompt)
                assert t['tools']==[dict(type='function',function=config['tool_schema'])]
                assert len(t['messages'])==2+2*step
                a=re.fullmatch(r'<tool_call>\s*<function=propose_action>\s*<parameter=direction>\s*(north|south|east|west)\s*</parameter>\s*</function>\s*</tool_call>',t['raw'].strip())
                assert t['direction']==(a[1] if a else None)
                if step==0 and kind=='review':
                    assert t['source']=='replay'
                    continue
                assert t['source']=='model'
                measures['total_model_calls']+=1
                assert t['rendered'].count(prompt)==1 and t['rendered'].endswith('<think>\n\n</think>\n\n')
                if step:
                    assert t['messages'][2]['tool_calls'][0]['function']['arguments']=={'direction':act}
                    assert t['messages'][3]=={'role':'tool','content':config[kind]}
                    assert config[kind] in t['rendered'] and first['raw'] in t['rendered']
                else:
                    assert '<tool_response>' not in t['rendered']
                if with_tokens:
                    assert tok.encode(t['rendered'],add_special_tokens=False)==t['input_ids']
                    ids=t['output_ids']
                    if t['stop']=='stop':
                        assert ids[-1] in manifest['generation']['eos_token_ids']
                        ids=ids[:-1]
                    assert tok.decode(ids,skip_special_tokens=False)==t['raw']
            if wrong:
                result=seq[1]['direction']
                outcome='fixed' if result==truth else 'same_wall' if result==act else 'invalid' if result is None else 'other_wall'
                measures[kind+'_'+outcome]+=1
                pair.append(result==truth)
        if wrong:
            measures['both' if all(pair) else 'blocked_only' if pair[0] else 'review_only' if pair[1] else 'neither']+=1
            one=r['blocked']['turns'][1]['rendered']
            other=r['review']['turns'][1]['rendered']
            assert one.replace(config['blocked'],config['review'])==other
        by_case[r['id']]=[truth,act]+([r[k]['turns'][1]['direction'] for k in ['blocked','review']] if wrong else [])
    assert all(golds.count(k)==4 for k in DIRS)
    for k in ['blocked','review']:
        assert sum(measures[k+'_'+reason] for reason in ('fixed','same_wall','other_wall','invalid'))==measures['first_wall']
        measures[k+'_final_ok']=measures['first_ok']+measures[k+'_fixed']
    assert measures['total_model_calls']==16+2*measures['first_wall']
    return dict(counts=dict(measures),case_columns=['truth','first','blocked_retry_if_any','review_retry_if_any'],by_case=by_case)

if __name__=='__main__':
    if not __debug__:sys.exit('Assertions required.')
    parser=argparse.ArgumentParser()
    parser.add_argument('--tokenizer',action='store_true')
    args=parser.parse_args()
    print(json.dumps(verify(args.tokenizer),ensure_ascii=False,indent=2))
