"""Independent offline reconstruction of Study 10 directions and primary tests.

Run with --vectors after calibration or no arguments after acquisition.
The only runtime dependencies are the standard library and NumPy. No model,
project code or prescored outcomes are used. A seeded permutation recreates
the shuffle control.
"""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
from math import comb, fsum, isfinite
from pathlib import Path
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT.parent / '2026-12-12_nle_decisions_08' / 'outputs'
PRIOR = ROOT.parent / '2026-12-12_nle_confirm_09' / 'outputs'
TEST = ROOT / 'outputs'
STEPS = {'north': (0,-1), 'south': (0,1), 'west': (-1,0), 'east': (1,0)}
TOKEN = {'north': 59810, 'south': 64240, 'east': 58463, 'west': 10717}
OPPOSITE = {'north':'south', 'south':'north', 'east':'west', 'west':'east'}
KEYS = ('oA','oB','sA','sB')
SUITES = ('prior','old','novel')
CUES = ('east','south')


def check(condition, error):
    if not condition:
        raise ValueError(error)


def unique(pairs):
    result = dict(pairs)
    check(len(result)==len(pairs), 'Duplicate key in JSON object')
    return result


def rows(path):
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            yield json.loads(line, object_pairs_hook=unique)


def rooms(directory, prefix):
    tasks = json.loads((directory/'contrast_seeds.json').read_bytes(), object_pairs_hook=unique)['fixtures']
    table = {}
    for t in tasks:
        name = t['id']
        check(name not in table, ('duplicate room', name))
        x,y = t['start']
        check(t['initial']['blstats'][:2] == [x,y], name)
        goal = {}
        for label in 'AB':
            target = t['targets'][label]
            gx,gy = target['goal']
            a, = [d for d,(dx,dy) in STEPS.items() if (gx-x,gy-y)==(2*dx,2*dy)]
            check(a==target['axis'] and set(target['refs'])==set(STEPS), (name,label))
            for d,ref in target['refs'].items():
                px,py = x,y
                check(ref['path'][0]==d and len(ref['path'])==(2 if d==a else 4), (name,d))
                for move,pos in zip(ref['path'],ref['positions'],strict=True):
                    dx,dy = STEPS[move]
                    px,py = px+dx,py+dy
                    check([px,py]==pos, (name,'path mismatch'))
                check((px,py)==(gx,gy), (name,'wrong endpoint'))
            goal[label] = a
        check(goal['A']==t['axis'] and goal['B']==OPPOSITE[t['axis']], name)
        cue = 'east' if STEPS[goal['A']][0]==0 else 'south'
        table[name] = (goal, cue)
    check(set(table)=={f'{prefix}{i:02d}' for i in range(24)}, ('incomplete rooms', prefix))
    counts = Counter((t['axis'],t['first']) for t in tasks)
    check(counts==Counter({k:3 for k in product(STEPS, ('target','legend'))}), 'unbalanced rooms')
    return table


def decode(v):
    """Unpack each BF16 into the upper two bytes of a little-endian float."""
    check(v.dtype==np.dtype('<u2') and v.ndim==1, 'Expected native BF16 bit pattern')
    words = np.zeros((v.size,2),dtype='<u2')
    words[:,1] = v
    values = words.view('<f4').ravel().astype(np.float64)
    check(np.isfinite(values).all(), 'nonfinite activation')
    return values


