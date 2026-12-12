"""Room-level tests, crossed signed contrasts and robustness tables."""
from collections import Counter,defaultdict
from statistics import mean
from itertools import permutations
from scipy.stats import binomtest
from design import I,O,D,lines,save,load,OPPOSITE,MAP,sys
from causal import F
from independent import compute
ARMS=['base','r24','shuffle','reverse','pooled','other','h12','match16','h16','identity','neutral']
TITLE=dict(base='原句',r24='24 层固定增量',shuffle='同范数置换',reverse='反向增量',pooled='跨轴均值',other='另一轴增量',h12='20 层头 12',match16='等范数头 16',h16='原范数头 16',identity='身份对照',neutral='等长中性句')
def get(r,k):return r[k] if k in ('base','neutral') else r['patches'][k]
def val(r,k,order=None):
    z=get(r,k);v=z['logits'];g=r['goal'];c=r['cue'];b=OPPOSITE[g]
    a=z['action'] if order is None else max(order,key=v.get)
    return dict(correct=int(a==g),opposite=int(a==b),cue=int(a==c),score=int(a==g)-int(a==b),
                tie=list(v.values()).count(max(v.values()))>1,margin=v[g]-v[b],gap=v[c]-max(v[j] for j in v if j!=c),
                gained=int(a==g and r['base']['action']!=g),lost=int(a!=g and r['base']['action']==g))
def signs(v):
    n=len(v);pos=sum(x>0 for x in v);neg=sum(x<0 for x in v);m=pos+neg
    ci=list(binomtest(pos,m).proportion_ci()) if m else None
    return dict(positive=pos,negative=neg,zero=n-m,n=n,ci=ci,mean=mean(v) if n else None,
                p=binomtest(pos,m,.5,alternative='greater').pvalue if m else 1.)
def profile(rows,k):
    gr=defaultdict(dict)
    for r in rows:gr[r['id']][r['key']]=val(r,k)
    assert all(len(z)==4 for z in gr.values())
    fields=[v for x in gr.values() for v in x.values()]
    s={q:sum(z[q] for z in fields) for q in ('correct','opposite','cue','gained','lost','tie','score')}
    s.update(n=len(rows),gap=mean(z['gap'] for z in fields),both=0,all4=0)
    delta={}
    for name,r in gr.items():
        delta[name]={}
        for f in 'os':
            a,b=r[f+'A'],r[f+'B']
            s['both']+=a['correct']*b['correct']
            delta[name][f]=a['margin']+b['margin']
        s['all4']+=int(all(z['correct'] for z in r.values()))
    s.update(positive_both=sum(min(y.values())>0 for y in delta.values()),interaction=signs([mean(y.values()) for y in delta.values()]),rooms=delta)
    return s
def differences(rows,i,order=None,untied=False):
    vals=defaultdict(list);ties=set()
    for r in rows:
        keys=('r24','shuffle') if i==0 else ('match16','h12')
        k='score' if i==0 else 'gap'
        a,b=(val(r,j,order) for j in keys)
        if a['tie'] or b['tie']:ties.add(r['id'])
        vals[r['id']].append(a[k]-b[k])
    return {tid:mean(v) for tid,v in vals.items() if not untied or tid not in ties}
def compute_tests(rows,order=None):
    ds=[differences(rows,i,order) for i in (0,1)]
    assert all(len(x)==24 for x in ds)
    stats=[signs(list(x.values())) for x in ds]
    prev=0.
    for j,i in enumerate(sorted((0,1),key=lambda i:stats[i]['p'])):
        a=stats[i];prev=min(1.,max(prev,(2-j)*a['p']))
        a.update(holm=prev,passed=bool(prev<=.05 and a['mean']>0),rooms=ds[i])
    return stats
def calculate():
    allrows=lines(F);ref=compute();groups={};parts={};meta={r['id']:r for r in load(MAP)['fixtures']}
    for s in ('prior','old','novel','new'):
        rows=[r for r in allrows if (r['suite']!='prior' if s=='new' else r['suite']==s)]
        if s=='new':
            rows=[{**r,'id':r['id']+'_'+r['suite']} for r in rows]
        groups[s]={k:profile(rows,k) for k in ARMS if s!='prior' or k!='neutral'}
        if s!='new':
            for k,vals in ref['counts'][s].items():assert all(groups[s][k][q]==n for q,n in vals.items())
    new=[r for r in allrows if r['suite']!='prior']
    tests=compute_tests(new)
    alt=[compute_tests(new,order) for order in permutations(D)]
    for i,t in enumerate(tests):
        assert all(abs(t[k]-v)<1e-12 for k,v in ref['tests'][i].items())
        cells=defaultdict(list)
        for j,x in t['rooms'].items():cells[meta[j]['axis']+'_'+meta[j]['first']].append(x)
        assert len(cells)==8 and all(len(v)==3 for v in cells.values())
        t['cells']={n:mean(v) for n,v in cells.items()};t['by_cell']=signs(list(t['cells'].values()))
        t['untied']=signs(list(differences(new,i,untied=True).values()))
        t['orders']={k:[min(z[i][k] for z in alt),max(z[i][k] for z in alt)] for k in ('mean','holm','positive','negative')}
        by={}
        for s in ('old','novel','prior','east','south','target','legend'):
            rs=[r for r in allrows if r['suite']==s or (r['suite']!='prior' and s in (r['cue'],meta[r['id']]['first']))]
            by[s]=signs(list(differences(rs,i).values()))
        t['sensitivity']=by
    joined={(r['id'],r['key']):r for r in new if r['suite']=='novel'}
    free=lines(O/'free_calls.jsonl');assert len(free)==96
    concordance={}
    for name,k in [('q','base'),('neutral','neutral')]:
        subset=[r for r in free if r['arm']==name];assert len(subset)==48
        concordance[name]=sum(r['action']==joined[r['id'],r['key']][k]['action'] for r in subset)
    a,b=groups['new']['r24'],groups['new']['base']
    return dict(tests=tests,profiles=groups,free_match=concordance,
        recovery=bool(tests[0]['passed'] and a['score']>b['score'] and a['both']>b['both']))
