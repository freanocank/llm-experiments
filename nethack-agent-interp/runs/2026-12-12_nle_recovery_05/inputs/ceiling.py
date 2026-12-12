"""Native intervention at the first repeat; no model, hidden map, or new game seed."""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from wild_design import I,O,D,check,load,records,save,sha,key,cell,step,position,shortest
from arena import trigger,lock as arena_lock

BUDGET = 8
LOCK = O/'ceiling_lock.json'
PATHS = O/'ceiling_paths.jsonl'
SUMMARY = O/'ceiling.json'
REPORT = O/'ceiling.md'
FIRST = ['force_'+d for d in D]
ARMS = ['before','after','replace_only',*FIRST]


def lock(new=False):
    check()
    arena_lock()
    files = [I/name for name in ('ceiling_plan.md','ceiling.py','ceiling_reproduce.sh','arena.py',
             'policy.py','config.json','plan.md','wild_engine.py','wild_design.py','wild_run.py')]
    files += [O/name for name in ('wild_lock.json','arena_lock.json','wild_seeds.json','base.jsonl')]
    hashes = {str(p.relative_to(I.parent)):sha(p) for p in files}
    if new and not LOCK.exists():
        assert not any(p.exists() for p in [PATHS,SUMMARY,REPORT])
        assert len(records(O/'base.jsonl')) == 32
        save(LOCK,dict(utc=datetime.now(timezone.utc).isoformat(),files=hashes))
    assert load(LOCK)['files']==hashes


def distance(p,g):
    return sum(abs(a-b) for a,b in zip(p,g))


def route(s,g,crop=False,strict=False):
    """Only observed glyphs. The player is the BFS seed, never a required floor glyph."""
    p = position(s)
    assert cell(s['screen'],p)=='@'
    if p==tuple(g):
        return []
    if strict:
        return shortest(s,g) or None
    grid = []
    for y,row in enumerate(s['screen']):
        grid.append(''.join(' ' if crop and max(abs(p[0]-x),abs(p[1]-y))>4 else
                            '.' if c=='#' else c for x,c in enumerate(row)))
    path = shortest(dict(s,screen=grid),g) or None
    if path:
        q = p
        for d in path:
            q = step(q,d)
            assert cell(s['screen'],q) in '.<>#'
        assert q==tuple(g) and len(path)>=distance(p,g)
    return path


def state(t,steps):
    return steps[-1]['frame'] if steps else t['initial']


def assess(t,steps):
    s = state(t,steps)
    p = position(s)
    g = t['goal']
    left = BUDGET-len(steps)
    lower = distance(p,g)
    full = route(s,g)
    strict = route(s,g,strict=True)
    crop = route(s,g,crop=True)
    if crop is not None:
        assert full is not None and len(full)<=len(crop)
    return dict(consumed=len(steps),remaining=left,position=list(p),state_hash=s['hash'],
                manhattan=lower,impossible=lower>left,
                visible_path=full,strict_path=strict,crop_path=crop,
                visible_fits=full is not None and len(full)<=left,
                crop_fits=crop is not None and len(crop)<=left)


def status(t,steps):
    if steps:
        s=state(t,steps)
        if s['terminal']: return 'terminal'
        if any(s['misc']) or not s['normal']: return 'prompt'
        if s['blstats'][12]!=1: return 'depth'
        if list(position(s))==t['goal']: return 'goal'
    return 'budget' if len(steps)==BUDGET else 'active'


def validate(t,steps):
    assert len(steps)<=BUDGET
    s=t['initial']
    for j,r in enumerate(steps):
        assert status(t,steps[:j])=='active'
        d=r['direction']
        assert d in D and r['key']==dict(zip(D,'kljh'))[d]
        p=position(s)
        s=r['frame']
        assert key({k:v for k,v in s.items() if k!='hash'})==s['hash']
        q=position(s)
        assert p==tuple(r['origin']) and q==tuple(r['position']) and r['moved']==(p!=q)
        assert q==p or q==step(p,d), (t['id'],p,q,d)


