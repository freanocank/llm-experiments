"""Rebuild post hoc paired contrasts from Study 05 recorded trajectories only.

Usage: python3 -B paired05.py STUDY05_DIRECTORY OUTPUT_DIRECTORY
Writes paired05.json and paired05.md or compares to existing identical files.
No inference, native execution, special dependencies, or imported study code.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from math import comb
from pathlib import Path
import hashlib
import json
import sys

ARMS = ('base','valid','repeat','inverted','repair','corrupt','word')
DIRS = ('north','east','south','west')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def must(cond, detail='unexpected input'):
    if not cond:
        raise ValueError(detail)


def load_rows(src):
    files = {}
    manifest = json.loads((src/'run-manifest.json').read_bytes())
    must(manifest['status'] == 'complete')
    refs = {x['path'].split('/outputs/')[-1]:x['sha256'] for x in manifest['outputs'] if '/outputs/' in x['path']}

    def read(name):
        data = (src/'outputs'/name).read_bytes()
        files[name] = digest(data)
        must(files[name] == refs[name], name)
        return [json.loads(s) for s in data.splitlines()] if name.endswith('.jsonl') else json.loads(data)

    fixtures = read('wild_seeds.json')['fixtures']
    advice = {e['id']:e for e in read('advice.jsonl')}
    patches = {e['id']:e for e in read('cuepatch_calls.jsonl')}
    forced = {(e['id'],e['arm'][6:]):e for e in read('ceiling_paths.jsonl') if e['arm'].startswith('force_')}
    routes = {}
    for fname in ('base','advice_routes','repeat_routes','handoff_routes'):
        for run in read(fname+'.jsonl'):
            key = run['id'], run['arm']
            must(key not in routes)
            routes[key] = run
    must(len(forced)==108 and len(routes)==224 and len(fixtures)==32)
    cases = []
    for t in fixtures:
        i = t['id']
        goal = t['goal']
        g = tuple(x-y for x,y in zip(goal,t['start']))
        b = routes[i,'base']['episode']['steps']
        hist = [t['start']]+[x['position'] for x in b]
        k = next((k for k in range(1,len(b)) if hist[k] in hist[:k]),None)
        must(k==routes[i,'base']['trigger'])
        entry = {'id':i,'offset':str(g),'wall':t['bump'],'k':k,'arrived':{}}
        cases.append(entry)
        for arm in ARMS:
            r = routes[i,arm]
            steps = r['episode']['steps']
            hit = steps[-1]['position']==goal
            must(r['episode']['seed']==t['seed'] and hit==(r['episode']['status']=='goal') and len(steps)<=8)
            must(steps==b if k is None else steps[:k]==b[:k])
            entry['arrived'][arm] = int(hit)
        if k is None:
            continue
        available, fresh, old, still = [], [], [], []
        for d in DIRS:
            row = forced[i,d]
            first = row['suffix'][0]
            must(row['prefix']==k and first['origin']==hist[k] and first['direction']==d)
            trail = [hist[k]]+[z['position'] for z in row['suffix']]
            must(len(trail)-1+k<=8)
            for pos,z in zip(trail,row['suffix']):
                must(pos==z['origin'] and sum(abs(a-b) for a,b in zip(pos,z['position']))<=1)
            distance = sum(abs(x-y) for x,y in zip(goal,first['position']))
            hit = trail[-1]==goal
            # Success by recorded path; failure proved via orthogonal distance.
            must(hit==(row['status']=='goal')==(distance<=7-k), (i,d))
            if hit:
                available.append(d)
            if first['position'] not in hist[:k+1]:
                fresh.append(d)
            elif first['position']==hist[k]:
                still.append(d)
            else:
                old.append(d)
        must(set(fresh)==set(advice[i]['good']))
        questions = [advice[i]['answers'][a]['input_ids'] for a in ('valid','inverted','word')]
        entry.update(prompt=digest(json.dumps(questions).encode()),feasible=available,fresh=fresh,old=old,still=still,
                     stratum=('none' if not available else 'all' if len(available)==4 else 'sensitive'),
                     direction={},new={},viable={})
        for arm in ARMS:
            step = routes[i,arm]['episode']['steps'][k]
            d = step['direction']
            must(step==forced[i,d]['suffix'][0])
            entry['direction'][arm]=d
            entry['new'][arm]=int(d in fresh)
            entry['viable'][arm]=int(d in available)
            must(entry['viable'][arm] >= entry['arrived'][arm])
        for arm,receiver,donor in [('repair','inverted','valid'),('corrupt','valid','inverted')]:
            row, = [r for r in patches[i]['patch'] if (r['receiver'],r['donor'],r['depth'])==(receiver,donor,24)]
            tops=[d for d,v in row['logits'].items() if v==max(row['logits'].values())]
            must(entry['direction'][arm] == row['action'] and row['action'] in tops)
            entry[arm+'_tops']=tops
        must(entry['direction']['valid']==entry['direction']['repeat'])
    return files,cases


@lru_cache(None)
def clopper_count(n,k):
    """97.5% two-sided interval for a single category using binomial tail inversion."""
    def lower(k):
        if not k:
            return 0.
        l,r=0.,1.
        for _ in range(70):
            p=(l+r)*.5
            tail=sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1))
            if tail<.0125:
                l=p
            else:
                r=p
        return (l+r)*.5
    return lower(k),1-lower(n-k)


def paired(rows,endpoint,a,b):
    n=len(rows)
    inc=[x['id'] for x in rows if x[endpoint][a]>x[endpoint][b]]
    dec=[x['id'] for x in rows if x[endpoint][a]<x[endpoint][b]]
    u,v=len(inc),len(dec)
    p=min(1.,2*sum(comb(u+v,j) for j in range(min(u,v)+1))/2**(u+v))
    gu,gv=clopper_count(n,u),clopper_count(n,v)
    grouped=defaultdict(int)
    for x in rows:
        grouped[x['offset']]+=x[endpoint][a]-x[endpoint][b]
    # Two-sided sensitivity test. One simultaneous sign per displacement.
    tail=sum(abs(sum(k*s for k,s in zip(grouped.values(),signs)))>=abs(u-v)
             for signs in product((-1,1),repeat=len(grouped)))/2**len(grouped)
    return dict(n=n,arm=a,reference=b,endpoint=endpoint,success=sum(x[endpoint][a] for x in rows),
                reference_success=sum(x[endpoint][b] for x in rows),gain=inc,loss=dec,diff=(u-v)/n,
                conservative_ci95=[gu[0]-gv[1],gu[1]-gv[0]],p_exact=p,
                offset_net=dict(grouped),p_cluster_sign=tail)


def analyze(src):
    files,cases=load_rows(src)
    events=[x for x in cases if x['k'] is not None]
    groups=defaultdict(list)
    for x in events:
        groups[x['prompt']].append(x)
    for group in groups.values():
        must(all(all(y[t]==group[0][t] for t in ('new','viable','direction','arrived','offset')) for y in group))
    unique=[v[0] for v in groups.values()]
    sensitive=[x for x in events if x['stratum']=='sensitive']
    pairs=[('valid','base'),('repeat','base'),('repeat','valid'),('repair','inverted'),('corrupt','valid'),
           ('valid','word'),('valid','inverted')]
    tests=[]
    for a,b in pairs:
        for metric in ('new','viable','arrived'):
            if a=='repeat' and metric!='arrived':
                continue
            data=cases if metric=='arrived' else events
            result=paired(data,metric,a,b)
            # Event-only sensitivity analyses never include nontriggered starts.
            result['event_dedup']=paired(unique,metric,a,b)
            result['event_sensitive']=paired(sensitive,metric,a,b)
            if a in ('repair','corrupt'):
                result['untied']=paired([x for x in events if len(x[a+'_tops'])==1],metric,a,b)
            tests.append(result)
    last=0.
    for i,t in enumerate(sorted(tests,key=lambda t:t['p_exact'])):
        last=min(1.,max(last,t['p_exact']*(len(tests)-i)))
        t['holm_local']=last
    r=[x for x in events if x['new']['repair']>x['new']['inverted']]
    diag={'by_stratum':dict(Counter(x['stratum'] for x in events)),
          'newly_fresh_repair_by_stratum':dict(Counter(x['stratum'] for x in r)),
          'repair_viable_gain_without_fresh':[x['id'] for x in events if x['viable']['repair']>x['viable']['inverted'] and not x['new']['repair']],
          'first_step_can_only_return':[x['id'] for x in events if x['feasible'] and set(x['feasible'])<=set(x['old'])],
          'offsets':{g:dict(walls=sorted({x['wall'] for x in cases if x['offset']==g}),
                           arrivals={a:sum(x['arrived'][a] for x in cases if x['offset']==g) for a in ARMS})
                     for g in sorted({x['offset'] for x in cases})}}
    return dict(files=files,tests=tests,diagnostics=diag,
                input_groups={k:[x['id'] for x in v] for k,v in groups.items()},cases=cases)


def fmt(p):
    return f'{p:.4g}'


def report(doc):
    arms=dict(base='原始',valid='正确提示一次',repeat='每次重复提示',inverted='颠倒标注',word='问号',
              repair='正向替换',corrupt='反向替换')
    metric=dict(arrived='到达',new='进新格',viable='仍可达')
    lines=['# 第五轮复核　改变下一步后，是否还来得及？','',
    '从逐键记录、四方向实走分支和方向词分数重建。每次只改变首次重复后的下一键，再用最短路接管，若在八键内到达则记为仍可达。108 个分支中，成功均有实走路径，失败均由剩余正交距离下界证实。到达列单独按模型分支的最终位置判定。','',
    '## 27 次重复中，只有 8 次能靠下一键改变可达性','',
    '14 次走任何方向都仍可达，5 次走任何方向都来不及。余下 8 次，原始选择保留 6 次机会，正确提示保留 2 次，颠倒标注保留 6 次，正向替换保留 7 次。只在 w20 和 w28 两处必须立即折返。','',
    '把正确标注下的第 24 层状态移到颠倒条件，新增 10 次进入新格。其中 9 次即使走任意方向都还来得及，余下 w12 失去可达性。额外保住机会的是另外两局 w20、w28，均因选择了旧格。这三处后续都未到达。反向替换将颠倒条件的状态移到正确条件。','',
    '## 方向与出生墙壁绑定','',
    '八种目标位移各四局，每种只配了一种相邻墙。原始四次成功全部来自 (+3,+1)，相较原始，正确提示使可达变不可达的四局全部来自 (+3,−1)。去掉该组，提示与原始的保留机会数相同。方向、墙壁和模型的方向偏好无法独立归因。','',
    '## 逐项配对','',
    '| 比较 | 终点 | 计数（前 / 后） | 增 / 减 | 差值及保守 95% 区间（百分点） | 精确 p | 组翻转 p |',
    '|---|---|---|---|---|---|---|']
    for x in doc['tests']:
        a,b=x['arm'],x['reference']
        n=x['n']
        lo,hi=x['conservative_ci95']
        lines.append(f"| {arms[a]} 减 {arms[b]} | {metric[x['endpoint']]} | {x['success']} / {x['reference_success']}，共 {n} | {len(x['gain'])} / {len(x['loss'])} | {100*x['diff']:+.1f} [{100*lo:+.1f}, {100*hi:+.1f}] | {fmt(x['p_exact'])} | {fmt(x['p_cluster_sign'])} |")
    lines+=['','每次重复与单次提示的首次动作完全相同，后续仅比较最终到达。进新格与保留机会在 27 个触发点配对，到达在 32 个开局配对。正向替换相对颠倒标注的到达差值为零，宽区间仍允许有实际意义的效应。','',
    '只有 w15 与 w23 的三种方向提示词元完全相同。合并这两处后剩 26 个触发点，有可走新格的 25 个中正向替换仍选中新格 10 次。正向替换后有两处最高分并列，均未选中新格。去并列与去重分别计算，不叠加。','',
    '## 统计假设','',
    '精确 p 是双侧条件 McNemar 检验。区间先分别求配对增益率和损失率的 97.5% 双侧 Clopper–Pearson 界，再用下界减对方上界，按并集界给单个差值至少 95% 覆盖。均视开局为独立同分布抽样，方向配额和近似重复会限制解释。','',
    '组翻转以同一目标位移共用一个正负号，枚举所有组的符号组合，统计净差绝对值不小于观测值的比例。假设各组独立且在零假设下方向对称，仅供敏感性检查，实际处理并未随机分派。表是追加分析，显示原始 p。JSON 另列对此表 17 项的 Holm 校正，未涵盖其他事后分析。','',
    '原始数据摘要、逐局选择、去重、去并列、8 个方向可改变结果的局面及统计见 [paired05.json](paired05.json)。']
    must(len(doc['tests'])==17)
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    src,out=map(Path,sys.argv[1:])
    must(not out.resolve().is_relative_to(src.resolve()))
    doc=analyze(src)
    out.mkdir(exist_ok=True,parents=True)
    for name,content in [('paired05.json',json.dumps(doc,indent=2,ensure_ascii=False,allow_nan=False)+'\n'),
                         ('paired05.md',report(doc))]:
        path=out/name
        if path.exists():
            must(path.read_text()==content,'different existing output '+str(path))
        else:
            with path.open('x') as f:
                f.write(content)
    print('PASS Study 05 paired audit',len(doc['tests']),'contrasts',len(doc['input_groups']),'unique trigger prompts')
