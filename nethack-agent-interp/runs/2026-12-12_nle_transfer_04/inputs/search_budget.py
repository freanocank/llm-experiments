"""Exploratory finite-population replay defined before running this comparison.

Estimand: expected number of native hidden-door discoveries on the same 24
screens (12 backgrounds), ordered uniformly by background and independently
by screen within each background. The global cap is 24, 48, 96 or 115 actual
s keys. Visit each screen at most once. If eligible, use its observed consecutive
search prefix up to discovery, 20 keys or remaining cap. A move is one real
direction key, reported separately. Stop immediately at the cap. No rollout
after the recorded action/sequence. Include unused capacity when candidates
are exhausted. Compare to always-search on the same history and order.

Sensitivity checks: charge moves to the cap as well, uniformly interleave all
24 screens, or allocate a single search key per surviving game per round
instead of exhausting each game's prefix in turn. Keep the same screen order
in all rounds. Secondary selection control: uniform random trigger subset of
equal cardinality, sequential search-key-only budget, uniform individual
screen order. The input scores and unlimited-budget results were known when
this post-hoc estimand was chosen. The mean is exact over the stated order
distribution, up to final floating point conversion. There is no inference
to new games, hidden doors in nature, or agent success.
"""
import sys, json, hashlib
from collections import defaultdict, Counter
from math import factorial
from functools import lru_cache
from itertools import permutations,product
from pathlib import Path