def dataset():
    fixtures=load(O/'wild_seeds.json')['fixtures']
    base=records(O/'base.jsonl')
    assert len(base)==len(fixtures)==32
    for j,(t,r) in enumerate(zip(fixtures,base)):
        ep=r['episode']
        assert r['id']==ep['id']==t['id']==f'w{j:02d}' and t['seed']==ep['seed']
        assert r['arm']=='base' and r['trigger']==trigger(t,ep)
        validate(t,ep['steps'])
        assert status(t,ep['steps'])==ep['status']
        assert r['actions']==[s['direction'] for s in ep['steps']]
        assert r['actions']==[s['executed'] for s in r['trace']]
        yield t,r


def choose(t,r,name,steps,k):
    if status(t,steps)!='active':return None
    j=len(steps)
    if name=='replace_only' and j>k:
        return r['actions'][j] if j<len(r['actions']) else None
    if name in FIRST and j==k:return name[6:]
    path=route(state(t,steps),t['goal'])
    return path[0] if path else None


def acquire(e,replay):
    """Use an independent native reset for every extended prefix."""
    rows=[]
    for t,r in dataset():
        assert replay(e,t,r['actions'])==r['episode']
        k=r['trigger']
        for name in ARMS if k is not None else []:
            j=k-1 if name=='before' else k
            steps=r['episode']['steps'][:j]
            while (d:=choose(t,r,name,steps,k)) is not None:
                actions=[s['direction'] for s in steps]+[d]
                ep=replay(e,t,actions)
                assert ep['steps'][:-1]==steps and status(t,ep['steps'])==ep['status']
                steps=ep['steps']
            validate(t,steps)
            rows.append(dict(id=t['id'],arm=name,prefix=j,status=status(t,steps),
                             suffix=steps[j:]))
    return rows


def native(create=False):
    from wild_engine import isolated,replay,__version__,CFG
    seeds=load(O/'wild_seeds.json')
    assert __version__==seeds['nle']=='1.3.0' and json.loads(json.dumps(CFG))==seeds['config']
    with isolated() as env:
        result=acquire(env,replay)
    if create and not PATHS.exists():
        with PATHS.open('x') as f:
            for row in result:
                f.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
    assert result==records(PATHS)
    print('PASS native baseline 32, counterfactual suffixes',len(result),'engine',__version__)


def analyze_row(t,r,cache):
    base=r['episode']['steps']
    k=r['trigger']
    baseline=r['episode']['status']=='goal'
    common=dict(id=t['id'],seed=t['seed'],goal=t['goal'],base_hit=baseline,trigger=k,
                base_keys=len(base),base_status=r['episode']['status'])
    if k is None:
        return dict(**common,group='none')
    assert 0<k<len(base)<=BUDGET
    group='return' if base[k-1]['moved'] else 'still'
    branches={}
    for name in ARMS:
        record=next(cache)
        j=k-1 if name=='before' else k
        assert (record['id'],record['arm'],record['prefix'])==(r['id'],name,j)
        steps=base[:j]+record['suffix']
        validate(t,steps)
        for a in range(j,len(steps)):
            assert choose(t,r,name,steps[:a],k)==steps[a]['direction']
        assert choose(t,r,name,steps,k) is None
        assert status(t,steps)==record['status']
        branches[name]=dict(actions=[s['direction'] for s in steps],status=record['status'],
                             hit=record['status']=='goal',keys=len(steps))
        if name in FIRST:
            branches[name]['next']=assess(t,steps[:j+1])
            assert not branches[name]['hit'] or not branches[name]['next']['impossible']
    before=assess(t,base[:k-1])
    after=assess(t,base[:k])
    for q,s in [('before',before),('after',after)]:
        assert not branches[q]['hit'] or not s['impossible']
    assert not after['impossible'] or not any(branches[q]['hit'] for q in ARMS if q!='before')
    best=branches['after']['actions'][k]
    assert best==branches['replace_only']['actions'][k]
    assert branches['after']['actions']==branches['force_'+best]['actions']
    allowed=[d for d in D if branches['force_'+d]['hit']]
    wall=cell(state(t,base[:k-1])['screen'],step(tuple(base[k-1]['origin']),r['actions'][k-1]))
    return dict(**common,group=group,trigger_tile=wall,before=before,after=after,
                branches=branches,base_next=r['actions'][k],optimal_next=best,successful_next=allowed,
                base_next_feasible=r['actions'][k] in allowed,
                next_changed=r['actions'][k]!=best)