def calibration():
    archived = {
        'contrast_seeds.json':'d9615f100eeaa90dbdcbf39a5ed524d42592c982755eeb1a573b8971f5a0d07e',
        'transfer_vectors.npz':'03f6da4d4a0dedfdc86efa988c2f5665e49629987bf34eed870cdb9a01b8040a'
    }
    for filename, expected in archived.items():
        check(sha256((TRAIN/filename).read_bytes()).hexdigest()==expected, filename)
    groups = rooms(TRAIN, 'm')
    sums = {f'{cue}_{part}':[] for cue,part in product(CUES, ('r24','h12','h16'))}
    with np.load(TRAIN/'transfer_vectors.npz',allow_pickle=False) as f:
        check(len(f.files)==len(set(f.files))==288, 'count of training vectors')
        for room,(_,cue) in groups.items():
            for label in 'AB':
                name = room+'_'+label+'_'
                res = decode(f[name+'equal_24_residual']) - decode(f[name+'base_24_residual'])
                heads = decode(f[name+'equal_20_heads']) - decode(f[name+'base_20_heads'])
                check(res.shape==(2560,) and heads.shape==(4096,), name)
                sums[cue+'_r24'].append(res)
                for head in (12,16):
                    sums[cue+'_h'+str(head)].append(heads.reshape(16,256)[head-1])
    check(all(len(group)==24 for group in sums.values()), 'unbalanced calibration')
    return {k:np.asarray([fsum(column)/24 for column in zip(*v,strict=True)],dtype='<f8')
            for k,v in sums.items()}


def verify_vectors():
    expected = calibration()
    with np.load(TEST/'deltas.npz',allow_pickle=False) as f:
        check(len(f.files)==6 and set(f.files)==set(expected), 'calibration names')
        for name,val in expected.items():
            got = f[name]
            check(got.dtype==np.dtype('<f8') and got.shape==val.shape, name)
            check(np.array_equal(got,val), ('calibration mismatch',name))
    return expected


def direction(record):
    v = record['logits']
    check(set(v)==set(STEPS) and all(type(a) in (float,int) and isfinite(a) for a in v.values()), 'bad logits')
    choice = min(STEPS,key=lambda d:(-v[d],TOKEN[d]))
    check(choice==record['action'], ('decision mismatch',record['action'],choice))
    return choice


def exact_sign(samples):
    check(len(samples)==24,'expected 24 paired room differences')
    p = sum(x>0 for x in samples)
    n = sum(x<0 for x in samples)
    # Count assignments from the lower tail with at most n negative rooms.
    probability = Fraction(sum(comb(p+n,j) for j in range(n+1)),2**(n+p))
    return dict(positive=p,negative=n,zero=24-p-n,mean=fsum(samples)/24,p=float(probability))


def score(new, prior, observations):
    check(sha256((PRIOR/'swap.jsonl').read_bytes()).hexdigest() ==
          '26ff25204c1c1d97a9ffbde72008fa40e03dcd3a89de83bcb6be5eff216048d3', 'archived receipts')
    old = {r['id']: r for r in rows(PRIOR/'swap.jsonl')}
    suites = {'prior':prior, 'old':new, 'novel':new}
    pending = {(s,r,k) for s in SUITES for r in suites[s] for k in KEYS}
    counts = {s:{} for s in SUITES}
    paired = {name:[[],[]] for name in new}
    arms = None
    for row in observations:
        s,room,k = row['suite'],row['id'],row['key']
        check((s,room,k) in pending, ('unexpected observation',s,room,k))
        pending.remove((s,room,k))
        labels,cue = suites[s][room]
        goal = labels['A' if k in ('oA','sB') else 'B']
        check((cue,goal)==(row['cue'],row['goal']), (s,room,k, 'goal or cue'))
        if s=='prior':
            check(row['base']['logits']==old[room][k]['logits'], ('prior replay mismatch',room,k))
        check('base' not in row['patches'], 'duplicate base')
        records = {'base':row['base'], **row['patches']}
        if arms is None:
            arms = set(records)
            check({'base','h12','match16','r24','shuffle'} <= arms, 'missing primary arms')
        check(set(records)==arms, ('inconsistent arms',s,room,k))
        value = {}
        gap = {}
        for name,r in records.items():
            a = direction(r)
            count = counts[s].setdefault(name,dict(correct=0,opposite=0,cue=0))
            count['correct'] += int(a==goal)
            count['opposite'] += int(a==OPPOSITE[goal])
            count['cue'] += int(a==cue)
            value[name] = int(a==goal)-int(a==OPPOSITE[goal])
            z = r['logits']
            gap[name] = min(z[cue]-z[d] for d in z if d!=cue)
        if s!='prior':
            paired[room][0].append(value['r24']-value['shuffle'])
            paired[room][1].append(gap['match16']-gap['h12'])
    check(not pending, ('missing observations',len(pending)))
    check(all(len(group)==8 for groups in paired.values() for group in groups),'incomplete pair')
    tests = [exact_sign([fsum(groups[i])/8 for groups in paired.values()]) for i in range(2)]
    lo,hi = sorted(tests,key=lambda x:x['p'])
    lo['holm'] = min(1.,2*lo['p'])
    hi['holm'] = max(lo['holm'],hi['p'])
    return dict(tests=tests,counts=counts)


