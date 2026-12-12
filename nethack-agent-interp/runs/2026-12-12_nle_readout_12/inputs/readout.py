"""Paired logit subtraction, evaluated on all four directions blind to geometry."""
from probe import O,D,F,MAP,decode,stage,lines,save,load,sys
from statistics import mean
from itertools import permutations
from collections import defaultdict
from scipy.stats import binomtest
import independent
def test(x):
    w=sum(v>0 for v in x);l=sum(v<0 for v in x);n=w+l
    return dict(positive=w,negative=l,zero=len(x)-n,mean=mean(x),p=binomtest(w,n,p=.5,alternative='greater').pvalue if n else 1.,
                ci=list(binomtest(w,n).proportion_ci()) if n else None)
def details(rows,order=None):
    scores={(z['id'],z['arm'],z['key']):z['receipt']['logits'] for z in rows}
    result=[]
    for z in rows:
        i,k,a=z['id'],z['key'],z['arm']
        opposite=k[0]+('B' if k[1]=='A' else 'A')
        x=scores[i,a,k];y=scores[i,a,opposite]
        raw=decode(x,None,order);delta=decode(x,y,order);neutral=decode(scores[i,'neutral',k],None,order)
        diff=[x[j]-y[j] for j in D];orig=list(x.values())
        if order is None:assert raw==z['receipt']['action']
        result.append(dict(id=i,key=k,arm=a,raw=raw,delta=delta,neutral=neutral,goal=z['goal'],
            raw_tie=orig.count(max(orig))>1,delta_tie=diff.count(max(diff))>1))
    return result
def counts(rows):
    return {n:sum(z[n]==z['goal'] for z in rows) for n in ['raw','delta','neutral']}
def tests(rows):
    d=defaultdict(list)
    for r in rows:
        if r['arm']!='neutral':d[r['id']].append(r)
    c={k:counts(g) for k,g in d.items()}
    assert len(d)==24 and all(len(g)==16 for g in d.values())
    out=[]
    for name in ('raw','neutral'):
        diff={k:x['delta']-x[name] for k,x in c.items()}
        out.append(dict(**test(list(diff.values())),rooms=diff))
    a,b=sorted(out,key=lambda s:s['p']);a['holm']=min(1.,2*a['p']);b['holm']=max(a['holm'],b['p'])
    for t in out:t['passed']=bool(t['holm']<=.05 and t['mean']>0)
    return out
def profile(rows):
    pair=defaultdict(list)
    for r in rows:pair[r['id'],r['arm'],r['key'][0]].append(r)
    return dict(n=len(rows),**counts(rows),
                pairs=sum(len(g)==2 for g in pair.values()),diag={k:dict(both=sum(all(z[k]==z['goal'] for z in g) for g in pair.values() if len(g)==2),
            align=sum(z[k]==z['arm'] for z in rows),ties=sum(z[k+'_tie'] for z in rows)) for k in ('raw','delta')})
def compute():
    stage('verify');raw=lines(F);z=details(raw)
    ref=independent.compute()
    primary=tests(z);perms=[tests(details(raw,o)) for o in permutations(D)]
    for j,t in enumerate(primary):
        assert all(abs(t[k]-v)<1e-12 for k,v in ref['tests'][j].items())
        t['ranges']={k:[min(r[j][k] for r in perms),max(r[j][k] for r in perms)] for k in ('mean','holm')}
    meta={t['id']:t for t in load(MAP)['fixtures']};c=[x for x in z if x['arm']!='neutral'];n=[x for x in z if x['arm']=='neutral']
    assert len(c)==384 and len(n)==96
    by={};by['total']=profile(c);by['neutral']=profile(n)
    assert ref['counts']==dict(raw=by['total']['raw'],delta=by['total']['delta'],neutral=by['neutral']['raw'])
    others={(x['id'],x['key'][0]):set() for x in c}
    for x in c:others[x['id'],x['key'][0]].add(x['goal'])
    def pointing(x):
        if x['arm']==x['goal']:return 'correct'
        if x['arm'] in others[x['id'],x['key'][0]]:return 'alternate'
        return 'neither'
    for level in ('correct','alternate','neither'):by[level]=profile([x for x in c if pointing(x)==level])
    for level in ('legend','target'):by[level]=profile([x for x in c if meta[x['id']]['first']==level])
    for j in D:
        by[j]=profile([x for x in c if x['goal']==j])
        by['cue_'+j]=profile([x for x in c if x['arm']==j])
    return dict(tests=primary,groups=by,details=z)
