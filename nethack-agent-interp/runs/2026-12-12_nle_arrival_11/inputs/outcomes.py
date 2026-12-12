"""Independent two-step outcomes from stored observations and engine returns.

No model, game engine, acquisition code or scoring implementation is imported.
All 24 x 2 x 5 trials remain in the denominator. The only inferential test
compares paired room counts for r24 versus shuffle on exact second-step arrival.
"""
from collections import Counter
from hashlib import sha256
from itertools import product
from math import comb
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs'
MAP = ROOT.parent/'2026-12-12_nle_causal_10/outputs/contrast_seeds.json'
ARMS = ('base','r24','shuffle','neutral','coords')
STEPS = {'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
BACK = {'north':'south','south':'north','east':'west','west':'east'}
IDS = tuple('w%02d'%i for i in range(24))


def require(ok, *where):
    if not ok:
        raise ValueError(where)


def unique(pairs):
    d = dict(pairs)
    require(len(d)==len(pairs), 'duplicate JSON key')
    return d


def index(path, keys, expected):
    data = {}
    for line in path.read_text(encoding='utf8').splitlines():
        obj = json.loads(line,object_pairs_hook=unique)
        k = tuple(obj[x] for x in keys)
        require(k not in data, path.name,'duplicate',k)
        data[k] = obj
    require(set(data)==set(expected),path.name,'trial inventory')
    return data


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def frame_hash(frame):
    data = {k:v for k,v in frame.items() if k!='hash'}
    return sha256(json.dumps(data,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def advance(pos, direction):
    x,y = pos
    u,v = STEPS[direction]
    return [x+u,y+v]


def board(f):
    x,y = f['blstats'][:2]
    cells = f['screen']
    require(len(cells)==21 and all(len(row)==79 for row in cells) and cells[y][x]=='@','frame bounds')
    def cell(i,j):
        return cells[j][i] if 0<=i<79 and 0<=j<21 and cells[j][i]!=' ' else '?'
    return [''.join(cell(i,j) for i in range(x-4,x+5)) for j in range(y-4,y+5)]


def audit_routes():
    require(digest(MAP)=='c5da11136dc47f0f4c0b055496a7a621f965cdfaf7332b471fe1d12264566894','map hash')
    ts = json.loads(MAP.read_bytes(),object_pairs_hook=unique)['fixtures']
    require(sorted(t['id'] for t in ts)==list(IDS),'map inventory')
    strata = Counter((t['axis'],t['first']) for t in ts)
    require(strata==Counter({k:3 for k in product(STEPS,('target','legend'))}),'strata')
    routes = index(OUT/'routes.jsonl', ('id','first'), product(IDS,STEPS))
    rooms = {t['id']:t for t in ts}
    linked = set()
    for room,t in rooms.items():
        require(t['initial']['blstats'][:2]==t['start'] and frame_hash(t['initial'])==t['initial']['hash'],room)
        winners = {g:[] for g in 'AB'}
        for a in STEPS:
            r = routes[room,a]
            f = r['frame']
            p = advance(t['start'],a)
            require(f['blstats'][:2]==p and f['blstats'][12]==1 and f['normal'] and not f['terminal']
                    and not any(f['misc']) and f['hash']==frame_hash(f),room,a,'frame')
            require(board(f)==r['grid'] and set(r['offsets'])=={'A','B'}, room,a,'observation')
            require(set(r['second'])==set(STEPS),room,a,'second inventory')
            for b,z in r['second'].items():
                require(z['position'] in (p,advance(p,b)) and z['status']=='active'
                        and re.fullmatch('[0-9a-f]{64}',z['hash']),room,a,b,'transition')
            for g in 'AB':
                target = t['targets'][g]
                d = t['axis'] if g=='A' else BACK[t['axis']]
                require(d==target['axis'] and target['goal']==advance(advance(t['start'],d),d),room,g,'goal')
                dx,dy = (v-u for u,v in zip(p,target['goal'],strict=True))
                require([dx,dy]==r['offsets'][g] and r['grid'][4+dy][4+dx]=='.',room,g,a,'offset')
                ref = target['refs'][a]
                b = ref['path'][1]
                z = r['second'][b]
                require(ref['path'][0]==a and ref['positions'][:2]==[p,z['position']] and
                        ref['hashes'][:2]==[f['hash'],z['hash']],room,g,a,b,'study 10 replay')
                linked.add((room,a,b))
                for b,z in r['second'].items():
                    if z['status']=='active' and z['position']==target['goal']:
                        winners[g].append((a,b))
        for g in 'AB':
            d = t['targets'][g]['axis']
            require(winners[g]==[(d,d)],room,g,'unique winning path')
    return rooms,routes,len(linked)


def trials(rooms,routes,policies,enacted):
    table = {}
    for key in product(IDS,'AB',ARMS):
        room,g,arm = key
        row,z = policies[key],enacted[key]
        a,b = row['first'],row['second']
        require(a in STEPS and b in STEPS and (a,b)==(z['first'],z['second']),key,'policy directions')
        t = rooms[room]
        r = routes[room,a]
        end = r['second'][b]
        p = r['frame']['blstats'][:2]
        require(z['positions']==[p,end['position']] and z['hashes']==[r['frame']['hash'],end['hash']],key,'trace')
        target = t['targets'][g]
        d = target['axis']
        success = end['status']=='active' and end['position']==target['goal']
        require(success is z['success'] and success==(a==d and b==d),key,'arrival')
        if success:
            reason = 'arrived'
        elif a!=d:
            reason = 'first_opposite' if a==BACK[d] else 'first_perpendicular'
        else:
            reason = 'second_opposite' if b==BACK[d] else 'second_perpendicular'
        table[key] = dict(id=room,goal=g,arm=arm,axis=t['axis'],order=t['first'],needed=d,
                          first=a,second=b,first_ok=a==d,success=success,outcome=reason,
                          second_stationary=end['position']==p,returned=end['position']==t['start'])
    return table


def aggregate(table, ids, arm):
    cases = [table[i,g,arm] for i,g in product(ids,'AB')]
    n = len(cases)
    first = sum(r['first_ok'] for r in cases)
    end = sum(r['success'] for r in cases)
    reasons = Counter(r['outcome'] for r in cases)
    fail = {key:reasons[key] for key in ('first_opposite','first_perpendicular','second_opposite','second_perpendicular')}
    require(end+sum(fail.values())==n and first-end==fail['second_opposite']+fail['second_perpendicular'],arm)
    result = dict(rooms=len(ids),n=n,first_correct=first,arrived=end,first_rate=first/n,arrival_rate=end/n,
                  both_first=sum(all(table[i,g,arm]['first_ok'] for g in 'AB') for i in ids),
                  both_arrived=sum(all(table[i,g,arm]['success'] for g in 'AB') for i in ids),
                  second_given_first=dict(n=first,arrived=end,rate=end/first if first else None),
                  failure=fail,second_stationary=sum(r['second_stationary'] for r in cases),
                  returned=sum(r['returned'] for r in cases))
    return result


def paired(table,arm,baseline):
    pairs = [(table[i,g,arm],table[i,g,baseline]) for i,g in product(IDS,'AB')]
    def changes(values):
        c = Counter(values)
        return dict(gained=c[True,False],lost=c[False,True],both=c[True,True],neither=c[False,False])
    matched = [(a,b) for a,b in pairs if a['first_ok'] and b['first_ok']]
    return dict(first=changes((a['first_ok'],b['first_ok']) for a,b in pairs),
                arrival=changes((a['success'],b['success']) for a,b in pairs),
                both_goals=changes((all(table[i,g,arm]['success'] for g in 'AB'),
                                    all(table[i,g,baseline]['success'] for g in 'AB')) for i in IDS),
                shared_first_correct=dict(n=len(matched),arrival=changes((a['success'],b['success']) for a,b in matched)))


def primary(table):
    diff = {i:sum(table[i,g,'r24']['success']-table[i,g,'shuffle']['success'] for g in 'AB') for i in IDS}
    w = sum(x>0 for x in diff.values())
    l = sum(x<0 for x in diff.values())
    n = w+l
    p = sum(comb(n,j) for j in range(l+1))/(2**n)
    mean = sum(diff.values())/len(IDS)
    return dict(n=len(diff),positive=w,negative=l,zero=len(diff)-n,nonzero=n,mean=mean,p=p,
                supported=mean>0 and p<=0.05,rooms=diff)


def compute():
    rooms,routes,linked = audit_routes()
    def read(name):
        return index(OUT/(name+'.jsonl'), ('id','goal','arm'), product(IDS,'AB',ARMS))
    table = trials(rooms,routes,read('policies'),read('enacted'))
    groups = {'all':IDS}
    for name,axes in [('NS',('north','south')),('EW',('east','west'))]:
        groups[name] = [i for i in IDS if rooms[i]['axis'] in axes]
    for name in ('target','legend'):
        groups[name] = [i for i in IDS if rooms[i]['first']==name]
    for direction in STEPS:
        groups[direction] = [i for i in IDS if rooms[i]['axis']==direction]
    stats = {name:{arm:aggregate(table,ids,arm) for arm in ARMS} for name,ids in groups.items()}
    files = [MAP,OUT/'routes.jsonl',OUT/'policies.jsonl',OUT/'enacted.jsonl']
    return dict(files={x.name:digest(x) for x in files},
                audit=dict(rooms=len(rooms),first_frames=len(routes),second_branches=4*len(routes),
                           study10_matching_second_hashes=linked,trials=len(table),actions=2*len(table)),
                primary=primary(table),arms=stats.pop('all'),groups=stats,
                versus_base={a:paired(table,a,'base') for a in ARMS if a!='base'},
                versus_shuffle=paired(table,'r24','shuffle'),trials=list(table.values()))


NAMES = dict(base='原句',r24='第 24 层增量',shuffle='增量坐标置换',neutral='中性句',coords='中性句和相对坐标')


def report(d):
    p = d['primary']
    arms = d['arms']
    a = d['audit']
    decision = '达到预设门槛' if p['supported'] else '未达到预设门槛'
    def two(x):
        return f"{x['gained']}/{x['lost']}"
    lines = ['# 从首步到真实两步到达','',
        '第十轮的 24 间房，每间分别请求 C、D 两个目标。各策略完整执行 48 局，共 240 局、480 步。无论首步对错，第二步都计入。目标是实验者指定的位置，第二步后须仍处于正常游戏状态且坐标正确。','',
        '## 唯一预设检验','',
        f"固定的第 24 层增量到达 **{arms['r24']['arrived']}/48** 次，置换增量到达 **{arms['shuffle']['arrived']}/48** 次。每间取两目标到达数之差，正、负、零分别为 {p['positive']}、{p['negative']}、{p['zero']} 间，均差 {p['mean']:+.3f} 次。单侧精确符号检验剔除零差，p = {p['p']:.5g}，{decision}。若没有非零差，取 p = 1。",'',
        '## 全部策略','',
        '|策略|首步正确 /48|两步到达 /48|双目标首步均对 /24|双目标均到达 /24|首步正确后到达|',
        '|---|---:|---:|---:|---:|---:|']
    for name,z in arms.items():
        cond = f"{z['arrived']}/{z['first_correct']}" if z['first_correct'] else '无可计样本'
        lines.append(f"|{NAMES[name]}|{z['first_correct']}|{z['arrived']}|{z['both_first']}|{z['both_arrived']}|{cond}|")
    lines += ['','首步选对后只能继续沿该方向走。末列由各策略自己选出的子集决定，不能据其高低推断第二步干预的因果效应。相对坐标同时增添显式信息并改变提示长度。以下只报描述统计。','',
              '## 失败归因','',
              '每局只归入首次丧失两步到达机会的步骤。反向指背离目标，垂直指跨到另一条轴。','',
              '|策略|首步反向|首步垂直|第二步反向|第二步垂直|失败合计 /48|',
              '|---|---:|---:|---:|---:|---:|']
    for name,v in arms.items():
        z = v['failure']
        lines.append(f"|{NAMES[name]}|{z['first_opposite']}|{z['first_perpendicular']}|{z['second_opposite']}|{z['second_perpendicular']}|{sum(z.values())}|")
    lines += ['','## 与原句逐题配对','',
              '各格均为新增成功数 / 原有成功丢失数，分母相同的配对才进入对应一栏。','',
              '|策略|首步增/失（48 题）|到达增/失（48 题）|双目标均到达增/失（24 间）|',
              '|---|---:|---:|---:|']
    for name,v in d['versus_base'].items():
        lines.append(f"|{NAMES[name]}|{two(v['first'])}|{two(v['arrival'])}|{two(v['both_goals'])}|")
    lines += ['','## 按目标轴与句序复核','',
              '每行包含 12 间、24 题，每格为首步正确数 / 到达数。轴与句序是同一批房间的两种划分。','',
              '|子集|'+'|'.join(NAMES.values())+'|','|---|'+'---:|'*len(ARMS)]
    for key,label in [('NS','南北目标'),('EW','东西目标'),('target','目标句在前'),('legend','坐标句在前')]:
        group = d['groups'][key]
        lines.append('|'+label+'|'+'|'.join(f"{group[x]['first_correct']}/{group[x]['arrived']}" for x in ARMS)+'|')
    lines += ['','## 核验范围','',
              f"按坐标重建 48 条唯一成功路线。核对全部 96 个首步完整帧、局部图与目标偏移，检查 384 个第二步分支。其中 {a['study10_matching_second_hashes']} 个不同的两步分支也有第十轮参考路线可交叉核对帧摘要。240 局均从策略记录独立重查两次按键、两个位置、两次帧摘要和最终到达。离线统计未调用游戏或模型。",'',
              '本轮复用第十轮房间。仅检验这批两步任务，不推断新地图泛化或整局表现。','',
              '[方案](../inputs/plan.md) · [结果与逐局明细](outcomes.json) · [首步观察与第二步分支](routes.jsonl) · [策略](policies.jsonl) · [实测轨迹](enacted.jsonl)','']
    return '\n'.join(lines)


def main(mode):
    require(mode in ('create','verify'),'expected create or verify')
    data = compute()
    output = {OUT/'outcomes.json': json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',
              OUT/'outcomes.md': report(data)}
    if mode=='create':
        require(not any(p.exists() for p in output),'outcomes already recorded')
        for path,text in output.items():
            with path.open('x',encoding='utf8') as f:
                f.write(text)
    for path,text in output.items():
        require(path.read_bytes()==text.encode('utf8'), 'result mismatch',path.name)
    print('PASS',mode,data['audit'])
    print('primary', {k:v for k,v in data['primary'].items() if k!='rooms'})
    print('first correct, arrived, both', {a:(v['first_correct'],v['arrived'],v['both_arrived']) for a,v in data['arms'].items()})


if __name__=='__main__':
    require(len(sys.argv)==2,'usage: python3 -B inputs/outcomes.py create|verify')
    main(sys.argv[1])
