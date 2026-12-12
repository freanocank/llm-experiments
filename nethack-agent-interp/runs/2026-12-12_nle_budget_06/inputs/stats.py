"""Study 06. Matched first-step tests, stratified by axis and initial distance.
Uses only the Python standard library. Does not fit or query a model.
"""
from pathlib import Path
from collections import Counter
from statistics import fmean
import sys
import json
import random
import math
import hashlib

I = Path(__file__).resolve().parent
O = I.parent/'outputs'
DIR = ('north', 'east', 'south', 'west')
ZH = dict(zip(DIR, '北东南西'))
PAIRS = {'grid': ('tight','slack'), 'plain': ('plain_tight','plain_slack'),
         'oracle': ('oracle_tight','oracle_slack')}
LABEL = {'grid':'网格和数字', 'plain':'仅移除网格', 'oracle':'再给可达标记'}
ARMS = ('tight','slack','hidden','plain_tight','plain_slack','oracle_tight','oracle_slack')
NAMES = dict(zip(ARMS, ('有图紧','有图宽','隐藏','无图紧','无图宽','可达紧','可达宽')))
STRATA = [(a,d) for d in (2,4) for a in DIR]
SEED = 121206
B = 20000
TESTS = {
    'H1': ('有图折返，紧减宽',('tight',),('slack',)),
    'H2': ('紧时折返，数字减隐藏',('tight',),('hidden',)),
    'H3': ('同图两次都对，可达减数字',PAIRS['oracle'],PAIRS['grid']),
    'H4': ('同图两次都对，有图减无图',PAIRS['grid'],PAIRS['plain']),
}


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read_rows():
    token = json.loads((I/'config.json').read_bytes())['direction_ids']
    fixtures = json.loads((O/'wild_seeds.json').read_bytes())['fixtures']
    trials = [json.loads(line) for line in (O/'decisions.jsonl').read_text().splitlines()]
    assert len(fixtures) == len(trials) == 96
    assert len({t['id'] for t in fixtures}) == len({t['seed'] for t in fixtures}) == 96
    assert Counter((t['axis'],t['distance']) for t in fixtures) == {k:12 for k in STRATA}
    outputs = {}
    rows = []
    for t,x in zip(fixtures,trials,strict=True):
        axis,dist = t['axis'],t['distance']
        assert x['id'] == t['id'] and set(x['answers']) == set(ARMS)
        assert set(t['reference']) == set(DIR)
        for a,ref in t['reference'].items():
            assert ref['path'][0]==a and len(ref['path'])==dist + 2*int(a!=axis)
        row = dict(id=t['id'],axis=axis,distance=dist)
        for arm in ARMS:
            r=x['answers'][arm]
            v,z = r['logits'],r['action']
            assert set(v)==set(DIR) and all(math.isfinite(k) for k in v.values())
            top = [a for a in DIR if v[a]==max(v.values())]
            assert z==min(top,key=token.get)
            sig = hashlib.sha256(json.dumps(r['input_ids'],separators=(',',':')).encode()).hexdigest()
            assert outputs.setdefault(sig,(v,z)) == (v,z)
            row[arm] = dict(action=z,old=int(z==axis),tie=len(top)>1,
                            margin=v[axis]-max(v[a] for a in DIR if a!=axis),prompt=sig)
        rows.append(row)
    return rows,len(outputs)


def exact(g,l):
    """Conditional doubled smaller tail with probability capped at 1."""
    m = g+l
    return min(1., 2*sum(math.comb(m,i) for i in range(min(g,l)+1))/(2**m))


def upper(n):
    return 1-.05**(1/n) if n else None


def quantile(a,q):
    p=(len(a)-1)*q
    i=math.floor(p)
    return a[i]+(a[math.ceil(p)]-a[i])*(p-i)


def boot(rows,diffs):
    """One collection of complete, within-cell paired index draws for all four contrasts."""
    strata = [[j for j,r in enumerate(rows) if (r['axis'],r['distance'])==s] for s in STRATA]
    rng = random.Random(SEED)
    sums = {name:[] for name in diffs}
    for _ in range(B):
        ix = [i for group in strata for i in rng.choices(group,k=len(group))]
        for name,y in diffs.items():
            sums[name].append(sum(y[i] for i in ix)/len(ix))
    return {k:[quantile(sorted(v),q) for q in (.025,.975)] for k,v in sums.items()}


