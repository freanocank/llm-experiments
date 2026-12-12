"""Offline audit of every scripted trajectory and policy continuation, with NLE replay."""
from collections import Counter
from itertools import product
import json
import math
import os
from pathlib import Path
import sys

import policy
from routes import ROOT,O,ROUTE_LOCK,LOCKED,engine,digest


def run(tokenizer=False):
    from lock import check
    check()
    doc=json.loads(ROUTE_LOCK.read_bytes())
    assert doc['sha256']=={f:policy.sha(ROOT/f) for f in LOCKED}
    starts={row['id']:row for row in policy.lines(O/'fixtures.jsonl') if row['split']=='test'}
    assert len(starts)==64
    controls=policy.lines(O/'scripted.jsonl')
    records=policy.lines(O/'paths.jsonl')
    assert len(controls)==128 and len(records)==256
    assert {(s['id'],s['first']) for s in records}==set(product(starts,policy.DIR))
    assert {(s['id'],s['strategy']) for s in controls}==set(product(starts,['straight','recover']))
    if tokenizer:
        from transformers import AutoTokenizer
        token=AutoTokenizer.from_pretrained(str(Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/
                                               policy.C['model']['local_model_root_relative']),local_files_only=True)
    calls={}
    for r in policy.lines(O/'continuations.jsonl'):
        key=r['id']
        assert key not in calls
        q=policy.question(r['grid'],'none')
        assert digest(q)==key and r['condition']=='none' and q.endswith('Route hint: unknown')
        assert r['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),dict(role='user',content=q)]
        assert r['rendered'].split('<|im_start|>user\n')[1].split('<|im_end|>')[0]==q
        assert r['rendered'].endswith('<|im_start|>assistant\n<think>\n\n</think>\n\n')
        assert r['tools']==[dict(type='function',function=policy.SCHEMA)]
        assert r['prefix_ids']==policy.PREFIX and len(r['input_ids'])>16
        if tokenizer:
            assert token.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
            assert token.decode([r['top_id']])==r['top']
        assert set(r['logits'])==set(policy.DIR) and all(math.isfinite(v) for v in r['logits'].values())
        action=min(policy.DIR,key=lambda k:(-r['logits'][k],policy.DIR[k]))
        assert r['action']==action and r['agent']==dict(type='result',requested=1,actions=[action])
        if r['top'] in policy.DIR:assert r['top']==action
        calls[key]=r
    refs=Counter()
    by_group={}
    with engine() as replay:
        for s in controls+records:
            row=starts[s['id']]
            assert row['seed']==s['seed'] and row['target']==s['target']
            assert 1<=len(s['actions'])<=5 and s['first']==s['actions'][0]
            strategy=s.get('strategy','policy')
            if strategy=='policy':
                acts=s['actions']
                assert len(s['continuations'])==len(acts)-1
                for i,key in enumerate(s['continuations']):
                    refs[key]+=1
                    assert calls[key]['grid']==s['steps'][i]['grid'] and calls[key]['action']==acts[i+1]
            else:
                acts=[row['goal_dir']]*3 if strategy=='straight' else [row['wrong_dir']]+[row['goal_dir']]*4
                assert s['continuations']==[]
            replayed=replay(s['id'],acts)
            assert replayed['done'] and replayed['reason'] in {'budget','goal','terminal','prompt'}
            for k in ('id','seed','steps','reason','position','target','hash'):
                assert replayed[k]==s[k],(s['id'],s['first'],k)
            assert s['actions']==[x['action'] for x in replayed['steps']]
            assert s['success']==(replayed['position']==row['target'])
            assert s['clean']==(s['success'] and s['reason']=='goal')
            g=by_group.setdefault(strategy,Counter())
            g.update(n=1,success=int(s['success']),clean=int(s['clean']))
            g[s['reason']]+=1
    assert set(refs)==set(calls)
    assert by_group['straight']['clean']==64 and by_group['recover']['success']==61 and by_group['recover']['clean']==59
    print(json.dumps(dict(status='PASS',trajectories=len(controls)+len(records),nle_replayed=True,
                          continuation_references=sum(refs.values()),unique_calls=len(calls),
                          tokenizer=tokenizer,groups=by_group),sort_keys=True))


if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    run('--tokenizer' in sys.argv)