def report(d):
    g=d['groups'];a=g['total'];b=g['neutral']
    def interval(v):return ' 至 '.join(f'{u:.4g}' for u in v) if v else '空'
    p=['# 第十二轮 · 直角目标与双请求读出','',
       '每间房有两个目标，分别在距玩家两步且彼此成直角的方向。两种地图标记排布下分别问 C 和 D。四种正确坐标句各提及一个方向，另有等长中性句。24 个新开局，480 份本地 dsh 回执。', '',
       f"有方向说明时，Agent 原始动作正确 **{a['raw']}/384**。把当前请求的四个方向分数逐一减去另一目标请求的分数，再在全部四向里选最大，离线正确 **{a['delta']}/384**。没有方向词的中性句，Agent 原始动作正确 **{b['raw']}/96**。差分需访问两个目标的输出。它没有读地图或指定候选方向，结果未执行到游戏。", '',
       '## 两个预设比较','',
       '|差分正确数减对照正确数|正/负/零（间）|每间均差 /16|非零正差 95% 区间|单侧 p|Holm p|判定|',
       '|---|---:|---:|---:|---:|---:|---|']
    for name,t in zip(('方向句原始动作','中性句原始动作 × 4'),d['tests']):
        p.append(f"|{name}|{t['positive']}/{t['negative']}/{t['zero']}|{t['mean']:.3f}|{interval(t['ci'])}|{t['p']:.4g}|{t['holm']:.4g}|{'通过' if t['passed'] else '未通过'}|")
    p+=['','按 24 间房做去零单侧精确符号检验。中性句的 96 次调用按同图同目标配对，每次复用四次。未扩大样本数。', '', '## 动作和分层','',
        '|条件|次数|原始正确|差分正确|原始跟随说明|差分跟随说明|原始/差分并列|','|---|---:|---:|---:|---:|---:|---:|']
    for k,v in [('total','带方向合计'),('neutral','中性句'),('correct','提到正确方向'),('alternate','提到另一目标'),('neither','两目标之外'),('target','目标句在前'),('legend','坐标句在前')]+[(x,'应走'+y) for x,y in zip(D,'北东南西')]:
        u=g[k];r=u['diag']['raw'];h=u['diag']['delta']
        p.append(f"|{v}|{u['n']}|{u['raw']}|{u['delta']}|{r['align'] if k!='neutral' else '—'}|{h['align'] if k!='neutral' else '—'}|{r['ties']}/{h['ties']}|")
    p+=['',f"同图同说明的 C 和 D 两问同时答对，原始 {a['diag']['raw']['both']}/{a['pairs']} 对，差分 {a['diag']['delta']['both']}/{a['pairs']} 对。中性句原始为 {b['diag']['raw']['both']}/{b['pairs']} 对。",'',
        '默认并列取编号最小的词元。遍历四向的 24 种固定并列规则后，两项校正 p 的范围依次为 '+ '、'.join(interval(t['ranges']['holm']) for t in d['tests'])+'。', '',
        '目标布局已从同轴改为直角，同时改变了坐标句方向分布。只有同一房间内的配对比较能解释为局部输入对照。结果不涉及自由规划或内部因果定位。','',
        '[本地方案](../inputs/plan.md) · [逐例结果](readout.json) · [原始回执](calls.jsonl) · [独立重算](../inputs/independent.py)','']
    return '\n'.join(p)
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify']) and __debug__
    d=compute();text=report(d);p=O/'readout.json';md=O/'readout.md'
    if sys.argv[1]=='create':
        save(p,d)
        with md.open('x') as f:f.write(text)
    assert load(p)==d and md.read_text()==text
    print('PASS readout',d['groups']['total'],[x['holm'] for x in d['tests']])
