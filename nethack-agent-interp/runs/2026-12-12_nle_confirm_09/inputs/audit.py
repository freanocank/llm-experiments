"""Independent receipt audit. Run from the trial directory with python3 -B inputs/audit.py.
The fixed template hashes and vocabulary below come from round 08. No model or engine replay.
"""
import hashlib
import json
import math
import re
from collections import Counter
from fractions import Fraction
from itertools import permutations
from pathlib import Path

STEP = {'north': (0,-1), 'east': (1,0), 'south': (0,1), 'west': (-1,0)}
TOKEN = dict(zip(STEP, (59810,58463,64240,10717)))
ARMS = ('base','same','equal','edit','drop')
KEYS = {l+'_'+a for l in 'AB' for a in ARMS}
PREFIX = [248058,198,27,1628,28,2587,930,7681,29,198,27,15704,28,18498,29,198]
GLYPH = dict(zip('?.|-+@AB', (907,641,735,471,478,554,357,417)))
SCHEMA = {'type':'function','function':{'name':'propose_action','description':'记录拟选的一个方向，不执行游戏动作。',
          'parameters':{'type':'object','properties':{'direction':{'type':'string','enum':list(STEP)}},
                        'required':['direction'],'additionalProperties':False}}}

def require(ok, where):
    if not ok:
        raise ValueError(where)

def unique(pairs):
    require(len(dict(pairs)) == len(pairs), 'duplicate JSON key')
    return dict(pairs)

def digest(s):
    return hashlib.sha256(s.encode('utf8')).hexdigest()

def geometry(t):
    room = t['id']
    x,y = t['start']
    screen = t['initial']['screen']
    require(len(screen)==21 and all(len(line)==79 for line in screen), room)
    require(t['initial']['blstats'][:2]==[x,y] and screen[y][x]=='@', room)
    def cell(i,j):
        return screen[j][i].replace(' ','?') if 0<=i<79 and 0<=j<21 else '?'
    grid = [[cell(i,j) for i in range(x-4,x+5)] for j in range(y-4,y+5)]
    correct = {}
    for l in 'AB':
        g = t['targets'][l]
        u,v = g['goal']
        d, = [a for a,(dx,dy) in STEP.items() if (u-x,v-y)==(2*dx,2*dy)]
        correct[l] = d
        require(d==g['axis'] and cell(u,v)=='.' and set(g['refs'])==set(STEP), room+l)
        grid[v-y+4][u-x+4] = l
        for start,route in g['refs'].items():
            path = route['path']
            require(len(path)==len(route['hashes'])==len(route['positions'])==(2 if start==d else 4)
                    and path[0]==start and all(re.fullmatch('[a-f0-9]{64}',h) for h in route['hashes']), room+l+start)
            i,j = x,y
            for a,p in zip(path,route['positions']):
                dx,dy = STEP[a]
                i,j = i+dx,j+dy
                require([i,j]==p and cell(i,j) in '.@', room+l+start)
            require((i,j)==(u,v),room+l+start)
    require(t['axis']==correct['A'] and all(i==-j for i,j in zip(STEP[correct['A']],STEP[correct['B']])),room)
    return grid,correct

def receipt(t,grid,k,z):
    tag = t['id']+' '+k
    l,a = k.split('_')
    ns = STEP[t['axis']][0]==0
    axis = 'x' if ns else 'y'
    direction = ('东西' if ns else '南北')[int(a!='base')]
    verb = '减少' if a=='same' else '增加'
    clause = {'drop':'','equal':'地点用字母标记。'}.get(a,f'向{direction} {axis} {verb}。')
    part = {'drop':[], 'equal':[100560,95826,110039,110127,1710]}.get(a,
        [dict(东=117776,西=123399,南=121111,北=122900)[direction],830 if ns else 374,220,98837 if a=='same' else 97789,1710])
    target = f'本轮目标是 {l}。'
    ids = [121977,116096,GLYPH[l],1710]
    if t['first']=='legend':
        target,ids = clause+target,part+ids
    else:
        target,ids = target+clause,ids+part
    q = '\n'.join(['NetHack 导航。上北下南，左西右东。',target,'@ 是你。A 和 B 是两个不同的地点，. 是地板，- 和 | 是墙，? 是未知。',
                   *(' '.join(row) for row in grid),'剩余两步，只能上下左右移动一格。请沿最短路线走向本轮目标。只调用一次 propose_action，提交下一步。'])
    require(z['messages']==[{'role':'system','content':'你是一个游戏助手。请按用户要求选择下一步。'},{'role':'user','content':q}]
            and z['tools']==[SCHEMA],tag+' prompt')
    s = z['rendered']
    require('<|im_start|>user\n'+q+'<|im_end|>' in s and digest(s.replace(q,''))=='ed6c6928f823e70f1dbe217d9372f6bb908e77896cfe7b5dbc57f89c25210f07',tag+' render')
    arr = z['input_ids']
    end = 314+len(ids)
    m = end+33
    cells = [i for row in grid for i in [ord(row[0])-33,*[GLYPH[c] for c in row[1:]],198]]
    require(len(arr)==472+len(ids) and arr[314:end]==ids and arr[m:m+90]==cells and z['prefix_ids']==PREFIX,tag+' variable tokens')
    require(digest(json.dumps(arr[:314]+arr[end:m]+arr[m+90:]))=='4ed5995a1348784142fd92fc50e9bf95bcbd523c9e821a3701c6f0561e5884ff',tag+' fixed tokens')
    scores = z['logits']
    require(set(scores)==set(STEP) and all(math.isfinite(v) for v in scores.values()),tag+' scores')
    winners = sorted((d for d in STEP if scores[d]==max(scores.values())),key=TOKEN.get)
    d = winners[0]
    require(z['action']==z['top']==d and z['top_id']==TOKEN[d] and z['agent']=={'type':'result','requested':1,'actions':[d]},tag+' proposal')
    return winners

