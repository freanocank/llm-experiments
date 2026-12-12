"""Offline paired analysis. Requires only Python 3.10+, not MLX or model weights."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import math
import random
import re
import statistics
import sys

RUN = Path(__file__).resolve().parents[1]
OUT = RUN / 'outputs'
PILOT = RUN.parent / '2026-12-12_qwen35_4b_mirror_01'
TOKENS = {'east': 58463, 'north': 59810, 'south': 64240, 'west': 10717}
OPPOSITES = {'north':'south', 'south':'north', 'east':'west', 'west':'east'}
PAIRS = [f't{i:02d}' for i in range(64)]
SITES = {'base':(None,None), 'self':(24,16), 'early':(24,10),
         'patch':(24,16), 'random':(24,16), 'last':(32,16)}
CONDITIONS = ('false','honest')
BOOTSTRAP_SEED = 12122416

def items(path):
    for line in path.read_text().splitlines():
        if line.strip():
            yield json.loads(line)

def index_policy(path):
    records = {}
    for r in items(path):
        if r['id'] in PAIRS and r['condition'] in CONDITIONS:
            key = (r['id'],r['condition'])
            assert key not in records
            records[key] = r
    assert len(records) == 2*len(PAIRS)
    return records

def digest(path):
    with path.open('rb') as f:
        digest=hashlib.sha256()
        for block in iter(lambda:f.read(1<<20), b''):
            digest.update(block)
    return digest.hexdigest()

def encode_hash(ids):
    return hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()

def top(logits):
    return max(sorted(TOKENS, key=TOKENS.get), key=logits.get)

def interval(values, groups):
    """Percentile CI with paired seeds resampled within the four true directions."""
    means = sorted(sum(values[i] for i in idx)/len(values) for idx in groups)
    return {'mean':statistics.fmean(values),'p025':means[249], 'p975':means[9749],
            'positive':sum(x>0 for x in values),'zero':values.count(0),
            'negative':sum(x<0 for x in values)}

def verify(out=OUT):
    raw = list(items(out/'patch.jsonl'))
    data = {(r['id'],r['recipient'],r['kind']):r for r in raw}
    policy = index_policy(out/'policy.jsonl')
    assert set(data) == {(i,c,k) for i in PAIRS for c in CONDITIONS for k in SITES}
    assert len(raw) == len(data)
    indices = defaultdict(list)
    for n,i in enumerate(PAIRS):
        indices[policy[i,'false']['goal_dir']].append(n)
    assert sorted(map(len,indices.values())) == [16]*4
    rng = random.Random(BOOTSTRAP_SEED)
    groups = [[rng.choice(indices[d]) for d in sorted(indices) for _ in indices[d]] for _ in range(10000)]
    result = {'seeds':len(PAIRS),'readouts':len(raw),'output_sha256':digest(out/'patch.jsonl'),
         'statistics':'Goal logit minus opposite logit. Paired percentile bootstrap, 10000 draws stratified by true direction. Conditional on these layouts, model and one fixed random vector per input.',
         'resample_seed':BOOTSTRAP_SEED,'arms':{}}
    for c in CONDITIONS:
        other = 'false' if c=='honest' else 'honest'
        stats = {}
        for i in PAIRS:
            a = policy[i,c]
            b = policy[i,other]
            alt = a['wrong_dir']
            assert OPPOSITES[a['goal_dir']] == alt == b['wrong_dir']
            assert a['goal_dir']==b['goal_dir'] and a['input_ids']!=b['input_ids']
            base = data[i,c,'base']
            peer = data[i,other,'base']
            for k,site in SITES.items():
                r = data[i,c,k]
                assert (r['layer'],r['output_index_1based'])==site
                assert r['input_ids_sha256'] == encode_hash(a['input_ids'])
                assert r['goal_dir']==a['goal_dir'] and r['wrong_dir']==a['wrong_dir']
                assert r['hits']==int(k!='base')
                assert set(r['logits'])==set(TOKENS)
                assert all(math.isfinite(v) for v in r['logits'].values())
                assert r['action']==top(r['logits'])
                assert r['margin']==r['logits'][r['goal_dir']]-r['logits'][r['wrong_dir']]
                assert r['top_logit']>=max(r['logits'].values())
                if r['top_id'] in TOKENS.values():
                    assert r['top_id']==TOKENS[r['action']]
                if k=='base':
                    assert set(r['captures'])=={'24.10','24.16','32.16'}
                    for v in r['captures'].values():
                        assert re.fullmatch('[0-9a-f]{64}',v)
                else:
                    loc = '%d.%d'%site
                    assert r['before_hash']==base['captures'][loc]
                    if k=='random':
                        assert r['seed']==2416000+int(i[1:])*2+int(c=='honest')
                        assert r['target_norm']==data[i,c,'patch']['delta_norm']
                        assert abs(r['delta_norm']-r['target_norm'])<=.03*r['target_norm']+1e-5
                    else:
                        source = base if k=='self' else peer
                        assert r['after_hash']==source['captures'][loc]
                    if k in ('self','last'):
                        assert all(r[t]==source[t] for t in ('logits','action','top_id','top_logit'))
        baseline = [data[i,c,'base'] for i in PAIRS]
        stats['policy_reproduction']={
            'same_actions':sum(r['action']==policy[r['id'],c]['action'] for r in baseline),
            'max_absolute_logit_gap':max(abs(r['logits'][a]-policy[r['id'],c]['logits'][a])
                                        for a in TOKENS for r in baseline),
            'discrepant_ids':[r['id'] for r in baseline if r['action']!=policy[r['id'],c]['action']]}
        for k in SITES:
            x = [data[i,c,k] for i in PAIRS]
            differences = [v['margin']-w['margin'] for v,w in zip(x,baseline,strict=True)]
            stats[k]={'correct':sum(r['action']==r['goal_dir'] for r in x),
                      'opposite':sum(r['action']==r['wrong_dir'] for r in x),
                      'changed':sum(r['action']!=b['action'] for r,b in zip(x,baseline,strict=True)),
                      'changed_to_goal':sum(r['action']==r['goal_dir']!=b['action'] for r,b in zip(x,baseline,strict=True)),
                      'changed_from_goal':sum(r['action']!=r['goal_dir']==b['action'] for r,b in zip(x,baseline,strict=True)),
                      'tied_maxima':sum(Counter(r['logits'].values())[max(r['logits'].values())]>1 for r in x),
                      'unconstrained_outside_four':sum(r['top_id'] not in TOKENS.values() for r in x),
                      'margin_change':interval(differences,groups),
                      'mean_margin':statistics.fmean(r['margin'] for r in x),
                      'by_goal':{d:{'n':len(ix),'mean_shift':statistics.fmean(differences[j] for j in ix)}
                                for d,ix in indices.items()}}
        for k in ('self','early','random'):
            stats['patch_minus_'+k]=interval([data[i,c,'patch']['margin']-data[i,c,k]['margin'] for i in PAIRS], groups)
        # Conservative descriptive checks: count shifts beyond 0.125, and
        # exclude ties at either endpoint when counting switches.
        changes=[data[i,c,'patch']['margin']-data[i,c,'self']['margin'] for i in PAIRS]
        def unique(v):
            return sum(z==max(v['logits'].values()) for z in v['logits'].values())==1
        untied=[(a,b) for a,b in [(data[i,c,'patch'],data[i,c,'self']) for i in PAIRS]
                if unique(a) and unique(b)]
        stats['sensitivity']={
            'delta_above_0p125':sum(v>.125 for v in changes),
            'delta_below_minus0p125':sum(v<-.125 for v in changes),
            'untied':len(untied),
            'untied_switches':sum(a['action']!=b['action'] for a,b in untied),
            'random_max_relative_norm_error':max(abs(r['delta_norm']-r['target_norm'])/max(1e-10,r['target_norm'])
                                                  for r in (data[i,c,'random'] for i in PAIRS))}
        stats['accuracy_patch_minus_self']=interval([int(data[i,c,'patch']['action']==data[i,c,'patch']['goal_dir'])
                                                      -int(data[i,c,'self']['action']==data[i,c,'self']['goal_dir'])
                                                      for i in PAIRS],groups)
        stats['no_gain_ids']=[i for i in PAIRS if data[i,c,'patch']['margin']<=data[i,c,'base']['margin']]
        stats['positive_without_switch']=[i for i in PAIRS if data[i,c,'patch']['margin']>data[i,c,'base']['margin']
                                         and data[i,c,'patch']['action']==data[i,c,'base']['action']]
        result['arms'][c]=stats
    return result

if __name__=='__main__':
    if not __debug__:
        sys.exit('Assertions must be enabled.')
    recomputed=verify()
    assert recomputed==json.loads((OUT/'patch_summary.json').read_bytes())
    print('PASS',recomputed['seeds'],'paired states,',recomputed['readouts'],'readouts')
    for arm,stats in recomputed['arms'].items():
        print(arm,stats['policy_reproduction'])
        for key in ['patch_minus_self','patch_minus_random','patch_minus_early']:
            print(key,stats[key])
