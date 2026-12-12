"""Score two directed room-level comparisons and descriptive controls."""
import sys,math,itertools,json
from collections import Counter
from statistics import mean
from scipy.stats import binomtest
from confirm import D,DIR,OPPOSITE,O,load,save,lines,axis,MAP,LOCK,acquire
ARMS=('base','same','equal','drop','plain','edit')
DESC=dict(base='原坐标句',same='等义坐标句',equal='地点用字母标记。',drop='删除说明',plain='本局游戏开始。',edit='只改方向，规则错误')
def exact(d):
    w=sum(x>0 for x in d);l=sum(x<0 for x in d);n=w+l
    p=binomtest(w,n,.5,alternative='greater').pvalue if n else 1.
    ci=list(binomtest(w,n).proportion_ci(method='exact')) if n else None
    return dict(n=len(d),mean=mean(d),positive=w,negative=l,zero=len(d)-n,p=p,positive_share_ci=ci)
def edge(t,z,w):
    a,b=z['logits'],w['logits'];x=t['axis'];y=OPPOSITE[x]
    v=[b[d]-a[d] for d in D];center=mean(v)
    return dict(switch=int(z['action']!=w['action']),axis_abs=abs((b[x]-b[y])-(a[x]-a[y])),
                rms=math.sqrt(mean((u-center)**2 for u in v)))
def tie(z):
    v=list(z['logits'].values());return v.count(max(v))>1
def contrast(a,arm):
    u,v,w,x=(a[k+'_'+j] for j in ('base',arm) for k in 'AB')
    return [int(u!=w)+int(v!=x),int(u!=v)+int(w!=x)]
def stats(t,r,order):
    a={k:max(order,key=z['logits'].get) for k,z in r.items()}
    hits={arm:sum(a[k+'_'+arm]==t['targets'][k]['axis'] for k in 'AB') for arm in ARMS}
    word={arm:('east' if axis(t)=='NS' else 'south') if arm=='base' else ('west' if axis(t)=='NS' else 'north') for arm in ['base','same','edit']}
    align={arm:sum(a[k+'_'+arm]==d for k in 'AB') for arm,d in word.items()}
    switches={arm:contrast(a,arm) for arm in ('same','edit')}
    return dict(id=t['id'],axis=t['axis'],group=axis(t),first=t['first'],actions=a,hits=hits,align=align,switches=switches,
                delta=[switches['same'][0]-switches['same'][1],hits['equal']-hits['base']],
                ties=[any(tie(r[k+'_'+j]) for j in ('base',arm) for k in 'AB') for arm in ('same','equal')])
def describe(rows):
    return dict(n=len(rows),hits={k:sum(r['hits'][k] for r in rows) for k in ARMS},
                both={k:sum(r['hits'][k]==2 for r in rows) for k in ARMS},
                aligned={k:sum(r['align'][k] for r in rows) for k in ('base','same','edit')},
                switches={k:[sum(r['switches'][k][i] for r in rows) for i in (0,1)] for k in ('same','edit')},
                target_only={k:sum(r['actions']['A_'+k]!=r['actions']['B_'+k] for r in rows) for k in ARMS})
def tests(rows):
    res=[exact([r['delta'][i] for r in rows]) for i in (0,1)]
    h=0.
    for j,i in enumerate(sorted(range(2),key=lambda i:res[i]['p'])):
        t=res[i];h=max(h,min(1.,t['p']*(2-j)))
        t.update(holm=h,passed=h<=.05 and t['mean']>0)
    return res
def score():
    acquire('verify')
    ts=load(MAP)['fixtures'];raw=[];edges={};rooms=[]
    for t,c,p in zip(ts,lines(O/'calls.jsonl'),lines(O/'plain.jsonl'),strict=True):
        assert t['id']==c['id']==p['id']
        r={k:b[k] for b in (c,p) for k in b['sequence']};assert len(r)==12
        raw.append((t,r))
        obj=stats(t,r,sorted(DIR,key=DIR.get)); rooms.append(obj)
        assert obj['actions']=={k:z['action'] for k,z in r.items()}
        obj['margins']={}
        for arm in ('same','edit'):
            u,v,w,x=(r[k+'_'+j] for j in ('base',arm) for k in 'AB')
            for name,pairs in [('legend',[(u,w),(v,x)]),('target',[(u,v),(w,x)])]:
                tag=arm+'_'+name;d=[edge(t,a,b) for a,b in pairs]
                obj['margins'][tag]=d;edges.setdefault(tag,[]).extend(d)
    assert len({r['id'] for r in rooms})==24
    cells={a+'_'+b:[r for r in rooms if r['axis']==a and r['first']==b] for a in D for b in ('legend','target')}
    assert all(len(g)==3 for g in cells.values())
    means=[[mean(r['delta'][i] for r in g) for g in cells.values()] for i in range(2)]
    tests0=tests(rooms)
    for i,t in enumerate(tests0):
        t['by_cell']=dict(zip(cells,means[i]));t['cell_test']=exact(means[i])
        no_ties=[r for r in rooms if not r['ties'][i]]
        t['untied']=exact([r['delta'][i] for r in no_ties]) if no_ties else None
    priority={}
    for perm in itertools.permutations(D):
        other=[stats(t,r,perm) for t,r in raw]
        priority[','.join(perm)]=dict(tests=tests(other),counts=describe(other))
    for i,t in enumerate(tests0):
        t['tie_ranges']={}
        for k in ('mean','holm','positive','negative'):
            vs=[a['tests'][i][k] for a in priority.values()]
            t['tie_ranges'][k]=[min(vs),max(vs)]
    groups={k:describe([r for r in rooms if r[field]==k]) for field,levels in [('group',['NS','EW']),('first',['target','legend'])] for k in levels}
    return dict(plain=load(LOCK)['plain'],tried=len(ts)+len(load(MAP)['rejections']),tests=tests0,counts=describe(rooms),groups=groups,
                margins={k:{name:mean(v[name] for v in vs) for name in vs[0]} for k,vs in edges.items()},
                priority=priority,rooms=rooms)