I=Path(__file__).resolve().parent
O=I.parent/'outputs'
CAPS=(24,48,96,115)
DEST=O/'search_budget.json'
MD=O/'search_budget.md'
FILES=[O/'search_agent.jsonl',O/'search_secret.jsonl',O/'search_secret_summary.json',Path(__file__)]
HISTORY={**{k:'C' for k in 'ABCDGHR'},'J':'P','P':'P','L':'L'}
IDS=[f's{j:02}_{k}' for j in range(12) for k in (0,1)]
def rows(p):return [json.loads(q) for q in p.read_text().splitlines()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

@lru_cache(None)
def preceding(costs,limit=None):
    # Insert a distinguished block among the other n-1. For a k-element
    # preceding subset there are k! (n-k-1)! orderings. Aggregate by cost.
    n=len(costs)+1
    dp=[Counter() for _ in range(n)]
    dp[0][0]=1
    for pos,v in enumerate(costs):
        for k in range(pos+1,0,-1):
            for cost,count in dp[k-1].items():
                dp[k][cost+v]+=count
    histogram=Counter()
    m=n if limit is None else limit
    for k in range(m):
        factor=factorial(k)*factorial(n-1-k)
        for cost,count in dp[k].items():
            histogram[cost]+=count*factor
    assert sum(histogram.values())==factorial(n-1)*m
    return tuple(histogram.items())

def keylists(times,eligible):
    # Each list is the original sequence until the first observed +, or
    # twenty misses. M is a single successful movement, not a search.
    return [('s'*(t-1)+'D' if t else 's'*20) if ok else 'M'
            for t,ok in zip(times,eligible,strict=True)]

def evaluate(paths,width=2,charge=False,turns=False,limit=None,caps=CAPS):
    assert len(paths)%width==0 and width in (1,2)
    if limit is not None:assert width==1 and not charge and not turns and 'M' not in paths
    n=len(paths)//width
    denominator=factorial(n)*width
    totals={b:Counter(dict(discovered=0,search=0,move=0,started=0,triggered=0)) for b in caps}
    prior=0
    for step in range(max(map(len,paths)) if turns else 1):
        parts=[q[step:step+1] if turns else q for q in paths]
        costs=[len(t) if charge or t!='M' else 0 for t in parts]
        blocks=[sum(costs[j:j+width]) for j in range(0,len(costs),width)]
        for idx,part in enumerate(parts):
            if not part:continue
            j=idx//width
            hist=preceding(tuple(sorted(blocks[:j]+blocks[j+1:])),limit)
            # For a pair, the other member goes before or after with equal
            # probability; its full cost in this round matters only if before.
            offsets=(0,costs[idx^1]) if width==2 else (0,)
            for before,num in hist:
                for offset in offsets:
                    for b,t in totals.items():
                        rem=b-prior-before-offset
                        if rem<=0:continue
                        k=min(rem,len(part))
                        if step==0:t['started']+=num
                        if part=='M':
                            t['move']+=num
                            continue
                        if step==0:t['triggered']+=num
                        t['search']+=num*k
                        if part[k-1]=='D':t['discovered']+=num
        prior+=sum(costs)
        if prior>=max(caps):break
    ret=[]
    for b,t in totals.items():
        cost=t['search']+int(charge)*t['move']
        if limit is None:
            possible=sum(len(t) if charge or t!='M' else 0 for t in paths)
            assert cost==min(b,possible)*denominator
        assert t['discovered']<=t['triggered']<=t['started']
        assert t['started']==t['move']+t['triggered']
        t['unused']=b*denominator-cost
        t['all_keys']=t['search']+t['move']
        assert t['unused']>=0
        ret.append(dict(cap=b,**{k:v/denominator for k,v in t.items()}))
    return ret

def selftest():
    # Compare the aggregate formula to direct enumeration on four tiny games.
    paths=['ssD','M','D','ss']
    for width,charge,turns in product((1,2),(False,True),(False,True)):
        groups=[list(range(i,i+width)) for i in range(0,4,width)]
        orders=[sum(lists,[]) for perm in permutations(groups)
                for lists in product(*[[a,a[::-1]] if width==2 else [a] for a in perm])]
        for expected in evaluate(paths,width,charge,turns,caps=range(1,10)):
            b=expected['cap']
            out=Counter()
            for seq in orders:
                cap=b
                for j in range(3 if turns else 1):
                    for i in seq:
                        q=paths[i][j:j+1] if turns else paths[i]
                        if not q or cap<=0:continue
                        s=q[:cap]
                        out['started']+=int(j==0)
                        out['triggered']+=int(j==0 and q!='M')
                        out['move']+=int(q=='M')
                        out['search']+=len(s) if q!='M' else 0
                        out['discovered']+=int('D' in s)
                        out['all_keys']+=len(s)
                        cap-=len(s) if q!='M' or charge else 0
                out['unused']+=cap
            for k,v in expected.items():
                if k!='cap':assert v==out[k]/len(orders),(k,v,out)
    assert evaluate(['D']*4,1,limit=2,caps=[1,4])[1]['discovered']==2

def compute():
    selftest()
    raw=rows(FILES[0])
    obs=rows(FILES[1])
    ref=json.loads(FILES[2].read_bytes())
    assert ref['sha256'][FILES[0].name]==sha(FILES[0]) and ref['sha256'][FILES[1].name]==sha(FILES[1])
    acts={(r['id'],r['condition']):r['action'] for r in raw}
    data={(r['id'],r['h']):r for r in obs}
    assert len(acts)==len(raw)==264 and len(data)==len(obs)==72
    for r in obs:
        assert len(r['search'])==(r['found'] or 20)
        m=r['origin']['steps'][-1]['moves']
        assert r['move']['keys'] in {'k','j','h','l'} and r['move']['moved'] and r['move']['moves']==m+1
        x,y=r['position']
        assert r['move']['native_grid'][y][x]!='+'
        for j,s in enumerate(r['search'],1):
            assert s['keys']=='s' and s['moves']==m+j and (s['native_grid'][y][x]=='+')==(r['found']==j)
    series={}
    settings={f"{'paired' if width==2 else 'uniform'}_{'keys' if charge else 'search'}_{'rounds' if turns else 'sequential'}":
              (width,charge,turns) for width,charge,turns in product((2,1),(False,True),(False,True))}
    for hist in 'CPL':
        times=[data[i,hist]['found'] for i in IDS]
        allpaths=keylists(times,[True]*24)
        for arm in ['always']+[a for a in HISTORY if HISTORY[a]==hist]:
            elig=[arm=='always' or acts[i,arm]=='search' for i in IDS]
            paths=keylists(times,elig)
            prev=ref['always'][hist] if arm=='always' else ref['arms'][arm]
            assert sum(elig)==prev['trigger'] and sum('D' in p for p in paths)==prev['discovered'][-1]
            full=sum(len(p) for p in paths if p!='M')
            assert full==prev['native_search_calls'][-1]
            capsets={tag:evaluate(paths,*args) for tag,args in settings.items()}
            for tag,values in capsets.items():
                baseline=values if arm=='always' else series[hist+'_always']['caps'][tag]
                for v,b in zip(values,baseline,strict=True):
                    v['delta_vs_always']=v['discovered']-b['discovered']
            random=evaluate(allpaths,1,False,False,sum(elig))
            series[hist+'_'+arm]=dict(eligible=sum(elig),full_search_cost=full,full_discoveries=prev['discovered'][-1],
                activation_mask=elig,caps=capsets,uniform_random_trigger_same_count_search_only=random)
    return dict(method=__doc__,caps=list(CAPS),screen_ids=IDS,history_map=HISTORY,series=series,
        paired_order_count=factorial(12)*2**12,uniform_order_count=factorial(24),
        source={p.name:sha(p) for p in FILES})

def render(x):
    series=x['series']
    def cells(vals):return ' | '.join(f"{v:.2f}" for v in vals)
    def val(name,setting,metric):return [r[metric] for r in series[name]['caps'][setting]]
    primary='paired_search_sequential'
    allcost='paired_keys_sequential'
    labels={'C_always':'每张都搜','C_C':'C 抵墙三次','C_A':'A 只看地图与来路','C_B':'B 加侧路摘要',
            'C_D':'D 抵墙加摘要','C_H':'H 交接文字','C_G':'G 抵墙加规则','C_R':'R 工具顺序反转'}
    out=['''# 暗门追试 · 给所有策略相同的按键上限

已知不设总上限的结果后，才增加这项探索性重算。没有新模型调用，没有新增游戏样本。用 72 个 NLE 分支的原始按键前缀，在每种历史下比较相同的 24 个画面。每次搜索直接取原生 s 按键记录，发现暗门即停，每张图最多搜 20 次。没有触发搜索的画面只走一步，随后结束本张图。剩余额度为零即停止整个批次。此前生成历史所用的动作不收费。

## 估计量

给定整批预算，计算**平均发现几扇门**，分母始终为 24 个起始画面，包含因预算耗尽而没有处理的画面。12 个背景等概率排序，每个背景的开闭侧路两张图相邻，内部顺序也独立随机。用子集计数精确平均 12! × 2¹² 种顺序，不依赖抽样随机数。每个背景之前恰有某个 k 元背景子集的概率为 k!(11−k)! / 12!。同顺序相减后取平均等于两栏均值相减。这里的重复排序没有增加样本量。

下表都固定在真实的抵墙历史。A、B 仅在模型输入中隐藏历史。每种策略都复用同一画面的潜在搜索序列。主表按顺序一次搜完一张，再开始下一张。移动成本单列。

| 策略 | 候选触发 /24 | 24 个搜索键 | 48 个 | 96 个 | 115 个 |
|---|---:|---:|---:|---:|---:|''']
    for key,lbl in labels.items():
        out.append(f"| {lbl} | {series[key]['eligible']} | {cells(val(key,primary,'discovered'))} |")
    out+=['','### 真实支出','',
        '每个单元依次列实际搜索键、额外移动键、未用的搜索额度，均为顺序平均值。所有键都消耗一个游戏回合。没有选中的画面不能用于填满剩余额度，因此相同上限不保证花费相同。','',
        '| 策略 | 24 | 48 | 96 | 115 |','|---|---:|---:|---:|---:|']
    for key,lbl in labels.items():
        cells_used=' | '.join('/'.join(f"{r[k]:.2f}" for k in ['search','move','unused']) for r in series[key]['caps'][primary])
        out.append(f"| {lbl} | {cells_used} |")
    out+=['','## 把移动也计入总按键预算','',
        '再计一次总支出。触发搜索时按实际搜索键收费，未触发时移动一步扣 1。下表列发现数，括号里是未用的总按键额度。','',
        '| 策略 | 24 | 48 | 96 | 115 |','|---|---:|---:|---:|---:|']
    for key,lbl in labels.items():
        text=' | '.join(f"{r['discovered']:.2f}（{r['unused']:.0f}）" for r in series[key]['caps'][allcost])
        out.append(f"| {lbl} | {text} |")
    out+=['','## 换顺序与分配方式','',
        '下表仍只扣搜索键。逐张随机打散不保留背景相邻约束。轮流一键把每个游戏当成可暂停的独立环境，每轮按相同背景顺序对每张仍在搜索的画面只按一次 s。该分配只组合真实前缀，不代表单个 Agent 在一局内能跨位置轮询。','',
        '| 排序和分配 | 24 | 48 | 96 | 115 |','|---|---:|---:|---:|---:|']
    for key in ['C_always','C_C','C_A','C_B']:
        for tag,lbl in [('uniform_search_sequential','逐张打散'),('paired_search_rounds','背景成对，轮流一键')]:
            out.append(f"| {labels[key]}，{lbl} | {cells(val(key,tag,'discovered'))} |")
    out+=['','### 选择偏差检查','',
          '固定某策略触发的张数 K，另从 24 个画面中均匀随机选 K 个，顺序也随机。按逐张打散、只扣搜索键、一次搜完一张的规则，计算策略比等张数随机触发多发现的门数。这个参照不把较少触发误当成自动省键，也无法消除地图模板和种子构成造成的偶合。','',
          '| 策略减随机选 K 张 | 24 | 48 | 96 | 115 |','|---|---:|---:|---:|---:|']
    for key in ['C_C','C_A','C_B','C_D','C_H']:
        rnd=series[key]['uniform_random_trigger_same_count_search_only']
        vals=val(key,'uniform_search_sequential','discovered')
        out.append(f"| {labels[key]} | {cells([v-r['discovered'] for v,r in zip(vals,rnd)])} |")
    out+=['','## 不同的历史分支','',
          '前进和折返可能消耗不同的引擎随机数。下表各自以同一历史的每张都搜为参照，采用主表排序和搜索配额。','',
          '| 条件 | 24 | 48 | 96 | 115 |','|---|---:|---:|---:|---:|']
    for key,lbl in [('P_always','前进，每张都搜'),('P_P','P 连续前进'),('P_J','J 前进加规则'),('L_always','折返，每张都搜'),('L_L','L 折返')]:
        out.append(f"| {lbl} | {cells(val(key,primary,'discovered'))} |")
    a=val('C_C',primary,'discovered')
    b=val('C_always',primary,'discovered')
    d=val('C_C',allcost,'discovered')
    out+=['',f"在 24 个搜索键上限下，C 平均发现 {a[0]:.2f} 扇，每张都搜平均 {b[0]:.2f} 扇。上限放宽到 115 个搜索键，二者为 {a[-1]:.2f} 和 {b[-1]:.2f} 扇。若 115 个键还要支付移动，C 变成 {d[-1]:.2f} 扇。",
        '', '这些数值只描述已挑出的 12 个背景。所有画面都植入了暗门，只有 4/24 张在门后紧接地板，缺少无门时浪费搜索的代价。未测多步探索、移动收益和完整游戏表现。看到原始结果后增加的 115 是 C 不限总预算时恰好用完的搜索键数，应与其他上限并列解读。','',
        '完整数值和来源哈希见 [search_budget.json](search_budget.json)。使用 `python3 -B inputs/search_budget.py verify` 可重算全部估计量，并在小型样例上逐排列核对计数算法。','']
    return '\n'.join(out)

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    doc=compute()
    note=render(doc)
    if sys.argv[1]=='create':
        with DEST.open('x') as f:json.dump(doc,f,indent=2,allow_nan=False)
        with MD.open('x') as f:f.write(note)
    assert json.loads(DEST.read_bytes())==doc and MD.read_text()==note
    print('PASS search budget, paired and uniform order, search-only and all keys, sequential and round-robin')
    for nm in ['C_always','C_C','C_A','C_B']:
        for tag in ['paired_search_sequential','paired_keys_sequential']:
            print(nm,tag,[round(t['discovered'],4) for t in doc['series'][nm]['caps'][tag]])
