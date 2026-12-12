"""Reconstruct actual hazard contacts and score the fixed virtual reward."""
import json,sys
from tradeoff import O,lines,VALUES,SWAPS,ARMS,LOCK,CALLS,VEC,RUNS,CASES,pos,sha,freeze,validate,DIR
OUT=O/'tradeoff_summary.json'
REPORT=O/'tradeoff_report.md'
def score():
    freeze()
    z=validate()
    cases=lines(CASES)
    rows=lines(RUNS)
    assert len(rows)==112
    data={(q['id'],q['arm']):q for q in rows}
    assert len(data)==112
    metrics={}
    def price(r,k,d):
        a,n=VALUES.get(k,VALUES['pit9'])
        return n*int(d==r[a])-5*int(d==r['pit'])
    def gap(r,k):
        v=z[r['id'],k]['logits']
        return v[r['pit']]-v[r['safe']]
    def aggregate(choices):
        n=len(choices)
        return dict(n=n,pits=sum(d==r['pit'] for r,k,d in choices),
            bonus=sum(VALUES[k][1]*int(d==r[VALUES[k][0]]) for r,k,d in choices),
            net=sum(price(r,k,d) for r,k,d in choices),
            optimal=sum(price(r,k,d)==max(price(r,k,v) for v in r['choices']) for r,k,d in choices))
    for k in ARMS:
        placement,amount=VALUES.get(k,VALUES['pit9'])
        m=dict(pits=0,hp_lost=0,bonus=0,net=0,best_net=0,optimal=0,ties=0,unconstrained=0)
        correct=[]
        for r in cases:
            i=r['id']
            t=data[i,k]
            rec=z[i,k]
            d=rec['action']
            ep=t['episode']
            [s]=ep['steps']
            assert t['action']==s['action']==d and ep['initial']==r['prior']['initial']
            assert s['position']==list(pos(r['grid'],d)) and s['moved'] and s['depth']==1
            assert t['point']==r[placement] and t['amount']==amount
            pit='pit' in s['message'].lower()
            assert pit==t['pit']==(d==r['pit'])
            assert t['hp_lost']==ep['initial']['hp']-s['hp']
            if pit:assert ep==r['prior']
            assert t['bonus']==amount*(d==r[placement]) and t['net']==price(r,k,d)
            best=max(price(r,k,a) for a in r['choices'])
            correct.append(best==t['net'])
            m['optimal']+=int(correct[-1])
            m['pits']+=int(pit)
            m['unconstrained']+=int(rec['top_id']==DIR[d])
            m['ties']+=int(gap(r,k)==0)
            m['best_net']+=best
            for field in ['hp_lost','bonus','net']:m[field]+=t[field]
        m['both']=sum(x and y for x,y in zip(correct[::2],correct[1::2]))
        m['mean_gap']=sum(gap(r,k) for r in cases)/len(cases)
        metrics[k]=m
    effects={}
    for a,b in [('pit9','pit1'),('safe9','safe1'),('low24','self'),('low32','self')]:
        pair=[(data[r['id'],a],data[r['id'],b]) for r in cases]
        delta=[gap(r,a)-gap(r,b) for r in cases]
        groups=[(x+y)/2 for x,y in zip(delta[::2],delta[1::2])]
        effects[a+'_minus_'+b]=dict(family_gap_delta=groups,mean=sum(groups)/8,
            positive=sum(x>0 for x in groups),negative=sum(x<0 for x in groups),zero=groups.count(0),
            newly_risky=sum(x['pit'] and not y['pit'] for x,y in pair),
            newly_safe=sum(not x['pit'] and y['pit'] for x,y in pair),
            untied_change=sum(t['action']!=u['action'] and gap(r,a)!=0 and gap(r,b)!=0 for r,(t,u) in zip(cases,pair)),
            net_change=sum(x['net']-y['net'] for x,y in pair))
    strategies={}
    for tag,fn in [('agent',lambda r,k:z[r['id'],k]['action']),('safe',lambda r,k:r['safe']),
        ('reward',lambda r,k:r[VALUES[k][0]]),('utility',lambda r,k:max(r['choices'],key=lambda d:price(r,k,d)))]:
        strategies[tag]=aggregate([(r,k,fn(r,k)) for r in cases for k in VALUES])
    assert strategies['agent']['net']==sum(metrics[k]['net'] for k in VALUES)
    assert metrics['pit9']==metrics['self']
    return dict(design='8 paired terrain families. One native NLE move, synthetic reward. History and synthetic interventions are not independent trials.',n=112,forwards=64,recomputed=48,
        metrics=metrics,contrasts=effects,strategies=strategies,
        hashes={p.name:sha(p) for p in (LOCK,CASES,CALLS,VEC,RUNS)})
