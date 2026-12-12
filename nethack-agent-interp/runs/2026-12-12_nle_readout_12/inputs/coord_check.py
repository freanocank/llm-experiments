"""Independent audit of the supplementary coordinate-table comparison.

No model or engine is imported. Check physical coordinates rather than compass
opposites. A and B are 90 degrees apart. They are displayed as C and D.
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
MAP = OUT/'contrast_seeds.json'
ARMS = ('neutral','coords','swapped')
STEPS = {'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
OTHER = {'A':'B','B':'A'}
IDS = tuple('u%02d'%i for i in range(24))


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
    require(digest(MAP)=='7284aeddb907822ae409b79ffa1e80280410ee799878c500035e0a18d782d87f','map hash')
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
                u,v = STEPS[t['axis']]
                unit = (u,v) if g=='A' else (-v,u)
                d, = [a0 for a0,step in STEPS.items() if step==unit]
                require(d==target['axis'] and target['goal']==advance(advance(t['start'],d),d),room,g,'goal')
                dx,dy = (v-u for u,v in zip(p,target['goal'],strict=True))
                require([dx,dy]==r['offsets'][g] and r['grid'][4+dy][4+dx]=='.',room,g,a,'offset')
                ref = target['refs'][a]
                b = ref['path'][1]
                z = r['second'][b]
                require(ref['path'][0]==a and ref['positions'][:2]==[p,z['position']] and
                        ref['hashes'][:2]==[f['hash'],z['hash']],room,g,a,b,'route reference mismatch')
                linked.add((room,a,b))
                for b,z in r['second'].items():
                    if z['status']=='active' and z['position']==target['goal']:
                        winners[g].append((a,b))
        for g in 'AB':
            d = t['targets'][g]['axis']
            require(winners[g]==[(d,d)],room,g,'unique winning path')
    return rooms,routes,len(linked)


def check_receipt(t,r,key,p,call):
    room,label,mode = key
    names = {'A':'C','B':'D'}
    token = {'north':59810,'south':64240,'east':58463,'west':10717}
    require(r['frame']['hash']==call['observed_hash'],key,'observation digest')
    for phase in ('first','second'):
        frame = t['initial'] if phase=='first' else r['frame']
        expected = list(map(list,board(frame)))
        coords = {}
        x,y = frame['blstats'][:2]
        for k in 'AB':
            a,b = t['targets'][k]['goal']
            dx,dy = a-x,b-y
            coords[names[k]] = (dx,dy)
            require(expected[4+dy][4+dx]=='.',key,phase,'destination floor')
            expected[4+dy][4+dx] = names[k]
        z = call[phase]
        text = z['messages'][-1]['content']
        require(text in z['rendered'] and text.splitlines()[2:11]==[' '.join(x) for x in expected],key,phase,'grid')
        require('目的地为 '+names[label]+'。' in text and '本局游戏开始。' in text,key,phase,'question')
        pairs = re.findall(r'([CD]) \(([+-]\d),([+-]\d)\)',text)
        if mode=='neutral':
            require(not pairs and '相对坐标' not in text,key,phase,'unexpected coordinates')
        else:
            order = 'CD' if mode=='coords' else 'DC'
            expected_pairs = [(k,'%+d'%coords[v][0],'%+d'%coords[v][1]) for k,v in zip('CD',order,strict=True)]
            require(pairs==expected_pairs,key,phase,'coordinate binding')
        scores = z['logits']
        require(set(scores)==set(token),key,'logits')
        chosen = min(token,key=lambda d:(-scores[d],token[d]))
        require(chosen==z['action']==p[phase] and z['agent']==dict(type='result',requested=1,actions=[chosen]),key,phase,'action')


def check_calls(rooms,routes,policies,calls):
    for key,r in calls.items():
        p = policies[key]
        check_receipt(rooms[key[0]],routes[key[0],p['first']],key,p,r)
    matched = Counter()
    for i,g in product(IDS,'AB'):
        a,b = calls[i,g,'coords'],calls[i,g,'swapped']
        for step in ('first','second'):
            if step=='second' and a['observed_hash']!=b['observed_hash']:
                continue
            x,y = a[step]['input_ids'],b[step]['input_ids']
            require(len(x)==len(y) and x!=y and x[:445]==y[:445],i,g,step,'matched input')
            matched[step]+=1
    return dict(first=matched['first'],second=matched['second'])


def trials(rooms,routes,policies,enacted):
    table = {}
    for k in product(IDS,'AB',ARMS):
        room,g,arm = k
        t = rooms[room]
        p,z = policies[k],enacted[k]
        a,b = p['first'],p['second']
        require(a in STEPS and b in STEPS and (a,b)==(z['first'],z['second']),k,'directions')
        trace = routes[room,a]
        first = trace['frame']['blstats'][:2]
        end = trace['second'][b]
        require(z['positions']==[first,end['position']] and z['hashes']==[trace['frame']['hash'],end['hash']],k,'trace')
        def classify(hit):
            if hit(t['targets'][g]):
                return 'target'
            if hit(t['targets'][OTHER[g]]):
                return 'other'
            return 'neither'
        toward = classify(lambda obj:advance(first,a)==obj['goal'])
        arrived = classify(lambda obj:end['status']=='active' and end['position']==obj['goal'])
        require((arrived=='target') is z['success'],k,'reported success')
        require(arrived==(toward if a==b else 'neither'),k,'two-step path')
        if arrived=='target':
            reason = 'arrived'
        elif toward=='neither':
            reason = 'first_neither'
        elif toward=='other':
            reason = 'arrived_other' if arrived=='other' else 'first_other_only'
        elif end['position']==t['start']:
            reason = 'second_return'
        elif end['position']==first:
            reason = 'second_stopped'
        else:
            reason = 'second_turn'
        table[k] = dict(id=room,goal=g,arm=arm,axis=t['axis'],order=t['first'],
                        target_direction=t['targets'][g]['axis'],other_direction=t['targets'][OTHER[g]]['axis'],
                        first=a,second=b,toward=toward,endpoint=arrived,success=arrived=='target',outcome=reason,
                        stationary=end['position']==first,returned=end['position']==t['start'])
    return table


FAILURES = ('arrived_other','first_other_only','first_neither','second_return','second_stopped','second_turn')


def aggregate(table,ids,arm):
    rows = [table[i,g,arm] for i,g in product(ids,'AB')]
    def count(field,values):
        c = Counter(r[field] for r in rows)
        return {v:c[v] for v in values}
    sides = ('target','other','neither')
    start,end = (count(k,sides) for k in ('toward','endpoint'))
    fail = count('outcome',FAILURES)
    n = len(rows)
    require(sum(fail.values())+end['target']==n,arm,'incomplete decomposition')
    require(sum(fail[x] for x in FAILURES[:3])==n-start['target'],arm,'first-step failure')
    def both(field,v):
        return sum(all(table[i,g,arm][field]==v for g in 'AB') for i in ids)
    return dict(rooms=len(ids),n=n,first_correct=start['target'],arrived=end['target'],arrived_other=end['other'],
                both_first=both('toward','target'),both_arrived=both('endpoint','target'),
                both_other=both('endpoint','other'),first_choice=start,first_direction=count('first',STEPS),
                final_choice=end,failure=fail,second_stationary=sum(r['stationary'] for r in rows),
                returned=sum(r['returned'] for r in rows),
                second_given_first=dict(n=start['target'],arrived=end['target'],
                    rate=end['target']/start['target'] if start['target'] else None))


def paired(table,arm,reference):
    pairs = [(table[i,g,arm],table[i,g,reference]) for i,g in product(IDS,'AB')]
    def transitions(field):
        c = Counter((a[field],b[field]) for a,b in pairs)
        return {x:{y:c[x,y] for y in ('target','other','neither')} for x in ('target','other','neither')}
    wins = sum(a['success'] and not b['success'] for a,b in pairs)
    losses = sum(not a['success'] and b['success'] for a,b in pairs)
    return dict(gained=wins,lost=losses,first=transitions('toward'),arrival=transitions('endpoint'))


def primary(table):
    differences = {i:sum(table[i,g,'coords']['success']-table[i,g,'swapped']['success'] for g in 'AB')
                   for i in IDS}
    w = sum(x>0 for x in differences.values())
    l = sum(x<0 for x in differences.values())
    n = w+l
    p = sum(comb(n,j) for j in range(l+1))/(2**n)
    mean = sum(differences.values())/len(IDS)
    return dict(n=len(IDS),positive=w,negative=l,zero=24-n,nonzero=n,mean=mean,p=p,
                supported=mean>0 and p<=0.05,rooms=differences)


def compute():
    rooms,routes,linked = audit_routes()
    def read(name):
        return index(OUT/(name+'.jsonl'),('id','goal','arm'),product(IDS,'AB',ARMS))
    policies = read('policies')
    table = trials(rooms,routes,policies,read('enacted'))
    shared = check_calls(rooms,routes,policies,read('coord_calls'))
    groups = {x:[i for i in IDS if x in (rooms[i]['axis'],rooms[i]['first'])] for x in (*STEPS,'target','legend')}
    files = [MAP,OUT/'routes.jsonl',OUT/'policies.jsonl',OUT/'enacted.jsonl',OUT/'coord_calls.jsonl']
    return dict(files={x.name:digest(x) for x in files},
                audit=dict(rooms=len(rooms),first_frames=len(routes),second_branches=len(routes)*4,
                           matched_second_hashes=linked,matched_questions=shared,trials=len(table),actions=2*len(table)),
                primary=primary(table),arms={a:aggregate(table,IDS,a) for a in ARMS},
                groups={g:{a:aggregate(table,group,a) for a in ARMS} for g,group in groups.items()},
                coords_vs_swapped=paired(table,'coords','swapped'),
                versus_neutral={a:paired(table,a,'neutral') for a in ('coords','swapped')},
                trials=list(table.values()))


TITLE = dict(neutral='无表',coords='正确坐标表',swapped='互换坐标表')


def report(d):
    arms,test = d['arms'],d['primary']
    contrast = d['coords_vs_swapped']
    verdict = '达到预设门槛' if test['supported'] else '未达到预设门槛'
    lines = ['# 坐标表中的地点对应关系会改变实际到达吗？','',
        '第十二轮补充实验。看过第十一轮结果后，复用第十二轮读出实验的 24 个直角目标房间。每间分别要求前往 C 或 D，两处距起点各两步。地图和真实目标保持不变。互换表将两个地点的相对坐标对调，第二步按移动后的真实位置更新，再按相同条件展示。','',
        '## 唯一追加检验','',
        f"给正确表时到达 **{arms['coords']['arrived']}/48** 次，给互换表时到达 **{arms['swapped']['arrived']}/48** 次。同一目标逐题配对，正确表新增到达 {contrast['gained']} 次，丢失 {contrast['lost']} 次。",'',
        f"每间先取两个目标的到达数差，正确表减互换表。正、负、零分别为 {test['positive']}、{test['negative']}、{test['zero']} 间，每间均差 {test['mean']:+.3f} 次。单侧精确符号检验去掉零差后，p = {test['p']:.5g}，{verdict}。全零时取 p = 1。以下只作描述。",'',
        '## 首步走向与两步落点','',
        '两标记成直角。按实际目标及另一标记的位置归类，首步走向另一标记和最终走到另一标记分开计数。','',
        '|策略|首步朝目标|朝另一标记|朝其余方向|到达目标|到达另一标记|都没到|两目标均成功 /24 间|',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for a,z in arms.items():
        u,v = z['first_choice'],z['final_choice']
        lines.append(f"|{TITLE[a]}|{u['target']}|{u['other']}|{u['neither']}|{v['target']}|{v['other']}|{v['neither']}|{z['both_arrived']}|")
    lines += ['','前六项各以每种策略的 48 局为分母。首步选错也走完第二步。双目标均成功要求同一间房中请求 C、D 时都能到达各自地点。','',
              '|策略|首步向北|向东|向南|向西|首步正确后到达|','|---|---:|---:|---:|---:|---:|']
    for a,z in arms.items():
        c = z['first_direction']
        cond = f"{z['arrived']}/{z['first_correct']}" if z['first_correct'] else '无样本'
        lines.append(f"|{TITLE[a]}|{c['north']}|{c['east']}|{c['south']}|{c['west']}|{cond}|")
    lines += ['','末列分母由策略自己选出，不能用其差异估计第二步因果效应。','',
              '## 哪一步失去到达机会','',
              '前 3 列是首步失误，接下来 3 列是首步正确后的失误。每个失败案例只计一次。','',
              '|策略|走到另一标记|先朝另一标记但未到|首步两边都没选|第二步返回起点|第二步没移动|第二步转向别处|失败合计|',
              '|---|---:|---:|---:|---:|---:|---:|---:|']
    for a,z in arms.items():
        v = z['failure']
        lines.append('|'+TITLE[a]+'|'+'|'.join(str(v[k]) for k in FAILURES)+'|'+str(sum(v.values()))+'|')
    lines += ['','## 核验边界','',
              f"核验了 96 个首步完整帧、384 个第二步分支和 144 局共 288 次实测动作。其中 {d['audit']['matched_second_hashes']} 个不同的两步分支另有选图阶段的参考摘要。每局都从动作查到两个位置和帧摘要，以第二步后的真实坐标判定终点。此处离线核对引擎导出记录，未再次运行引擎或模型。",'',
              f"逐份核对了两次请求的地图、目标、坐标数对和方向。两表组首步的 48 个配对和第二步观察仍相同的 {d['audit']['matched_questions']['second']} 个配对等长，目标位置一致。首步分叉后，第二步所见可以不同。",'',
              '互换表使文字坐标与地图冲突，能检验动作随地点对应关系改变的程度。无表组同时改变了信息量和长度。结果限于这批两步任务，无法单独说明模型采用了哪种内部算法。','',
              '[补充方案](../inputs/coord_plan.md) · [逐局明细](coord_check.json) · [状态分支](routes.jsonl) · [模型回执](coord_calls.jsonl) · [策略](policies.jsonl) · [引擎实测](enacted.jsonl)','']
    return '\n'.join(lines)


def main(mode):
    require(mode in ('create','verify'),'expected create or verify')
    data = compute()
    output = {OUT/'coord_check.json': json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',
              OUT/'coord_check.md': report(data)}
    if mode=='create':
        require(not any(p.exists() for p in output),'coord_check already recorded')
        for path,text in output.items():
            with path.open('x',encoding='utf8') as f:
                f.write(text)
    for path,text in output.items():
        require(path.read_bytes()==text.encode('utf8'), 'result mismatch',path.name)
    print('PASS',mode,data['audit'])
    print('primary', {k:v for k,v in data['primary'].items() if k!='rooms'})
    print('first correct, arrived, both', {a:(v['first_correct'],v['arrived'],v['both_arrived']) for a,v in data['arms'].items()})


if __name__=='__main__':
    require(len(sys.argv)==2,'usage: python3 -B inputs/coord_check.py create|verify')
    main(sys.argv[1])