def encode(values):
    """Round once to float32 then nearest-even BF16 by explicit remainder tests."""
    raw = np.asarray(values,dtype='<f4')
    check(np.isfinite(raw).all(), 'nonfinite activation')
    hi,lo = np.divmod(raw.view('<u4'), 65536)
    round_up = (lo > 32768) | ((lo == 32768) & (hi % 2 == 1))
    return (hi + round_up).astype('<u2')


def shifts(delta, cue):
    v = delta[cue+'_r24']
    r = delta[('east' if cue=='south' else 'south')+'_r24']
    h = delta[cue+'_h12']
    control = delta[cue+'_h16']
    scale = np.linalg.norm(h)/np.linalg.norm(control)
    # Permuting the index vector gives the same ordering as the original values.
    idx = np.random.default_rng(121210).permutation(len(v))
    return dict(identity=('r24',None), r24=('r24',v), shuffle=('r24',v[idx]),
                reverse=('r24',-v), pooled=('r24',(v+r)/2), other=('r24',r),
                h12=('h12',h), h16=('h16',control), match16=('h16',control*scale))


def check_events(bank, delta, observations):
    offsets = {cue:shifts(delta,cue) for cue in CUES}
    expected = set()
    for row in observations:
        uid = '_'.join(row[k] for k in ('suite','id','key'))
        sites = {}
        for part,length in (('r24',2560),('h12',256),('h16',256)):
            name = uid+'_'+part
            expected.add(name)
            bits = bank[name]
            check(bits.shape==(length,), ('activation shape', name))
            sites[part] = (bits,decode(bits))
        for arm,(part,shift) in offsets[row['cue']].items():
            z = row['patches'][arm]
            if arm=='identity':
                check(z['logits']==row['base']['logits'], ('no-op mismatch',uid))
            bits,values = sites[part]
            shifted = bits if shift is None else encode(values + shift)
            event, = z['events']
            loc = (24,'residual') if part=='r24' else (20,part)
            check((event['layer'],event['site'])==loc, ('site',uid,arm))
            check(sha256(bits.tobytes()).hexdigest()==event['before'], ('pre hash',uid,arm))
            check(sha256(shifted.tobytes()).hexdigest()==event['after'], ('post hash',uid,arm))
    check(len(bank.files)==len(expected)==864 and set(bank.files)==expected, 'activation inventory')


def compute():
    delta = verify_vectors()
    observations = list(rows(TEST/'interventions.jsonl'))
    result = score(rooms(TEST,'w'), rooms(PRIOR,'v'), observations)
    with np.load(TEST/'base_vectors.npz',allow_pickle=False) as bank:
        check_events(bank,delta,observations)
    return result


if __name__=='__main__':
    if sys.argv[1:]==['--vectors']:
        print('PASS six independently reconstructed O16 vectors',
              {k:float(np.linalg.norm(v)) for k,v in verify_vectors().items()})
    elif not sys.argv[1:]:
        print(json.dumps(compute(),ensure_ascii=False,indent=2,allow_nan=False))
    else:
        raise SystemExit('usage: python3 -B inputs/independent.py [--vectors]')
