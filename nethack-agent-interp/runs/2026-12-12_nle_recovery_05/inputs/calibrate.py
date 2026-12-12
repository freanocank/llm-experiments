"""Post hoc score calibration on distinct repeated-position prompts. No new inference."""
import hashlib,json,sys,re
from pathlib import Path
from collections import Counter, defaultdict
from fractions import Fraction

I=Path(__file__).resolve().parent
O=I.parent/'outputs'
ORDER=('yes_first','no_first')
FILES=[O/name for name in ('detect_summary.json','detect_calls.jsonl','detect_paths.json')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def key(s):return hashlib.sha256(json.dumps(s,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()

def load():
    s=json.loads(FILES[0].read_bytes())
    calls=[json.loads(x) for x in FILES[1].read_text().splitlines()]
    pairs=json.loads(FILES[2].read_bytes())
    assert len(pairs)==len(s['rows'])==27 and len(calls)==s['forward_count']==44
    items={}
    for r in calls:
        prompt=r['messages'][1]['content']
        text=prompt.splitlines()
        assert all(re.fullmatch(r'\([+-]\d+, [+-]\d+\)',line) for line in text[1:-1])
        coords=[list(map(int,line[1:-1].split(', '))) for line in text[1:-1]]
        y=int(coords[-1] in coords[:-1])
        assert r['truth']==('yes' if y else 'no') and coords[0]==[0,0]
        q=r['query']
        assert q==key(prompt) and len(r['prefix_ids'])==16
        d=items.setdefault(q,dict(truth=y,n=len(coords)-1,coords=coords,scores={},last=int(coords[-1]==coords[-2])))
        o=ORDER[r['reverse']]
        assert o not in d['scores'] and d['coords']==coords
        score=r['logits']['yes']-r['logits']['no']
        assert r['action']==('yes' if score>0 else 'no')
        assert r['tools'][0]['function']['parameters']['properties']['direction']['enum']==o.split('_')[:1]+(['no'] if o=='yes_first' else ['yes'])
        d['scores'][o]=score
    assert len(items)==22 and sum(v['truth'] for v in items.values())==11
    assert all(set(v['scores'])==set(ORDER) for v in items.values())
    graph=defaultdict(set)
    edges=[]
    for row,pair in zip(s['rows'],pairs,strict=True):
        assert row['room']==pair['room']
        a,b=(row[k]['query'] for k in ('positive','negative'))
        for k,q,t in [('positive',a,1),('negative',b,0)]:
            p=pair[k]
            assert items[q]['coords']==p['coords'] and items[q]['truth']==t
            assert items[q]['n']==row[k]['n']==p['n']
            assert row[k]['actions']=={o:'yes' if v>0 else 'no' for o,v in items[q]['scores'].items()}
        graph[a].add(b)
        graph[b].add(a)
        edges.append([a,b])
    assert set(graph)==set(items)
    components=[]
    for root in sorted(items):
        if 'group' in items[root]:continue
        pending=[root]
        group=set()
        while pending:
            q=pending.pop()
            if q in group:continue
            group.add(q)
            pending.extend(graph[q]-group)
        for q in group:items[q]['group']=len(components)
        components.append(sorted(group))
    assert all(items[a]['group']==items[b]['group'] for a,b in edges)
    return items,components,edges

def metrics(labels,pred):
    cells=Counter(zip(labels,pred,strict=True))
    tp,fn,fp,tn=[cells[v] for v in [(1,1),(1,0),(0,1),(0,0)]]
    assert tp+fn>0 and fp+tn>0
    ba=(Fraction(tp,tp+fn)+Fraction(tn,fp+tn))/2
    return dict(tp=tp,fn=fn,fp=fp,tn=tn,n=len(labels),correct=tp+tn,accuracy=(tp+tn)/len(labels),
                balanced_accuracy=float(ba),false_positive_rate=fp/(fp+tn),sensitivity=tp/(tp+fn))

def auc(labels,scores):
    pos=[s for t,s in zip(labels,scores) if t]
    neg=[s for t,s in zip(labels,scores) if not t]
    wins=sum(x>y for x in pos for y in neg)
    ties=sum(x==y for x in pos for y in neg)
    return dict(wins=wins,ties=ties,pairs=len(pos)*len(neg),value=(wins+ties*.5)/(len(pos)*len(neg)))

def fit(y,x):
    distinct=sorted(set(x))
    candidates=[distinct[0]-1,*[(a+b)/2 for a,b in zip(distinct,distinct[1:])],distinct[-1]+1]
    def utility(t):
        m=metrics(y,[int(a>t) for a in x])
        return m['balanced_accuracy'],-abs(t),t
    return max(candidates,key=utility)

def loo(rows,order,field):
    tags=sorted({r[field] for r in rows})
    predictions=[None]*len(rows)
    folds=[]
    for tag in tags:
        train=[r for r in rows if r[field]!=tag]
        test=[i for i,r in enumerate(rows) if r[field]==tag]
        assert {r['group'] for r in train}.isdisjoint({rows[i]['group'] for i in test})
        threshold=fit([r['truth'] for r in train],[r['scores'][order] for r in train])
        for i in test:
            assert predictions[i] is None
            predictions[i]=int(rows[i]['scores'][order]>threshold)
        folds.append(dict(held_out=tag,n_train=len(train),threshold=threshold,test_indices=test,
                          metrics=metrics([rows[i]['truth'] for i in test],[predictions[i] for i in test])))
    return dict(metrics=metrics([r['truth'] for r in rows],predictions),predictions=predictions,folds=folds)

def compute():
    items,groups,edges=load()
    rows=[dict(query=q,**items[q]) for q in sorted(items)]
    y=[r['truth'] for r in rows]
    last=[r['last'] for r in rows]
    result=dict(files={p.name:sha(p) for p in FILES+[Path(__file__)]},
        queries=rows,components=groups,edges=edges,distinct_pairs=len({tuple(e) for e in edges}),
        last=dict(metrics=metrics(y,last),auc=auc(y,last)),methods={})
    for order in ORDER:
        x=[r['scores'][order] for r in rows]
        result['methods'][order]=dict(raw_auc=auc(y,x),default=metrics(y,[int(v>0) for v in x]),
            by_component=loo(rows,order,'group'),by_length=loo(rows,order,'n'))
    return result

def report(d):
    assert all(len({r['n'] for r in d['queries'] if r['group']==g})==1 for g in range(7))
    assert {r['n'] for r in d['queries']}==set(range(1,8))
    for v in d['methods'].values():
        assert v['by_length']['predictions']==v['by_component']['predictions']
        misses=[r for r,y in zip(d['queries'],v['by_length']['predictions']) if y!=r['truth']]
        assert [r['coords'] for r in misses]==[[[0,0],[1,0],[0,0]]]
    misses=d['methods']['yes_first']['by_length']['folds'][1],d['methods']['no_first']['by_length']['folds'][1]
    assert all(m['held_out']==2 for m in misses)
    lines=['# 能否在没见过的坐标记录上减少误报？','',
        f"从 27 对真实前缀中按完整用户提示去重，得到 {d['distinct_pairs']} 种正负组合、11 个重复与 11 个未重复输入。两个选项顺序分别分析，共用同一组题。连接每一对输入，共形成 {len(d['components'])} 个连通分量。每次留出整个分量，单个提示只计一次。恰好每种长度构成一个分量，按长度和连通分量留出是完全相同的七折，表中并列展示便于核对。",'',
        '固定工具前缀后，取 O17 的 yes 分数减 no 分数。严格大于阈值才报重复，平手报 no。默认阈值为零。每个训练折在相邻不同分数的中点及两个极端分类中选择平衡准确率最高的阈值，同分先取绝对值较小者，再取较大者。下表合并各折留出预测，平衡准确率为正负两类召回率的均值。','',
        '| 条件 | 检出 /11 | 误报 /11 | 正确 /22 | 平衡准确率 |',
        '|---|---:|---:|---:|---:|']
    def add(label,r):
        lines.append(f"| {label} | {r['tp']} | {r['fp']} | {r['correct']} | {r['balanced_accuracy']:.1%} |")
    for label,v in zip(('yes 在前','no 在前'),d['methods'].values()):
        add(label+'，默认',v['default'])
        add(label+'，留连通分量',v['by_component']['metrics'])
        add(label+'，留长度',v['by_length']['metrics'])
    add('最后两次坐标相同',d['last']['metrics'])
    lines.extend(['',f"两种工具顺序都漏掉同一条两步记录，从 (0, 0) 走到 (1, 0) 再回到 (0, 0)。该折训练得到的阈值分别为 {misses[0]['threshold']} 和 {misses[1]['threshold']}，这道题的分差分别为 3.0 和 3.25。最后两次坐标相同的规则能识别原地未动，但会漏掉全部 4 条折返记录。",'','正负输入全交叉形成 121 次比较，平手计半。排序 AUC 分别为 '+
        '、'.join(f"{label} {v['value']:.3f}" for label,v in
        [('yes 在前',d['methods']['yes_first']['raw_auc']),('no 在前',d['methods']['no_first']['raw_auc']),('末两次相同',d['last']['auc'])])+
        '。前两项使用原始连续分差。固定阈值不会改变排序，各折的阈值不同，未将校准后的分差混在一起计算 AUC。','',
        '这是看过原结果后的离线诊断，阈值由外部程序拟合。留组排除完全相同的提示，无法排除相似或嵌套的坐标前缀。部分负例来自脚本，同一记录可能对应多个房间，121 次比较也非独立样本。这里仅判断末坐标是否重复，未检验新地图、较长循环或自主脱困。','',
        '[逐题分数、分组和阈值](calibrate.json) · [原始配对](detect_summary.json) · [分析脚本](../inputs/calibrate.py)。在批次目录运行 `python3 -B inputs/calibrate.py verify`。'])
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    d=compute()
    md=report(d)
    js=O/'calibrate.json'
    doc=O/'calibrate.md'
    if sys.argv[1]=='create':
        with js.open('x') as f:json.dump(d,f,ensure_ascii=False,indent=2,allow_nan=False)
        with doc.open('x') as f:f.write(md)
    assert json.loads(js.read_bytes())==d and doc.read_text()==md
    print('PASS',sys.argv[1],len(d['components']),'groups',len(d['queries']),'unique prompts')