def report(d):
    g=d['profiles'];t=d['tests'];f=d['free_match'];recover='达到' if d['recovery'] else '未达到'
    def pn(a):return f"{a['positive']}/{a['negative']}/{a['zero']}"
    def interval(v):return ' 至 '.join(f'{n:.4g}' for n in v) if v else '无'
    s=['# 第十轮 · 不提供当前答案的固定干预','',
       '24 间新房 × 两个模板 × 两种地图标记顺序 × 两个目标。下表 192 次决策来自 24 间房。固定增量从第八轮的旧激活中提取。第九轮只用于附加复核。', '',
       '## 预先指定的两项检验','',
       '|房间均差|正/负/零|均差|非零房间正差占比 95% 区间|单侧 p|Holm 校正 p|判定|',
       '|---|---:|---:|---:|---:|---:|---|']
    for name,z in zip(['24 层增量减置换的目标得分','等范数头 16 减头 12 的提示方向分差'],t):
        s.append(f"|{name}|{pn(z)}|{z['mean']:.4f}|{interval(z['ci'])}|{z['p']:.4g}|{z['holm']:.4g}|{'通过' if z['passed'] else '未通过'}|")
    s+=['',f"每次正确记 +1，走向相反目标记 −1，其余记 0。只要不分目标固定走同一方向，在四次请求中总分就是零。第一项{recover}预先约定的恢复判据，该判据还要求相对原句的净得分和双目标均正确对数同时提高。第二项的提示方向分差是所提方向的分数减其余三向最高分，不衡量目标正确率。",
        '', '每间先平均 8 次差值，再做去零单侧符号检验。区间为双侧 Clopper–Pearson 区间。固定头的范数匹配发生在 BF16 舍入前。', '',
        '## 新图合计','',
        '|处理|正确 /192|反目标 /192|顺着原句走 /192|净分|双目标均对 /96|纠正/损坏|最高分并列|提示方向分差均值|',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k in ARMS:
        a=g['new'][k]
        s.append(f"|{TITLE[k]}|{a['correct']}|{a['opposite']}|{a['cue']}|{a['score']}|{a['both']}|{a['gained']}/{a['lost']}|{a['tie']}|{a['gap']:.3f}|")
    s+=['','双目标指固定房间、模板与图上标记后，两次请求都对。中性句不含方位说明，仍按原句方向计数。纠正与损坏相对原句。身份对照写回原激活。', '',
        '## 各模板与标记互换','',
        '|材料|处理|正确 /96|顺着原句走 /96|两个目标都对 /48|四次都对 /24|目标交互正/负/零|两种排布的分差增量都为正 /24|',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for k in ('prior','old','novel'):
        for a in ('base','r24','shuffle','pooled','h12','match16','neutral'):
            if a not in g[k]:continue
            z=g[k][a];w={'prior':'09 复核','old':'10 旧模板','novel':'10 新模板'}[k]
            s.append(f"|{w}|{TITLE[a]}|{z['correct']}|{z['cue']}|{z['both']}|{z['all4']}|{pn(z['interaction'])}|{z['positive_both']}|")
    s+=['','每张图将两次请求各自的正确朝向分数减相反朝向分数，再求和。两种标记布局的均值称为目标交互量。交互为正并不保证答对。新旧模板共用同一批新地图，不当成两个独立样本。','',
        '## 稳健性检查','',
        '|检验|旧模板正/负/零|新模板正/负/零|8 个朝向与句序格正/负/零|去任一并列房间正/负/零|24 种并列规则均差范围|校正 p 范围|','|---|---:|---:|---:|---:|---:|---:|']
    for j,x in enumerate(t):
        s.append(f"|{j+1}|{pn(x['sensitivity']['old'])}|{pn(x['sensitivity']['novel'])}|{pn(x['by_cell'])}|{pn(x['untied'])}|{interval(x['orders']['mean'])}|{interval(x['orders']['holm'])}|")
    s+=['',f"在新模板的原始标记位置上，自由生成与固定前缀的行动相同次数为原句 {f['q']}/48，中性句 {f['neutral']}/48。内部干预只在固定前缀下测试。不同头的对照不能证明某一个头是必要或唯一通路。因坐标句垂直于目标轴，按句选增量能获知轴，不能判定应走哪一侧。跨轴均值消除了该选择。",'',
        '[方案](../inputs/plan.md) · [分层统计](results.json) · [自由生成](free.md) · [干预回执](interventions.jsonl) · [核查说明](../README_ZH.md)','']
    return '\n'.join(s)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    d=calculate();out=report(d);path=O/'results.json';md=O/'results.md'
    if sys.argv[1]=='create':
        save(path,d)
        with md.open('x') as f:f.write(out)
    assert load(path)==d and md.read_text()==out
    print('PASS tests and independent recomputation',[(t['mean'],t['holm']) for t in d['tests']])
