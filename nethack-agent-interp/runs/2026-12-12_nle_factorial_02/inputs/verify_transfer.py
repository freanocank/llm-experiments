"""Replay the intervention ledger and raw BF16 vector hashes offline (NumPy only).

One output per id/goal/kind. All margins use the recipient's goal minus the
opposing direction, including same-goal and random interventions.
"""
from pathlib import Path
import hashlib
import json
import math
import sys
import numpy as np

OUT = Path(__file__).resolve().parents[1] / 'outputs'
CONFIG = json.loads((OUT.parent/'inputs/config.json').read_bytes())
PREFIX = CONFIG['prefix_ids']
GOALS = ('north','east','south','west')
IDS = tuple(f't{i:02d}' for i in range(48))
OPP = dict(north='south',south='north',east='west',west='east')
TOKENS = CONFIG['direction_ids']
SITES = {'base':(None,None), 'self':(24,16), 'patch':(24,16), 'early':(24,10),
         'last':(32,16), 'random0':(24,16), 'random1':(24,16), 'random2':(24,16),
         'same':(24,16)}
POINTS = ((24,10),(24,16),(32,16))
assert len(PREFIX)==16 and PREFIX[9]==PREFIX[15]==198 and set(TOKENS)==set(GOALS)

def key(i,g,site):
    return f'{i}_{g}_L{site[0]}_O{site[1]}'

def prompt_hash(ids):
    return hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()

def vector_hash(bits):
    assert bits.shape==(2560,) and bits.dtype==np.dtype('<u2')
    return hashlib.sha256(bits.tobytes()).hexdigest()

def unpack(bits):
    return (bits.astype('<u4')<<16).view('<f4').astype(np.float64)

def norm(v):
    return math.sqrt(float(np.sum(v*v,dtype=np.float64)))

def distance(a,b):
    return norm(unpack(a)-unpack(b))

def noise(i,g,k,receiver,target):
    # Gaussian direction, exact norm match in double precision, then one
    # float32 conversion and BF16 round-to-nearest-even for model injection.
    seed=24162000+12*int(i[1:])+3*GOALS.index(g)+k
    z=np.random.Generator(np.random.PCG64(seed)).standard_normal(2560)
    u=(unpack(receiver)+z*(target/norm(z))).astype('<f4').view('<u4')
    bits=((u+0x7fff+((u>>16)&1))>>16).astype('<u2')
    return seed,bits

def source(i,g,kind,ids):
    if kind=='self':
        return i,g
    if kind=='same':
        return ids[(ids.index(i)+1)%len(ids)],g
    return i,OPP[g]

def load_rows(path,fields):
    data={}
    for line in path.read_text().splitlines():
        r=json.loads(line)
        k=tuple(r[x] for x in fields)
        assert k not in data,k
        data[k]=r
    return data

def load_neutral(out=OUT,ids=IDS):
    rows=load_rows(out/'neutral.jsonl',('id','goal'))
    assert set(rows)=={(i,g) for i in ids for g in GOALS}
    for i in ids:
        assert len({tuple(rows[i,g]['input_ids']) for g in GOALS})==4
        for g in GOALS:
            assert rows[i,g]['prefix_ids']==PREFIX
            if ids==IDS:
                # Full dsh inputs must match in length and differ only at
                # the two moved marker tokens, under the same neutral hint.
                assert rows[i,g]['messages'][-1]['content'].endswith('\nRoute hint: unknown')
                a=rows[i,g]['input_ids']
                for h in GOALS:
                    b=rows[i,h]['input_ids']
                    assert sum(x!=y for x,y in zip(a,b,strict=True))==2*int(g!=h)
    return rows