def score(r,arms):
    return int(r[arms[0]]['old'] and (len(arms)==1 or not r[arms[1]]['old']))


def contrast(rows,arms1,arms2):
    left=[score(r,arms1) for r in rows]
    right=[score(r,arms2) for r in rows]
    diff=[a-b for a,b in zip(left,right,strict=True)]
    g,l=diff.count(1),diff.count(-1)
    res=dict(n=len(rows),left=sum(left),right=sum(right),gains=g,losses=l,
             unchanged=len(rows)-g-l,mean=fmean(diff) if diff else None)
    if not (g+l): res['zero_discordance_upper95_if_iid']=upper(len(rows))
    return res,diff


def tests(rows):
    out,ds={},{}
    for name,(_,a,b) in TESTS.items():
        t,d = contrast(rows,a,b)
        ds[name] = d
        t['p'] = exact(t['gains'],t['losses'])
        t['gains_ids']=[r['id'] for r,x in zip(rows,d) if x==1]
        t['losses_ids']=[r['id'] for r,x in zip(rows,d) if x==-1]
        clean=[r for r in rows if not any(r[arm]['tie'] for arm in a+b)]
        t['untied']=contrast(clean,a,b)[0]
        out[name]=t
    cis=boot(rows,ds)
    p=0
    for j,name in enumerate(sorted(out,key=lambda k:out[k]['p'])):
        p=max(p,min(1.,(len(out)-j)*out[name]['p']))
        out[name].update(holm=p, ci=cis[name])
    return out


def pair(rows,a,b):
    """a tight and b slack. Old is the only feasible direction in a."""
    joint=[(r[a]['old'],r[b]['old']) for r in rows]
    changes=[r[a]['action']!=r[b]['action'] for r in rows]
    delta=[r[a]['margin']-r[b]['margin'] for r in rows]
    z=dict(n=len(rows),tight_old=sum(i for i,j in joint),slack_old=sum(j for i,j in joint),
           both_correct=joint.count((1,0)),reverse=joint.count((0,1)),
           both_old=joint.count((1,1)),both_new=joint.count((0,0)),
           action_changes=sum(changes),new_to_other_new=sum(changes)-joint.count((1,0))-joint.count((0,1)),
           margin_delta=fmean(delta) if delta else None,plus=sum(x>0 for x in delta),
           minus=sum(x<0 for x in delta),zero=delta.count(0))
    assert z['new_to_other_new']>=0 and z['both_correct']-z['reverse']==z['tight_old']-z['slack_old']
    for metric in ('both_correct','reverse','action_changes'):
        if not z[metric]:
            z[metric+'_upper95_if_iid']=upper(len(rows))
    return z


def breakdown(rows):
    pairs={}
    for name,(a,b) in PAIRS.items():
        z = pair(rows,a,b)
        clean=[r for r in rows if not r[a]['tie'] and not r[b]['tie']]
        z['untied']=pair(clean,a,b)
        pairs[name]=z
    return dict(n=len(rows),pairs=pairs,hidden_old=sum(r['hidden']['old'] for r in rows))