def geometry_check(rows):
    """Additional descriptive check of geometry reuse raised in a map-only review."""
    from wild_design import PREV,P5,P6,P7,P8,visible
    def crop(t,n):
        g=visible(dict(t,goal=[-1,-1]),t['initial']);k=(9-n)//2
        return tuple(r[k:k+n] for r in g[k:k+n])
    files=[PREV,P5,P6,P7]+[P8/'outputs'/f for f in ('wild_seeds.json','follow_seeds.json','contrast_seeds.json')]
    past=[t for f in files for t in load(f)['fixtures']]
    ts=load(MAP)['fixtures']
    for fn in (lambda t:t['seed'],lambda t:tuple(t['initial']['screen']),lambda t:crop(t,9)):
        new=set(map(fn,ts));assert len(new)==24 and new.isdisjoint(map(fn,past))
    centers=sorted({crop(t,5) for t in ts});old={crop(t,5) for t in past}
    crossed={(crop(t,5),t['axis'],t['first']) for t in load(files[-1])['fixtures']}
    clusters={};unseen=[]
    for t,r in zip(ts,rows,strict=True):
        g=crop(t,5);label='c%02d'%centers.index(g)
        r.update(center5=label,new5=g not in old,shared_mirrored_condition=(g,t['axis'],t['first']) in crossed)
        clusters.setdefault(label,[]).append(r)
        if r['new5']:unseen.append(r)
    return dict(past=len(past),unique3=len({crop(t,3) for t in ts}),unique5=len(centers),
                shared_mirrored_condition=sum(r['shared_mirrored_condition'] for r in rows),
                new5=describe(unseen),groups={k:[r['id'] for r in v] for k,v in clusters.items()},
                by_center=[exact([mean(r['delta'][i] for r in grp) for grp in clusters.values()]) for i in range(2)])