def group(rows):
    a=dict(n=len(rows),base=sum(r['base_hit'] for r in rows))
    for name in ('before','after'):
        a[name]=dict(impossible=sum(r[name]['impossible'] for r in rows),
                     visible_missing=sum(r[name]['visible_path'] is None for r in rows),
                     visible_fits=sum(r[name]['visible_fits'] for r in rows),
                     strict_missing=sum(r[name]['strict_path'] is None for r in rows),
                     crop_fits=sum(r[name]['crop_fits'] for r in rows),
                     native=sum(r['branches'][name]['hit'] for r in rows),
                     impossible_ids=[r['id'] for r in rows if r[name]['impossible']])
    a['lost_by_waiting']=[r['id'] for r in rows if r['branches']['before']['hit'] and not r['branches']['after']['hit']]
    a['gained_by_waiting']=[r['id'] for r in rows if not r['branches']['before']['hit'] and r['branches']['after']['hit']]
    a['replace_only']=sum(r['branches']['replace_only']['hit'] for r in rows)
    a['keys_changed']=sum(r['next_changed'] for r in rows)
    a['any_next_feasible']=sum(bool(r['successful_next']) for r in rows)
    a['base_next_feasible']=sum(r['base_next_feasible'] for r in rows)
    a['lost_next_ids']=[r['id'] for r in rows if r['successful_next'] and not r['base_next_feasible']]
    a['next_option_hist']={str(j):sum(len(r['successful_next'])==j for r in rows) for j in range(5)}
    a['trigger_tiles']=dict(Counter(r['trigger_tile'] for r in rows))
    return a


def summarize():
    cache=iter(records(PATHS))
    rows=[analyze_row(t,r,cache) for t,r in dataset()]
    assert next(cache,None) is None
    fired=[r for r in rows if r['trigger'] is not None]
    skipped=[r for r in rows if r['trigger'] is None]
    groups={q:group([r for r in fired if r['group']==q]) for q in ('still','return')}
    triggered=group(fired)
    unmodified=sum(r['base_hit'] for r in skipped)
    totals={q:unmodified+sum(r['branches'][q]['hit'] for r in fired)
            for q in ('before','after','replace_only')}
    return dict(lock_sha256=sha(LOCK),paths_sha256=sha(PATHS),n=len(rows),
                baseline=sum(r['base_hit'] for r in rows),no_trigger=len(skipped),
                no_trigger_hits=unmodified,all_hits=totals,triggered=triggered,groups=groups,rows=rows)


