"""Offline reconstruction of Study 12. No imports from the experiment code.

The score-only choice function receives neither the map nor candidate labels.
Geometry only enters receipt validation and correctness scoring.
"""
from collections import Counter
from fractions import Fraction
from itertools import product
from math import comb, isfinite
from pathlib import Path
import json

OUT = Path(__file__).resolve().parents[1]/'outputs'
STEP = dict(north=(0,-1),east=(1,0),south=(0,1),west=(-1,0))
TOKEN = dict(north=59810,east=58463,south=64240,west=10717)
PREFIX = [248058,198,27,1628,28,2587,930,7681,29,198,27,15704,28,18498,29,198]
LEGEND = dict(north='向北 y 减少。',east='向东 x 增加。',south='向南 y 增加。',
              west='向西 x 减少。',neutral='本局游戏开始。')
IDS = tuple(f'u{i:02d}' for i in range(24))
KEYS = ('oA','oB','sA','sB')


def require(value, *what):
    if not value:
        raise ValueError(what)


def unique(items):
    obj = dict(items)
    require(len(obj)==len(items),'duplicate JSON key')
    return obj


def choose(scores):
    require(set(scores)==set(STEP) and all(type(v) in (int,float) and isfinite(v) for v in scores.values()),
            'not four finite scores')
    return min(STEP,key=lambda d:(-scores[d],TOKEN[d]))


def geometry(tasks):
    require(sorted(r['id'] for r in tasks)==list(IDS),'room inventory')
    require(Counter((t['axis'],t['first']) for t in tasks)==
            Counter({k:3 for k in product(STEP,('target','legend'))}),'missing stratum')
    goals = {}
    for t in tasks:
        uid = t['id']
        x,y = t['start']
        require(t['initial']['blstats'][:2]==[x,y],uid,'start')
        dx,dy = STEP[t['axis']]
        for label,unit in [('A',(dx,dy)),('B',(-dy,dx))]:
            u,v = unit
            obj = t['targets'][label]
            require(obj['goal']==[x+2*u,y+2*v] and STEP[obj['axis']]==unit,uid,label,'location')
            require(set(obj['refs'])==set(STEP),uid,label,'missing route')
            for first,ref in obj['refs'].items():
                require(ref['path'][0]==first and len(ref['path'])==(2 if STEP[first]==unit else 4),
                        uid,label,'nonunique first step')
                px,py = x,y
                for d,pos in zip(ref['path'],ref['positions'],strict=True):
                    vx,vy = STEP[d]
                    px,py = px+vx,py+vy
                    require([px,py]==pos,uid,label,'reference path')
                require([px,py]==obj['goal'],uid,label,'endpoint')
        for order in 'os':
            board = t['initial']['screen']
            def symbol(i,j):
                if not (0<=i<79 and 0<=j<21):
                    return '?'
                return board[j][i].replace(' ','?')
            grid = [[symbol(i,j) for i in range(x-4,x+5)] for j in range(y-4,y+5)]
            require(grid[4][4]=='@',uid,'player')
            for letter,target in zip('CD','AB' if order=='o' else 'BA',strict=True):
                a,b = t['targets'][target]['goal']
                require(grid[b-y+4][a-x+4]=='.',uid,'target visibility')
                grid[b-y+4][a-x+4] = letter
            for suffix,letter in zip('AB','CD',strict=True):
                direction, = [d for d,(u,v) in STEP.items() if grid[4+2*v][4+2*u]==letter]
                goals[uid,order+suffix] = (direction,letter,grid,t['first'])
    return goals


def validate(row, expected):
    uid,k,arm = row['id'],row['key'],row['arm']
    d,letter,grid,order = expected
    require(row['goal']==d,uid,k,'wrong goal')
    rec = row['receipt']
    prompt = rec['messages'][-1]['content']
    require(rec['messages'][-1]['role']=='user' and prompt in rec['rendered'],uid,k,'message')
    rows = [line.split() for line in prompt.splitlines() if len(line.split())==9 and
            all(len(c)==1 for c in line.split())]
    require(rows==grid,uid,k,'map mismatch')
    target = '目的地为 '+letter+'。'
    rule = target+LEGEND[arm] if order=='target' else LEGEND[arm]+target
    require(rule in prompt and prompt.count('目的地为 ')==1,uid,k,arm,'rule')
    require(rec['prefix_ids']==PREFIX,uid,k,arm,'direction position')
    action = choose(rec['logits'])
    require(rec['action']==action and rec['agent']==dict(type='result',requested=1,actions=[action]),
            uid,k,arm,'action or harness')
    return rec


def paired(a,b):
    # Same map and same legend. The literal destination and one token must differ.
    left,right = a['rendered'],b['rendered']
    require(left.replace('目的地为 C。','目的地为 D。')==right,'unpaired text')
    changes = [(x,y) for x,y in zip(a['input_ids'],b['input_ids'],strict=True) if x!=y]
    require(len(changes)==1,'unpaired token edits')
    return changes[0]


def exact(differences):
    require(len(differences)==24,'room-level test')
    w = sum(v>0 for v in differences)
    l = sum(v<0 for v in differences)
    m = w+l
    p = Fraction(sum(comb(m,j) for j in range(l+1)),2**m)
    return dict(positive=w,negative=l,zero=24-m,mean=sum(differences)/24,p=float(p))


def audit(tasks, rows):
    goals = geometry(tasks)
    unseen = set(product(IDS,KEYS,LEGEND))
    calls = {}
    for row in rows:
        key = (row['id'],row['key'],row['arm'])
        require(key in unseen,key,'duplicate or unknown request')
        unseen.remove(key)
        calls[key] = validate(row,goals[key[:2]])
    require(not unseen,'missing requests',len(unseen))
    require(len({c['rendered'] for c in calls.values()})==480,'repeated prompts')
    require(len({paired(calls[i,o+'A',name],calls[i,o+'B',name])
                 for i,o,name in product(IDS,'os',LEGEND)})==1,'inconsistent target-token identities')
    # Decode each pair before reading the gold directions. Subtract over all four
    # logit coordinates, including both directions without a map label.
    counts = dict(raw=0,delta=0,neutral=0)
    diffs = [[],[]]
    for i in IDS:
        raw = delta = neutral = 0
        for order,arm in product('os',LEGEND):
            u,v = [calls[i,order+label,arm]['logits'] for label in 'AB']
            for suffix,a,b in [('A',u,v),('B',v,u)]:
                chosen = choose(a)
                subtracted = choose({d:a[d]-b[d] for d in STEP})
                wanted = goals[i,order+suffix][0]
                if arm=='neutral':
                    neutral += int(chosen==wanted)
                else:
                    raw += int(chosen==wanted)
                    delta += int(subtracted==wanted)
        counts['raw'] += raw
        counts['delta'] += delta
        counts['neutral'] += neutral
        diffs[0].append(delta-raw)
        diffs[1].append(delta-4*neutral)
    tests = list(map(exact,diffs))
    smaller,larger = sorted(tests,key=lambda t:t['p'])
    smaller['holm'] = min(1.,2*smaller['p'])
    larger['holm'] = max(smaller['holm'],larger['p'])
    return dict(tests=tests,counts=counts)


def compute():
    tasks = json.loads((OUT/'contrast_seeds.json').read_bytes(),object_pairs_hook=unique)['fixtures']
    with (OUT/'calls.jsonl').open(encoding='utf8') as f:
        return audit(tasks,(json.loads(row,object_pairs_hook=unique) for row in f))


if __name__=='__main__':
    print(json.dumps(compute(),allow_nan=False,ensure_ascii=False,indent=2))
