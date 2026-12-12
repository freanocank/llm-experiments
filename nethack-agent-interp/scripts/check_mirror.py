"""Re-score the first dsh pilot from displayed cells and raw calls. No inference."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'runs/2026-12-12_qwen35_4b_mirror_01'
DIRECTIONS = {'east':(1,0), 'west':(-1,0), 'north':(0,-1), 'south':(0,1)}

def read(p):
    return json.loads(p.read_bytes())

def lines(p):
    return [json.loads(line) for line in p.read_text(encoding='utf-8').splitlines()]

def check(tokenizer=False):
    m=read(BATCH/'run-manifest.json')
    assert m['status']=='complete'
    for category in ['inputs','outputs']:
        entries=m[category]
        paths={ROOT.parent / x['path'] for x in entries}
        assert len(entries)==len(paths) and paths=={p for p in (BATCH/category).iterdir() if p.is_file()}
        for x in entries:
            p=ROOT.parent / x['path']
            assert p.stat().st_size==x['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256']
    cfg=read(BATCH/'inputs/pilot.json')
    key=read(BATCH/'inputs/directions-key.json')
    assert cfg==read(ROOT/'configs/pilot.json')
    if tokenizer:
        from transformers import AutoTokenizer
        from os import getenv
        location=Path(getenv('LOCAL_MODEL_ROOT',Path.home()/'Models'))/cfg['model']['local_model_root_relative']
        tok=AutoTokenizer.from_pretrained(str(location),local_files_only=True)
    rows=lines(BATCH/'outputs/decisions.jsonl')
    cases=lines(BATCH/'inputs/directions.jsonl')
    assert len(key)==len(rows)==len(cases)==8 and {x['id'] for x in rows}==set(key)
    correct,grids,actions={},{},{}
    tokens=m['generation']['direction_token_ids']
    for case,r in zip(cases,rows,strict=True):
        name=r['id']
        assert name==case['id']
        prompt=r['rendered'].split('<|im_start|>user\n')[1].split('<|im_end|>')[0]
        assert prompt==case['prompt']==r['messages'][1]['content']
        assert len(r['messages'])==2 and r['messages'][0]==rows[0]['messages'][0]
        assert r['rendered'].split('<|im_start|>user')[0]==rows[0]['rendered'].split('<|im_start|>user')[0]
        assert r['rendered'].endswith('<|im_start|>assistant\n<think>\n\n</think>\n\n')
        assert r['tools']==[dict(type='function',function=cfg['tool_schema'])]
        grid=grids[name]=prompt.splitlines()[-5:]
        assert grid[2][2]=='@' and all(len(line)==5 for line in grid)
        expected,=[d for d,(dx,dy) in DIRECTIONS.items() if grid[2+dy][2+dx]=='.']
        assert expected==key[name]['direction']
        action,=re.findall(r'^<tool_call>\n<function=propose_action>\n<parameter=direction>\n([a-z]+)\n</parameter>\n</function>\n</tool_call>$',r['raw'])
        assert action in DIRECTIONS and r['error'] is None and r['action']==action
        assert r['agent']=={'actions':[action],'requested':1,'type':'result'}
        assert r['stop']=='stop' and r['output_ids'][-1] in m['generation']['eos_token_ids']
        if tokenizer:
            assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
            assert tok.decode(r['output_ids'][:-1],skip_special_tokens=False)==r['raw']
            assert all(tok.encode(d,add_special_tokens=False)==[tokens[d]] for d in DIRECTIONS)
        point,=r['direction_tokens']
        index=point['output_index']
        assert index==16 and r['output_ids'][index]==tokens[action]
        assert r['output_ids'][:index]==rows[0]['output_ids'][:index]
        lp=point['ln_p']
        assert set(lp)==DIRECTIONS.keys() and all(math.isfinite(x) for x in lp.values())
        assert lp[action]==max(lp.values())
        correct[name]=action==expected
        actions[name]=action
        print(name,expected,action,'south minus north',lp['south']-lp['north'])
    pairs={}
    for p in 'abcd':
        a,b=[i for i in key if key[i]['pair']==p]
        assert grids[b] in (grids[a][::-1],[s[::-1] for s in grids[a]])
        pairs[p]=correct[a] and correct[b]
    assert len(actions)==8 and sum(correct.values())==5 and sum(pairs.values())==1
    assert read(BATCH/'outputs/screen.json')==dict(n=8,valid=8,correct=correct,pairs=pairs,passed=False,handoffs=0)
    assert cfg['screening']['min_pairs_both_correct']==3
    print('PASS | valid 8/8 | correct 5/8 | pairs 1/4 | handoffs 0 | token roundtrip',tokenizer)

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions must be enabled.')
    ap=argparse.ArgumentParser()
    ap.add_argument('--tokenizer',action='store_true',help='Also check token IDs with the locally installed tokenizer')
    check(ap.parse_args().tokenizer)
