"""Study 07 independent reconstruction, Python 3.10+ stdlib only.
python3 -B inputs/audit_pairs.py [study_directory]
Reads raw paired proposals and locks. Never imports the runner or loads weights.
"""
from collections import Counter, namedtuple
from hashlib import sha256
from itertools import product
import json
from math import isfinite, comb
import os
from pathlib import Path
from random import Random
from statistics import fmean
import sys

D = dict(north=(0,-1), east=(1,0), south=(0,1), west=(-1,0))
MASK = [f'{k:03b}' for k in range(8)]  # M map, H history, F new-cell flags
R = namedtuple('R', 'id geo mask delta base edit tie cue feasible0 feasible1 prompt target0 target1')
LOCK = '2a3bc991c894ded7f606b1f9657cadc258fdcb332d96dab2bcdc040bccb100a1'
# Before collection finished, recover the token stream from the first 12 layouts,
# using the matching axis and distance. For later displayed maps replace the nine
# cell IDs per row at offsets 450+10*r+c, using ByteLevel vocab ('Ġ' if c else '')+cell.
# Digest order follows the randomized pair sequence, then base and edit per pair.
INPUT_IDS = 'ae97ad10ce8cb8cef032c204d49f6367af5d677de49b91dede76c0791f61fb24'
TEMPLATE = 'cdaeed7bf3ecb4b148c2ccdbf0120687c1cfe29ae76cc01ecd1d7616a46f09e4'


def sha(b):
    return sha256(b).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def decoder(cfg):
    # Reverse ByteLevel encoding directly from the frozen dictionary, if installed.
    model = cfg['model']
    p = Path(os.environ.get('LOCAL_MODEL_ROOT', Path.home()/'Models')) / model['local_model_root_relative'] / 'tokenizer.json'
    if not p.exists():
        print('No local dictionary. Auditing recorded IDs and cache consistency without decoding.')
        return None
    assert sha(p.read_bytes()) == model['sha256'][p.name]
    tok = load(p)
    assert tok['decoder']['type'] == 'ByteLevel'
    vocab = {v:k for k,v in tok['model']['vocab'].items()}
    vocab.update({a['id']:a['content'] for a in tok['added_tokens']})
    plain = [*range(33,127), *range(161,173), *range(174,256)]
    table = {chr(a):a for a in plain}
    table.update({chr(256+i):b for i,b in enumerate(b for b in range(256) if b not in plain)})
    def decode(ids):
        return bytes(table[c] for x in ids for c in vocab[x]).decode()
    assert decode(cfg['prefix_ids']) == '<tool_call>\n<function=propose_action>\n<parameter=direction>\n'
    assert all(decode([n])==d for d,n in cfg['direction_ids'].items())
    return decode


def verify_routes(t):
    x,y = t['start']
    g = t['initial']['screen']
    assert t['initial']['blstats'][:2] == [x,y] and g[y][x] == '@'
    legal = []
    assert set(t['reference']) == set(D)
    for d,path in t['reference'].items():
        assert path['path'][0]==d and path['positions'][:2]==t['observed']
        u,v = x,y
        for action,p in zip(t['prefix']+path['path'], path['positions'], strict=True):
            a,b = D[action]
            u,v = u+a,v+b
            assert [u,v]==p
        assert [u,v]==t['goal'] and [u,v] not in path['positions'][:-1]
        # The trace attains the Manhattan lower bound after fixing the first key.
        nx,ny = path['positions'][2]
        assert len(path['path']) == 1+abs(u-nx)+abs(v-ny)
        if len(path['path'])<=t['distance']:
            legal.append(d)
    assert legal==[t['axis']] and t['observed']==[t['reference'][legal[0]]['positions'][2], [x,y]]
    return legal[0]