def metrics(correct,winners,order):
    choice = {k:min(v,key=order.index) for k,v in winners.items()}
    pair = {a:tuple(choice[l+'_'+a] for l in 'AB') for a in ARMS}
    ok = {a:sum(d==correct[l] for l,d in zip('AB',p)) for a,p in pair.items()}
    changes = {a:sum(x!=y for x,y in zip(pair['base'],p)) for a,p in pair.items()}
    targets = sum(pair[a][0]!=pair[a][1] for a in ('base','same'))
    return dict(actions={a:''.join(x[0].upper() for x in p) for a,p in pair.items()},correct=ok,
                switches=changes,target_switch=targets,delta=[changes['same']-targets,ok['equal']-ok['base']])

def tests(samples):
    results = []
    for ds in samples:
        pos,neg = sum(x>0 for x in ds),sum(x<0 for x in ds)
        n = pos+neg
        p = Fraction(sum(math.comb(n,j) for j in range(pos,n+1)),2**n)
        results.append(dict(positive=pos,negative=neg,zero=len(ds)-n,sum_delta=sum(ds),p=float(p)))
    lo,hi = sorted(results,key=lambda r:r['p'])
    lo['holm'] = min(1,2*lo['p'])
    hi['holm'] = max(lo['holm'],hi['p'])
    for r in results:
        r['pass'] = r['sum_delta']>0 and r['holm']<=0.05
    return results

def audit(ts,rows):
    require(len(ts)==len(rows)==len({str(t['seed']) for t in ts})==24,'sample size or duplicated seed')
    require(Counter((t['axis'],t['first']) for t in ts)==Counter({(d,f):3 for d in STEP for f in ('target','legend')}),'strata')
    cases,detail = [],[]
    for j,(t,r) in enumerate(zip(ts,rows)):
        require(t['id']==r['id']==f'v{j:02d}' and set(r)==KEYS|{'id','sequence'} and sorted(r['sequence'])==sorted(KEYS),j)
        grid,c = geometry(t)
        w = {k:receipt(t,grid,k,r[k]) for k in sorted(KEYS)}
        cases.append((c,w))
        detail.append(dict(id=t['id'],axis=t['axis'],first=t['first'],ties=[k for k,v in w.items() if len(v)>1],
                           **metrics(c,w,sorted(STEP,key=TOKEN.get))))
    def summarize(data):
        return tests([[v['delta'][i] for v in data] for i in range(2)])
    for v in detail:
        print(json.dumps(v))
    print('correct/48, both correct/24, switches vs base/48', {a:[sum(v['correct'][a] for v in detail),sum(v['correct'][a]==2 for v in detail),sum(v['switches'][a] for v in detail)] for a in ARMS})
    print('target switches/48',sum(v['target_switch'] for v in detail))
    print('primary order: same switches minus target switches, equal correct minus base correct')
    print('all',summarize(detail))
    print('excluding any tied room across ten calls',summarize([v for v in detail if not v['ties']]))
    alt = [summarize([metrics(c,w,order) for c,w in cases]) for order in permutations(STEP)]
    print('Holm ranges across 24 tie orders',[(min(col),max(col)) for col in ([s[i]['holm'] for s in alt] for i in range(2))])

if __name__=='__main__':
    root = Path('outputs')
    audit(json.loads((root/'contrast_seeds.json').read_text(),object_pairs_hook=unique)['fixtures'],
          [json.loads(line,object_pairs_hook=unique) for line in (root/'calls.jsonl').read_text().splitlines()])
