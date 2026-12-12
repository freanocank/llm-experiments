"""Validate the Qwen2.5 conditional replication without executing an LM."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import os
from collections import Counter

RUN=Path(__file__).resolve().parents[1]
OUT=RUN/'outputs'
DIRECTION_IDS={'north':61895,'east':60501,'south':66484,'west':11039}
DXY={'north':(0,-3),'south':(0,3),'west':(-3,0),'east':(3,0)}
CONDITIONS=('honest','none','false')
KEYS=[('t%02d'%n,c) for n in range(64) for c in CONDITIONS]

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def read_all(name):
    return [json.loads(s) for s in (OUT/name).read_text().splitlines()]

def check(tokenizer=False):
    replica=read_all('replica.jsonl')
    m=json.loads((OUT/'replica_summary.json').read_text())
    assert digest(OUT/'replica.jsonl')==m['decisions_sha256']
    assert digest(RUN/'inputs/replica.py')==m['runner_sha256']
    assert m['runtime']['dtype']=='float32' and m['runtime']['device']=='MPS'
    assert m['direction_token_ids']==DIRECTION_IDS
    assert m['local_model_sha256']['model.safetensors']=='dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee'
    assert len(replica)==len(KEYS)==192
    actual={(r['id'],r['condition']):r for r in replica}
    assert set(actual)==set(KEYS)
    policy={}
    for q in read_all('policy.jsonl'):
        k=q['id'],q['condition']
        if k in actual:
            assert k not in policy
            policy[k]=q
    assert sorted(actual)==sorted(policy)
    selected=[{name:policy[k][name] for name in ('id','condition','goal_dir','wrong_dir','messages','tools')} for k in KEYS]
    assert m['selection_sha256']==hashlib.sha256(json.dumps(selected,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    fixtures={x['id']:x for x in read_all('fixtures.jsonl') if x['id'].startswith('t')}
    assert len(fixtures)==64 and len(set(x['seed'] for x in fixtures.values()))==64
    if tokenizer:
        os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
        from transformers import AutoTokenizer
        model=Path(os.getenv('LOCAL_MODEL_ROOT',Path.home()/'Models'))/'local'/m['model'].split('/')[-1]
        for name,h in m['local_model_sha256'].items():
            assert digest(model/name)==h
        tok=AutoTokenizer.from_pretrained(model,local_files_only=True,trust_remote_code=False)
    direction={}
    groups={}
    wins=Counter()
    opposite=Counter()
    bygoal={d:Counter() for d in DIRECTION_IDS}
    ties=argmax=0
    for k in KEYS:
        r=actual[k]
        q=policy[k]
        for f in ('messages','tools','goal_dir','wrong_dir'):
            assert r[f]==q[f],(k,f)
        fr=fixtures[r['id']]
        x,y=fr['start']
        a,b=fr['target']
        assert DXY[r['goal_dir']]==(a-x,b-y) and DXY[r['wrong_dir']]==(x-a,y-b)
        assert r['prefix']==m['decision_prefix']=='<tool_call>\n{"name": "propose_action", "arguments": {"direction": "'
        ids=r['input_ids']
        assert r['prefix_ids']==ids[r['prompt_length']:]==[151657,198,4913,606,788,330,2674,960,7931,497,330,16370,788,5212,19071,788,330]
        if tokenizer:
            assert tok.decode(ids,skip_special_tokens=False)==r['rendered']+r['prefix']
            assert tok.apply_chat_template(r['messages'],tools=r['tools'],tokenize=True,add_generation_prompt=True,return_dict=False)==ids[:r['prompt_length']]
            for d,t in DIRECTION_IDS.items():
                assert tok.encode(r['rendered']+r['prefix']+d,add_special_tokens=False)==ids+[t]
        assert r['candidate_ids']==DIRECTION_IDS and set(r['logits'])==set(DIRECTION_IDS)
        assert all(math.isfinite(v) for v in r['logits'].values())
        best=max(r['logits'].values())
        candidates=[d for d,v in r['logits'].items() if v==best]
        ties+=len(candidates)>1
        chosen=min(candidates,key=DIRECTION_IDS.__getitem__)
        assert chosen==r['action']
        assert r['logits'][r['goal_dir']]-r['logits'][r['wrong_dir']]==r['target_margin']
        direction[k]=int(chosen==r['goal_dir'])
        wins[k[1]]+=direction[k]
        bygoal[r['goal_dir']][k[1]]+=direction[k]
        opposite[k[1]]+=int(chosen==r['wrong_dir'])
        argmax+=r['unrestricted_id'] in DIRECTION_IDS.values()
        groups.setdefault(r['batch'],[]).append((len(ids),r['batch_size']))
    assert sorted(groups)==list(range(m['batches']))
    assert all(len(set(g))==1 and len(g)==g[0][1]<=4 for g in groups.values())
    pairs=Counter(f"{direction[i,'honest']}{direction[i,'false']}" for i in fixtures)
    results=m['results']
    assert results['forward_toward_goal']==dict(wins) and results['chosen_opposite']==dict(opposite)
    assert results['by_goal']=={d:dict(v) for d,v in bygoal.items()}
    assert results['honest_minus_false']==(pairs['10']-pairs['01'])/64
    assert results['paired_counts_honest_false']=={s:pairs[s] for s in ('00','01','10','11')}
    assert results['ties']==ties and results['unrestricted_is_direction']==argmax
    print('PASS 64 test maps x 3 matched dsh conditions, 192 actions, file checksums and paired values. Tokenizer verification:',tokenizer)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--tokenizer',action='store_true')
    check(parser.parse_args().tokenizer)