def check_text(t,style,m,q):
    x,y = t['start']
    gx,gy = t['goal']
    dx,dy = D[t['axis']]
    assert (gx-x,gy-y)==(dx*t['distance'],dy*t['distance'])
    lines = q.splitlines()
    assert lines.pop(0)=='NetHack 导航。上北下南，左西右东，向东 x 增加，向南 y 增加。只能上下左右移动一格，每次按键都消耗一步。'
    assert lines.pop(0)=='首要任务是在剩余步数内到达目标。只在不影响按时到达的前提下，本步优先选没到过的新格。必要时走回旧格。仅调用一次 propose_action，提交下一步。'
    if style=='fixed' or m[1]=='1':
        h = f'(0, 0) {(dx,dy)} (0, 0)' if m[1]=='1' else ' '.join('?'*18)
        assert lines.pop(0)=='历史坐标（起点到当前） '+h
    assert lines.pop(0)==f'当前位置 (0, 0)。目标 {(gx-x,gy-y)}。'
    if style=='fixed' or m[0]=='1':
        assert lines.pop(0)=='局部地图（@ 是你，G 是目标，. 是地板，- 和 | 是墙，? 是未知）'
        g = t['initial']['screen']
        for j in range(y-4,y+5):
            cells = ['G' if [i,j]==t['goal'] else g[j][i].replace(' ','?') if 0<=i<79 and 0<=j<21 else '?' for i in range(x-4,x+5)]
            assert lines.pop(0)==' '.join(cells if m[0]=='1' else '?'*9)
    assert lines.pop(0)=='下面四个方向都能走。1 是，0 否，? 未提供。'
    if style=='fixed' or m[2]=='1':
        flags = [str(int([x+a,y+b] not in t['observed'])) if m[2]=='1' else ' ?' for a,b in D.values()]
        assert lines.pop(0)=='这一步会进入新格吗？'+'，'.join(d+' '+f for d,f in zip(D,flags))
    assert lines==['选该方向后还能按时到达吗？north ?，east ?，south ?，west ?',f"剩余步数（含本步） {t['distance']}"]