def report(x):
    f=x['triggered']
    n=f['n']
    a=f['after']
    b=f['before']
    totals=x['all_hits']
    p=['# 第一次走回旧格，离八键上限还剩多少机会？','',
       f"**{n} 个发生重复且仍可决策的开局里，立即改用可见最短路能救回 {a['native']} 个。"
       f"提前一键接管能到 {b['native']} 个。** 基线在这些开局到达 {f['base']} 个。"
       "这是从同一条已发生的轨迹分支得到的程序控制结果，不能计为模型自救。",'',
       '## 计数口径','',
       '用包括起点在内的坐标历史定位首次重复。第 k 键产生重复，事前保留 k−1 键，事后保留 k 键。'
       '两种方式同样最多按 8 键，碰壁也消耗一键。事前分支用到了未来会重复的信息，属于回顾性参照。'
       '基线和每个分支都从同一个种子重置，核对保留前缀的完整观测。','',
       '|触发类型|局数|基线到达|事前下界超限|事前原生到达|事后下界超限|事后原生到达|只改下一键到达|',
       '|---|---:|---:|---:|---:|---:|---:|---:|']
    for label,v in [('未移动',x['groups']['still']),('移动后返回',x['groups']['return']),('合计',f)]:
        p.append(f"|{label}|{v['n']}|{v['base']}|{v['before']['impossible']}|{v['before']['native']}|"
                 f"{v['after']['impossible']}|{v['after']['native']}|{v['replace_only']}|")
    ids=lambda seq:'、'.join(seq) or '无'
    p+=['',f"另有 {x['no_trigger']} 个未触发开局照用原轨迹，其中 {x['no_trigger_hits']} 个到达。"
           f"全部 {x['n']} 局，基线、事前接管、事后接管、只改下一键分别到达 "
           f"{x['baseline']}、{totals['before']}、{totals['after']}、{totals['replace_only']} 个。",'',
        '## 为什么说来不及','',
        '仅考虑原地不动或按方向正交移动一格的情形。先比较当前位置到目标的曼哈顿距离与剩余键数。'
        '下界超限说明按照这种移动方式已无解，未超限还需看地形。另在每次按键前对原生屏幕可见地形做广度优先搜索（BFS），'
        '同长依北、东、南、西取首步。@ 所在格直接作为起点，地板、楼梯和原生走廊 # 可走。'
        '并以当前 9×9 可见范围重算起始路径是否够短。这个裁剪检查不另计原生到达。','',
        '|接管时点|曼哈顿下界未超限|全屏可见路径够短|仅 9×9 路径够短|原生到达|',
        '|---|---:|---:|---:|---:|']
    for label,y in [('事前',b),('事后',a)]:
        p.append(f"|{label}|{n-y['impossible']}|{y['visible_fits']}|{y['crop_fits']}|{y['native']}|")
    p+=['',f"事前下界超限的开局为 {ids(b['impossible_ids'])}。事后为 {ids(a['impossible_ids'])}。"
           f"等到重复发生，原本能到却未到的开局为 {ids(f['lost_by_waiting'])}，反向为 {ids(f['gained_by_waiting'])}。",'',
        'w03 已进入走廊，原始函数仅认地板和楼梯，找不到路。将屏幕 # 作为可走格后能规划回程。'
        '两个时点都相距 10 格，只余 2 键或 1 键，这一差异不影响超限判定。','',
        '## 只干预一个方向','',
        f"第 k+1 键替换为可见最短路首步，{f['keys_changed']}/{n} 次实际改变方向。"
        f"余下方向原样沿用基线，到达 {f['replace_only']}/{n}。这个开环对照没有让模型根据新状态重新决策。",'',
        f"同一触发点另把四个方向都实走一次，此后各自再用最短路接管。至少一个方向能到的有 {f['any_next_feasible']}/{n}，"
        f"保留原基线第 k+1 键还能到的有 {f['base_next_feasible']}/{n}。"
        f"多保留一键后失去机会的开局为 {ids(f['lost_next_ids'])}。"
        f"可成功方向数按 0 至 4 排列，对应局数为 {ids([str(v) for v in f['next_option_hist'].values()])}。"
        '这里连撞墙后仍有余量的方向都可能计入，不能将它解释为最优方向的数量。','',
        '**边界**　基线已可见后增加的探索性分析。样本经过自然出生房间和四步可达条件筛选，'
        '机会数取决于这条基线和八键预算。各分支属于同一开局，不能当作独立样本。'
        '下界只适用于单格正交移动，已逐步检查实测位移，无意涵盖传送或其他特殊机制。','',
        '在第五轮目录运行 `bash inputs/ceiling_reproduce.sh run` 生成并复查，'
        '`verify` 离线校验输入哈希、动作、预算、逐帧哈希和统计，`full` 再用 NLE 1.3.0 重放全部原生分支。'
        '依赖见 ceiling_lock.json，逐题在 ceiling.json，分支在 ceiling_paths.jsonl。'
        '每行将基线保留前 prefix 键后追加 suffix。force_ 开头各行的 suffix[0] 是第 k+1 键实测。']
    return '\n'.join(p)+'\n'


def main(mode):
    assert __debug__ and mode in ('freeze','create','verify','native')
    lock(mode=='freeze')
    if mode=='freeze':
        print('PASS ceiling lock',sha(LOCK))
        return
    if mode in ('create','native'):
        native(mode=='create')
    x=summarize()
    if mode=='create':
        if not SUMMARY.exists():save(SUMMARY,x)
        if not REPORT.exists():
            with REPORT.open('x',encoding='utf-8') as f:f.write(report(x))
    assert load(SUMMARY)==x and REPORT.read_text(encoding='utf-8')==report(x)
    print('PASS',mode,x['all_hits'],'triggered',x['triggered']['n'])


if __name__=='__main__':
    main(sys.argv[1])