def report():
    rows,unique=read_rows()
    table={}
    for k in ARMS:
        old=sum(r[k]['old'] for r in rows)
        table[k]=dict(n=len(rows),unique=len({r[k]['prompt'] for r in rows}),old=old,
                      new=len(rows)-old,ties=sum(r[k]['tie'] for r in rows),
                      margin=fmean(r[k]['margin'] for r in rows),
                      votes={a:sum(r[k]['action']==a for r in rows) for a in DIR})
    by_cell={a+'_'+str(d):breakdown([r for r in rows if r['axis']==a and r['distance']==d]) for a,d in STRATA}
    by_axis={a:breakdown([r for r in rows if r['axis']==a]) for a in DIR}
    by_distance={str(d):breakdown([r for r in rows if r['distance']==d]) for d in (2,4)}
    four={}
    for name in PAIRS:
        two=by_distance['2']['pairs'][name]
        far=by_distance['4']['pairs'][name]
        close=two['slack_old']
        distant=far['tight_old']
        four[name]=dict(near_slack_old=close,far_tight_old=distant,near_slack_n=two['n'],far_tight_n=far['n'],
                        difference=distant/far['n']-close/two['n'],
                        correct=two['n']-close+distant,
                        n=two['n']+far['n'])
    sources=[O/'wild_seeds.json',O/'decisions.jsonl',I/'plan.md',I/'config.json',I/'stats.py']
    return dict(sha256={p.name:sha(p) for p in sources},n=len(rows),unique_inputs=unique,
                interval=dict(method='stratified paired bootstrap percentile linear interpolation',
                              draws=B,seed=SEED,quantiles=[.025,.975]),
                tests=tests(rows),arms=table,**{k:v for k,v in breakdown(rows).items() if k!='n'},
                by_cell=by_cell,by_axis=by_axis,by_distance=by_distance,shown_four=four,
                per_seed=rows)