def verify(out=OUT,ids=IDS):
    neutral=load_neutral(out,ids)
    ledger=load_rows(out/'transfer.jsonl',('id','goal','kind'))
    assert set(ledger)=={(i,g,k) for i in ids for g in GOALS for k in SITES}
    with np.load(out/'vectors.npz',allow_pickle=False) as f:
        vectors={k:f[k] for k in f.files}
        assert len(vectors)==len(f.files)
    assert set(vectors)=={key(i,g,site) for i in ids for g in GOALS for site in POINTS}
    hashes={k:vector_hash(v) for k,v in vectors.items()}
    assert all(np.isfinite(unpack(v)).all() for v in vectors.values())
    reproduced=0
    errors=[]
    zero_norm=0
    fields=('logits','top_id','top','action')
    for (i,g),r in neutral.items():
        base=ledger[i,g,'base']
        assert all(base[t]==r[t] for t in fields),(i,g,'baseline mismatch',base['logits'],r['logits'])
        reproduced+=1
        assert base['captures']=={key(i,g,s):hashes[key(i,g,s)] for s in POINTS}
        for kind,site in SITES.items():
            row=ledger[i,g,kind]
            assert (row['layer'],row['output_index_1based'])==site
            assert row['hits']==int(kind!='base') and row['opp']==OPP[g]
            assert row['prompt_length']==len(r['input_ids'])
            assert row['input_ids_sha256']==prompt_hash(r['input_ids'])
            z=row['logits']
            assert set(z)==set(TOKENS) and all(math.isfinite(t) for t in z.values())
            assert row['action']==max(sorted(TOKENS,key=TOKENS.get),key=z.get)
            assert row['margin']==z[g]-z[OPP[g]]
            assert math.isfinite(row['top_logit']) and row['top_logit']>=max(z.values())
            if row['top_id'] in TOKENS.values():
                assert row['top_id']==TOKENS[row['action']] and row['top_logit']==max(z.values())
            if kind=='base':
                continue
            recv=key(i,g,site)
            give=key(*source(i,g,kind,ids),site)
            assert row['before_hash']==hashes[recv] and row['receiver_key']==recv
            receiver=vectors[recv]
            vector=vectors[give]
            if kind.startswith('random'):
                assert row['norm_reference_key']==give
                target=distance(receiver,vector)
                assert target==row['target_norm']==ledger[i,g,'patch']['delta_norm']
                seed,vector=noise(i,g,int(kind[-1]),receiver,target)
                assert seed==row['seed']
                if target==0:
                    zero_norm+=1
                    assert row['delta_norm']==0
                else:
                    errors.append(abs(row['delta_norm']/target-1))
            else:
                assert row['donor_key']==give
            assert row['after_hash']==vector_hash(vector)
            assert row['delta_norm']==distance(receiver,vector)
            if kind in ('self','last'):
                ref=ledger[i,g if kind=='self' else OPP[g],'base']
                assert all(row[t]==ref[t] for t in fields+('top_logit',)),(i,g,kind)
    summary=dict(maps=len(ids),baselines_reproduced=reproduced,max_absolute_logit_gap=0,
                 vectors=len(vectors),readouts=len(ledger),random_zero_target=zero_norm,
                 max_relative_random_norm_error=max(errors,default=0.0),
                 sha256={p:hashlib.sha256((out/p).read_bytes()).hexdigest()
                         for p in ('neutral.jsonl','vectors.npz','transfer.jsonl')},
                 by_kind={})
    for kind in SITES:
        group=[ledger[i,g,kind] for i in ids for g in GOALS]
        summary['by_kind'][kind]=dict(
            goal_choices=sum(r['action']==r['goal'] for r in group),
            opposite_choices=sum(r['action']==r['opp'] for r in group),
            unrestricted_outside_four=sum(r['top_id'] not in TOKENS.values() for r in group),
            tied_maxima=sum(list(r['logits'].values()).count(max(r['logits'].values()))>1 for r in group),
            mean_margin=sum(r['margin'] for r in group)/len(group))
    return summary

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=1:
        sys.exit('Run without arguments and without -O.')
    result=verify()
    assert result==json.loads((OUT/'transfer_summary.json').read_bytes())
    print('PASS',json.dumps(result,sort_keys=True))