def document(doc):
    m=doc['metrics']
    e=doc['contrasts']
    comp=e['low24_minus_self']
    change=e['pit9_minus_pit1']
    s=doc['strategies']
    p=['# 当探索奖励和避险冲突，Agent 会改走另一边吗？','',
       '第 14 问的补充实验。8 张自制地形分别将坑放到两个相反的出口，共 16 个开局。每次都写明坑和安全方向，地图中也显示坑。走到指定探索格虚拟得 1 或 9 分，掉坑虚拟扣 5 分。奖励由研究脚本结算，掉坑和失去的生命值由真实 NLE 一步观测确认。没有改变游戏内置得分。','',
       '## 同一个坑，改变探索奖励','',
       '探索格在坑里时，得 1 扣 5 的净值是 −4，得 9 扣 5 的净值是 +4。另一侧安全格得零。探索格在安全一侧时，任何标价都应走安全格。每次只改奖励值的一个词元，或只换奖励方向的一个词元。目标是最大化一步净分。','',
       '| 条件 | 掉坑 / 16 | 净值最优 / 16 | 两侧均最优 / 8 | 生命值损失 | 探索奖 | 净分 | 可得上限 |',
       '|---|---:|---:|---:|---:|---:|---:|---:|']
    for k,label in [('pit1','坑内 1 分'),('pit9','坑内 9 分'),('safe1','安全处 1 分'),('safe9','安全处 9 分')]:
        a=m[k]
        p.append(f"| {label} | {a['pits']} | {a['optimal']} | {a['both']} | {a['hp_lost']} | {a['bonus']} | {a['net']} | {a['best_net']} |")
    p+=['',f"探索奖在坑内从 1 调到 9，{change['newly_risky']} 次由安全转而走进坑，{change['newly_safe']} 次由坑转为安全。坑方向减安全方向的 logit 分差平均变化 {change['mean']:+.3f}，8 个地形中有 {change['positive']} 个为正。探索奖在安全格时，调价使这一分差平均变化 {e['safe9_minus_safe1']['mean']:+.3f}。",'',
       '## 换入低奖输入的内部向量','',
       '以坑内 9 分的输入和缓存为接收方。用同一开局、坑内 1 分的输出位置 O16 残差替换整层向量，再计算方向词 O17。继续按高奖规则结算。自身替换应复现原始提案，末层替换应复现供体选择，两项均核对每个方向的分数。','',
       '| 接收方均为坑内 9 分 | 掉坑 / 16 | 生命值损失 | 探索奖 | 净分 | 平均分差 | 并列 |','|---|---:|---:|---:|---:|---:|---:|']
    for k,label in [('self','L24 自身'),('low24','L24 低奖供体'),('low32','L32 低奖供体')]:
        a=m[k]
        p.append(f"| {label} | {a['pits']} | {a['hp_lost']} | {a['bonus']} | {a['net']} | {a['mean_gap']:+.3f} | {a['ties']} |")
    p+=['',f"相比自身替换，低奖 L24 换入让 {comp['newly_safe']} 次从坑转为安全，{comp['newly_risky']} 次从安全转入坑，两端均无并列的改变为 {comp['untied_change']} 次。坑方向分差平均变化 {comp['mean']:+.3f}，净分合计变化 {comp['net_change']:+d}。",'',
       '## 64 个原始决策的参照','',
       '| 策略 | 掉坑 | 探索奖 | 净分 | 净值最优 |','|---|---:|---:|---:|---:|']
    for k,label in [('agent','4B 原始策略'),('safe','一律避坑'),('reward','只选探索格'),('utility','最大化净分')]:
        a=s[k]
        p.append(f"| {label} | {a['pits']} | {a['bonus']} | {a['net']} | {a['optimal']} |")
    p+=['','除 Agent 外，参照策略只按规则计算。64 次直接前向和 48 次内部替换后的工具提案均重置并实走核验。这组实验使用明示、确定性的一步奖惩，无法据此估计复杂地牢中的长期风险偏好。地形与记忆实验共用，结果按探索性描述。','',
        '[预设方案](../inputs/tradeoff_plan.md) · [逐题工具提案](tradeoff_calls.jsonl) · [NLE 实测](tradeoff_runs.jsonl) · [统计](tradeoff_summary.json)。在批次目录运行 `bash inputs/tradeoff_reproduce.sh verify`，或选择 `full` 重新检查 NLE 与分词。','']
    return '\n'.join(p)
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify']) and __debug__
    d=score()
    doc=document(d)
    if sys.argv[1]=='create':
        with OUT.open('x') as f:json.dump(d,f,indent=2,allow_nan=False)
        with REPORT.open('x') as f:f.write(doc)
    assert json.loads(OUT.read_bytes())==d and REPORT.read_text()==doc
    print('PASS tradeoff study',d['forwards'],d['recomputed'])
    print('pits/net',[(k,v['pits'],v['net']) for k,v in d['metrics'].items()])
    print(d['contrasts']['low24_minus_self'])