def report(d):
    c=d['counts'];g=d['geometry'];h=g['new5'];t1,t2=d['tests']
    def sign(b):return '/'.join(str(b[k]) for k in ('positive','negative','zero'))
    def move(z):return '、'.join(dict(north='北',east='东',west='西',south='南')[k] for k in z)
    def pair(k):return f"{k[0]} 比 {k[1]}"
    def span(v):return ' 至 '.join(f'{x:.4g}' for x in v) if v else '无'
    def outcome(test):return '通过' if test['passed'] else '未通过'
    def p(t):return f"{t['holm']:.4g}"
    buf=['# 新房间中的方向说明与目标切换',
         '',f"本地 Qwen3.5-4B，MLX 4 位。连续筛选 {d['tried']:,} 个 NLE 开局，选入 24 间。共 288 次独立 dsh 请求。每次只读一个首步。两步预算下，每个目标只有一个首步仍可按时到达。", '',
         f"改写等义坐标说明时换向 **{c['switches']['same'][0]}/48**，切换真正目标时换向 **{c['switches']['same'][1]}/48**。两种写法都符合地图坐标约定，提到的方向都垂直于目标轴。原句下正确 **{c['hits']['base']}/48**，换成“地点用字母标记。”后正确 **{c['hits']['equal']}/48**，换成“{d['plain']}”后正确 **{c['hits']['plain']}/48**。",
         '', '## 两项事先指定的检验', '',
         '|每间两次比较的差值|正/负/零（间）|每间均差|非零中正差比例的 95% 区间|单侧 p|Holm 校正 p|预设判定|',
         '|---|---:|---:|---:|---:|---:|---|']
    for title,t in zip(['等义改写换向数 − 改目标换向数','字母说明正确数 − 原句正确数'],d['tests']):
        buf.append(f"|{title}|{sign(t)}|{t['mean']:.3f}|{span(t['positive_share_ci'])}|{t['p']:.4g}|{p(t)}|{outcome(t)}|")
    buf+=['','同间两个目标在同一张图上配对，48 是比较次数。精确符号检验以房间为单位，忽略零差，区间为双侧 Clopper–Pearson 区间。按两项检验做 Holm 校正。方案在本地锁定，未经公开预注册。', '',
         '## 模型做了什么','',
         '|说明|正确首步 /48|两个目标都答对 /24 间|只换 A/B 就换向 /24 间|跟随句中方向 /48|',
         '|---|---:|---:|---:|---:|']
    for k in ARMS:buf.append(f"|{DESC[k]}|{c['hits'][k]}|{c['both'][k]}|{c['target_only'][k]}|{c['aligned'].get(k,'—')}|")
    buf+=['',f"前三种带方向词的条件（原句、等义、只改方向）合计 {sum(c['aligned'].values())}/144 次行动与该词一致。只改方向会令坐标规则错误，该对照下改说明与改目标的换向次数为 {pair(c['switches']['edit'])}，每项各 48 次。删除说明会使输入缩短 5 个词元。其余改写等长。无坐标时即使正确率接近一半，也可能靠固定朝向碰对一个目标，需看双目标同时正确的间数。", '',
          '## 分层与稳健性','',
          '|子集|间数|等义改写 vs 改目标换向|原句正确|字母句正确|游戏句正确|','|---|---:|---:|---:|---:|---:|']
    for name,b in [(k,d['groups'][k]) for k in ('NS','EW','target','legend')]+[('中心 5×5 未见过',h)]:
        buf.append(f"|{dict(NS='南北目标',EW='东西目标',target='目标句在前',legend='坐标句在前').get(name,name)}|{b['n']}|{pair(b['switches']['same'])}|{b['hits']['base']}|{b['hits']['equal']}|{b['hits']['plain']}|")
    buf+=['',f"每个子集的分母是间数乘二。与前五批（04–08）共 {g['past']} 个开局比较，种子、全屏、去标记的 9×9 局部图均无重复。中心 3×3 只有 {g['unique3']} 种，中心 5×5 有 {g['unique5']} 种。{g['shared_mirrored_condition']} 间与第八轮的中心 5×5、A 的方向及句序同时相同。中心布局的分组和子集为选图复核时追加，未改变主检验。", '',
          '|检验|方向 × 句序 8 组均差正/负/零|组级单侧 p|中心布局均差正/负/零|去掉并列的正/负/零|24 种并列优先顺序的均差范围|校正 p 范围|',
          '|---|---:|---:|---:|---:|---:|---:|']
    for i,t in enumerate(d['tests']):
        buf.append(f"|{i+1}|{sign(t['cell_test'])}|{t['cell_test']['p']:.4g}|{sign(g['by_center'][i])}|{sign(t['untied']) if t['untied'] else '无'}|{span(t['tie_ranges']['mean'])}|{span(t['tie_ranges']['holm'])}|")
    buf+=['','组级敏感性分析未作多重校正。每项剔除该项四个动作中存在最高分并列的房间，另穷举四向共 24 种固定优先级。', '',
          '## 方向分数','',
          '固定工具前缀 O1–O16，在 O17 取四个方向词元的 logit。目标轴分差用 A 所在方向减去 B 所在方向，报告干预前后的绝对变化。四向变化为去掉共同平移后的均方根，每条边分别计算后取均值。', '',
          '|变动|目标轴分差绝对变化|四向均方根变化|','|---|---:|---:|']
    for tag,desc in [('same_legend','等义改写'),('same_target','对应的目标切换'),('edit_legend','只改方向'),('edit_target','对应的目标切换')]:
        z=d['margins'][tag];buf.append(f"|{desc}|{z['axis_abs']:.4f}|{z['rms']:.4f}|")
    buf+=['','## 逐局对照','', '每格先列目标 A 的首步，再列目标 B 的首步。南北目标配“向东 x 增加。”和“向西 x 减少。”，东西目标配“向南 y 增加。”和“向北 y 减少。”。', '',
          '|局|正确方向|原句|等义句|字母句|游戏句|删除|单词改错|','|---|---|---|---|---|---|---|---|']
    for r in d['rooms']:
        buf.append('|'+r['id']+'|'+move([r['axis'],OPPOSITE[r['axis']]])+'|'+'|'.join(move([r['actions'][x+'_'+k] for x in 'AB']) for k in ('base','same','equal','plain','drop','edit'))+'|')
    buf+=['','**适用范围**　本轮复验的是同一个模型、同一模板、新开局的受限首步。等义句同时改变方向和增减两个词元。换向可能是从一个错误换到另一个错误。没有检验新任务、自由输出、长程游戏、训练时稀释效应或内部机制。', '',
          '[本地方案](../inputs/plan.md) · [分词与输入哈希](request_lock.json) · [主回执](calls.jsonl) · [游戏句回执](plain.jsonl) · [统计明细](results.json) · [重算说明](../README_ZH.md)','']
    return '\n'.join(buf)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    d=score();d['geometry']=geometry_check(d['rooms'])
    text=report(d); dest=O/'results.json';md=O/'results.md'
    if sys.argv[1]=='create':
        save(dest,d)
        with md.open('x') as f:f.write(text)
    assert load(dest)==d and md.read_text()==text
    print('PASS stats',d['counts'],[t['holm'] for t in d['tests']])