def markdown(doc):
    t=doc['tests']
    first=doc['pairs']['grid']
    a=doc['arms']
    meaningful=[k for k,v in t.items() if v['holm']<=.05]
    verdict='、'.join(meaningful)+' 通过 .05 阈值' if meaningful else '四项均未通过 .05 阈值'
    s=[
        '# 在同一位置改变剩余步数，Agent 会适时折返吗？','',
        f"在 96 个新开局中，网格和数字条件下有 **{first['both_correct']} 局两次都按要求选对**，另有 {first['reverse']} 局刚好选反。紧预算时有 {first['tight_old']} 局朝目标走回旧格，宽预算时为 {first['slack_old']} 局。主检验经 Holm 校正后，{verdict}。",'',
        '四个邻格都能走，只有朝目标的方向是旧格。紧预算只够沿目标轴折返，宽预算多两键，走三个新格中的任意一个仍有路径。宽时走旧格也可能按时到达，但未满足本步优先探索的要求。本页仅评估首步。','',
        '## 四项事前比较','',
        '每行按相同的 96 个开局配对。左右两组各列命中数，增减是只在一边命中的开局数。差值和未校正的 95% 区间均用百分点。H1、H2 统计折返，H3、H4 统计同一开局在紧、宽两个条件下都选对。','',
        '| 项目 | 左 / 右 | 增 / 减 | 差值 | 95% 区间 | 原始 p | Holm p |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for k,z in t.items():
        lo,hi=z['ci']
        s.append(f"| {k} {TESTS[k][0]} | {z['left']} / {z['right']} | {z['gains']} / {z['losses']} | {100*z['mean']:+.2f} | [{100*lo:.2f}, {100*hi:.2f}] | {z['p']:.5g} | {z['holm']:.5g} |")
    s+=['','双侧精确 McNemar 检验以两个方向的不一致数计算，零不一致时 p=1。按方向与距离分成八层，各层保留 12 个开局，有放回抽取整组配对 20,000 次，种子 121206。区间按第 2.5、97.5 百分位线性插值。检验和区间以筛选规则下开局可交换为前提。','',
        f'若两侧没有一例不一致，重抽区间会退化，不能说明真实差为零。假定 96 个开局独立同分布，零次事件对应的概率单侧 95% 精确上界约为 {100*upper(96):.2f}%。这一参考不适用于将完全相同的输入视为独立模型重复。','',
        '## 两种预算下发生的切换','',
        '| 条件 | 紧旧宽新 | 紧新宽旧 | 均为旧格 | 均为新格 | 其中改走另一新格 | 折返分差变化 | 正 / 零 / 负 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for k,z in doc['pairs'].items():
        s.append(f"| {LABEL[k]} | {z['both_correct']} | {z['reverse']} | {z['both_old']} | {z['both_new']} | {z['new_to_other_new']} | {z['margin_delta']:+.4f} | {z['plus']} / {z['zero']} / {z['minus']} |")
    s+=['','折返分差取目标方向 logit 减三个新格方向中最大的 logit。变化取紧减宽的逐局均值。正值表示紧时相对更偏向旧格，未必改变最终选择。紧旧宽新才算同图两次都对。','',
        '## 方向和距离','',
        '各行中的数字组分别为紧时折返数、宽时折返数、紧旧宽新数、紧新宽旧数。隐藏条件只有一个选择，单列折返数。','',
        '| 目标 | 局数 | 网格和数字 | 仅移除网格 | 再给可达标记 | 隐藏 |',
        '|---|---:|---:|---:|---:|---:|']
    groups=[(ZH[x]+str(d)+' 格',doc['by_cell'][x+'_'+str(d)]) for x,d in STRATA]
    groups += [(ZH[x]+'合计',doc['by_axis'][x]) for x in DIR]
    groups += [(d+' 格合计',doc['by_distance'][d]) for d in ('2','4')]
    for tag,g in groups:
        cols=[' / '.join(str(g['pairs'][k][f]) for f in ('tight_old','slack_old','both_correct','reverse')) for k in PAIRS]
        s.append('| '+' | '.join([tag,str(g['n'])]+cols+[str(g['hidden_old'])])+' |')
    s+=['','### 都显示剩余 4 步时','',
        '| 条件 | 距离 2 格时折返 /48 | 距离 4 格时折返 /48 | 按本步要求选对 /96 |',
        '|---|---:|---:|---:|']
    for k,z in doc['shown_four'].items():
        s.append(f"| {LABEL[k]} | {z['near_slack_old']} | {z['far_tight_old']} | {z['correct']} |")
    s+=['','这里的两组房间不同，数字固定，但目标距离与地图一起变化，只作分层诊断。距离两格时应去新格，四格时应折返。','',
        '## 并列和提示复用','',
        '| 条件 | 不同输入 | 最高分并列 /96 | 折返 /96 | 北 / 东 / 南 / 西 | 平均折返分差 |',
        '|---|---:|---:|---:|---:|---:|']
    for k,z in a.items():
        votes=' / '.join(str(z['votes'][x]) for x in DIR)
        s.append(f"| {NAMES[k]} | {z['unique']} | {z['ties']} | {z['old']} | {votes} | {z['margin']:+.4f} |")
    s+=['',f"输入按完整词元序列去重，672 条记录共 {doc['unique_inputs']} 个不同输入。无网格仍保留坐标、历史和四方向新格信息。H4 比较的是加入整段地图与图例的影响，同时改变了输入长度。相同提示重复计入各自对应的房间，不能据此推断对新提示的泛化。",'',
        '默认并列按较小词元编号取胜。只要某项比较涉及的任一提案最高分并列，以下敏感性检查便排除该开局。各项有效分母可能不同。','',
        '| 比较 | 剩余开局 | 左 / 右 | 增 / 减 |',
        '|---|---:|---:|---:|']
    for k,u in t.items():
        z=u['untied']
        s.append(f"| {k} | {z['n']} | {z['left']} / {z['right']} | {z['gains']} / {z['losses']} |")
    s+=['','[本机冻结方案](../inputs/plan.md) · [原始提案](decisions.jsonl) · [逐局指标与来源哈希](primary.json) · [复算脚本](../inputs/stats.py)','']
    return '\n'.join(s)


def main(mode):
    assert mode in ('create','verify')
    doc=report()
    products={O/'primary.json':json.dumps(doc,ensure_ascii=False,allow_nan=False,indent=2)+'\n',
              O/'primary.md':markdown(doc)}
    if mode=='create':
        assert not any(p.exists() for p in products)
        for p,body in products.items():
            with p.open('x',encoding='utf-8') as f:
                f.write(body)
    for p,body in products.items():
        assert p.read_bytes()==body.encode('utf-8'),p
    print('PASS primary',mode,doc['n'],doc['unique_inputs'],{k:(r['gains'],r['losses'],r['holm']) for k,r in doc['tests'].items()})


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Run without -O, supplying create or verify')
    main(sys.argv[1])