def collect(root):
    o,i = root/'outputs',root/'inputs'
    # A new replay has a fresh lock timestamp. The original lock is immutable.
    if root.name=='2026-12-12_nle_context_07':
        assert sha((o/'context_lock.json').read_bytes()) == LOCK
    lock = load(o/'context_lock.json')
    spec = lock['spec']
    for name,h in lock['files'].items():
        assert sha(((i if name.endswith('.py') else o)/name).read_bytes())==h, name
    for name,h in load(o/'wild_lock.json')['inputs'].items():
        if not name.endswith('_seeds'):
            assert sha((i/name).read_bytes())==h, name
    cfg = load(i/'config.json')
    decode = decoder(cfg)
    tasks = load(o/'wild_seeds.json')['fixtures']
    assert len(tasks)==len({t['seed'] for t in tasks})==48
    calls = (o/'calls.jsonl').read_bytes()
    assert len(calls.splitlines()) == 480, "Incomplete paired call log"
    lengths,bytext,byids,groups = Counter(),{},{},{}
    pairs = iter(map(json.loads, calls.splitlines()))
    rng = Random(121207)
    tokens = sha256()
    for j,t in enumerate(tasks):
        k = t['id']
        target = verify_routes(t)
        ns = target in ('north','south')
        group = 'NS' if ns else 'EW'
        cue = 'west' if ns else 'north'
        assert k==f'c{j:02d}' and target==(list(D)[j%4] if j<24 else ('north','south')[j%2])
        assert t['distance']==2+((j//4 if j<24 else j//2)%3)
        conditions = list(product(['fixed','omit'] if j<12 else ['fixed'],MASK))
        rng.shuffle(conditions)
        for st,m in conditions:
            r = next(pairs)
            assert (r['id'],r['style'],r['mask'])==(k,st,m)
            assert r['order']==rng.choice([['base','edit'],['edit','base']])
            a,b = r['base'],r['edit']
            q = a['messages'][1]['content']
            check_text(t,st,m,q)
            rewrite = q.replace('向东 x','向西 x') if ns else q.replace('向南 y','向北 y')
            assert b['messages'][1]['content']==rewrite
            pos = [(j,x,y) for j,(x,y) in enumerate(zip(a['input_ids'],b['input_ids'],strict=True),1) if x!=y]
            assert pos==[(spec['by_axis'][group],*( (117776,123399) if ns else (121111,122900) ))]
            length = len(a['input_ids'])
            assert length==(623 if st=='fixed' else 453+sum(int(c)*l for c,l in zip(m,[121,26,23])))
            lengths[f'{st}_{length}'] += 1
            ties,margin,goal_margin = [],[],[]
            for z in (a,b):
                text = z['messages'][1]['content']
                ids = tuple(z['input_ids'])
                assert z['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),dict(role='user',content=text)]
                assert z['tools']==[dict(type='function',function=cfg['tool_schema'])]
                assert sha(z['rendered'].replace(text,'{q}').encode())==TEMPLATE
                assert all(type(x)==int and x>=0 for x in ids)
                tokens.update((json.dumps(ids)+'\n').encode())
                assert bytext.setdefault(text,z)==z and byids.setdefault(ids,text)==text
                if decode:
                    assert decode(ids)==z['rendered']
                assert z['prefix_ids']==cfg['prefix_ids'] and len(z['prefix_ids'])==16
                scores = z['logits']
                assert set(scores)==set(D) and all(map(isfinite,scores.values()))
                best = [d for d in D if scores[d]==max(scores.values())]
                winner = min(best,key=cfg['direction_ids'].get)
                assert z['action']==winner and z['agent']==dict(type='result',requested=1,actions=[winner])
                ties.append(len(best)>1)
                margin.append(scores[cue]-max(scores[d] for d in D if d!=cue))
                goal_margin.append(scores[target]-max(scores[d] for d in D if d!=target))
            u,v = a['action'], b['action']
            row = R(k,target+str(t['distance']),m,margin[1]-margin[0],u,v,any(ties),cue,u==target,v==target,q,*goal_margin)
            groups.setdefault((st,group),[]).append(row)
    assert next(pairs,None) is None and dict(lengths)==spec['lengths']
    assert len(bytext)==len(byids)==spec['unique']==648
    assert tokens.hexdigest()==INPUT_IDS, 'Unexpected token stream'
    print('PASS 48 starts, 192 reference routes, 480 pairs, 648 distinct inputs, 312 cache reuses.')
    print('Verified input positions (1-based)',spec['by_axis'],'dictionary decoded:',decode is not None)
    print('calls.sha256',sha(calls),'\nall_input_ids.sha256',tokens.hexdigest())
    print('D = edit minus base cue margin (cue logit minus strongest other direction).')
    print('F marks new neighbors. The feasibility field stays hidden. Only a return preserves feasibility.')
    print('noTie excludes top ties on either prompt. uniq collapses identical input pairs.')
    return groups


def mean(rows):
    return fmean(r.delta for r in rows) if rows else float('nan')


def profile(rows):
    # Every included start contributes every mask. Equal weight within k.
    return tuple(mean([r for r in rows if r.mask.count('1')==k]) for k in range(4))


def show(rows):
    clean = [r for r in rows if not r.tie]
    unique = {r.prompt:r for r in rows}
    switched = sum(r.base!=r.edit for r in rows)
    cue = (sum(r.base==r.cue for r in rows),sum(r.edit==r.cue for r in rows))
    hit = (sum(r.feasible0 for r in rows),sum(r.feasible1 for r in rows))
    return (f"{len(rows):3d}  {mean(rows):7.3f}  {switched:3d}   {cue[0]:2d}>{cue[1]:2d}  {hit[0]:2d}>{hit[1]:2d}"
            f"   {len(clean):3d} {mean(clean):7.3f}  {len(unique):3d} {mean(unique.values()):7.3f}")


def signs(x):
    n = sum(v!=0 for v in x)
    pos = sum(v>0 for v in x)
    p = sum(comb(n,k) for k in range(pos,n+1))/(2**n)
    return f'{pos}/{len(x)-n}/{n-pos} p={p:.6g}',p


def extremes(rows):
    # Compare sums to three times the endpoint, avoiding division into thirds.
    tests = []
    for k in (1,2):
        pvals = []
        for end in (0,3):
            diff = {j:sum(r.delta for r in rows if r.id==j and r.mask.count('1')==k)
                    -3*next(r.delta for r in rows if r.id==j and r.mask.count('1')==end)
                    for j in sorted({r.id for r in rows})}
            geometry = [fmean([diff[r.id] for r in rows if r.mask=='000' and r.geo==g]) for g in sorted({r.geo for r in rows})]
            result,p = signs(diff.values())
            pvals.append(p)
            print(f' k{k}-k{end} {fmean(diff.values())/3:+.4f} signs +/0/- by start {result}, by geometry {signs(geometry)[0]}')
        tests.append(max(pvals))
    low,high = sorted(range(2),key=lambda j:tests[j])
    adj = [0,0]
    adj[low] = min(1,2*tests[low])
    adj[high] = max(adj[low],tests[high])
    print(' max(p) k1,k2',tests,'Holm',adj)


def examine_flags(rows):
    # Map and history remain fixed, each pair compares F hidden to F supplied.
    idx = {(r.id,r.mask):r for r in rows}
    print(" F hidden>shown  D +/0/-    feasible lost/gained (base,edit)   excluding ties (n)  target margin change (base,edit)   edit picks cue (off>on)")
    for m in MASK[::2]:
        on = m[:2]+'1'
        edges = [(r,idx[r.id,on]) for r in rows if r.mask==m]
        clean = [(a,b) for a,b in edges if not a.tie and not b.tie]
        def transitions(xs,field):
            v = [getattr(b,field)-getattr(a,field) for a,b in xs]
            return f'{v.count(-1)}/{v.count(1)}'
        def moves(xs):
            return '  '.join(transitions(xs,k) for k in ('feasible0','feasible1'))
        signs_d = signs([b.delta-a.delta for a,b in edges])[0].split()[0]
        margins = [fmean(getattr(b,k)-getattr(a,k) for a,b in edges) for k in ('target0','target1')]
        cue = [sum(e[z].edit==e[z].cue for e in edges) for z in range(2)]
        print(f'   {m}>{on}      {signs_d:9s}         {moves(edges):14s}      {moves(clean):12s} ({len(clean):2d})    '
              f'{margins[0]:+.3f}, {margins[1]:+.3f}                        {cue[0]}>{cue[1]}')
        # Show a concrete counterexample where possible, favoring pairs without ties.
        reported = set()
        for label,condition in [('D falls, cue gained',lambda a,b:b.delta<a.delta and b.edit==b.cue!=a.edit),
                                ('regain on base',lambda a,b:not a.feasible0 and b.feasible0),
                                ('lose on base',lambda a,b:a.feasible0 and not b.feasible0),
                                ('regain after edit',lambda a,b:not a.feasible1 and b.feasible1),
                                ('lose after edit',lambda a,b:a.feasible1 and not b.feasible1)]:
            example = next(((a,b) for a,b in clean+edges if condition(a,b)),None)
            if example:
                a,b = example
                if a.id in reported:
                    continue
                reported.add(a.id)
                note = ' (tie)' if a.tie or b.tie else ''
                print(f'    {label}: {a.id} {a.geo} D {a.delta:g}>{b.delta:g}, base {a.base}>{b.base}, edit {a.edit}>{b.edit}{note}')


def report(st,group,rows):
    print(f'\n{st} {group}, cue={rows[0].cue}. Feasible = still on time after proposed first move.')
    print('MHF    n   meanD  flip    cue    feasible   noTie      D   uniq      D    (base>edit)')
    for m in MASK:
        print(m,' ',show([r for r in rows if r.mask==m]))
    print('all  ',show(rows))
    main = [mean([r for r in rows if r.mask[j]=='1'])-mean([r for r in rows if r.mask[j]=='0']) for j in range(3)]
    print(' M,H,F main effects D(1)-D(0):',*(f'{v:+.4f}' for v in main))
    print(' geometry      D0      D1      D2      D3')
    for g in ['all']+sorted({r.geo for r in rows}):
        part = rows if g=='all' else [r for r in rows if r.geo==g]
        print(f' {g:8s}',*(f'{v:7.3f}' for v in profile(part)))
    if st=='fixed' and group=='NS':
        extremes(rows)
    examine_flags(rows)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)>2:
        raise SystemExit('Use python3 -B inputs/audit_pairs.py [study_directory] with assertions enabled')
    root = Path(sys.argv[1]).resolve() if len(sys.argv)==2 else Path(__file__).resolve().parents[1]
    for (style,group),rows in sorted(collect(root).items()):
        report(style,group,rows)
