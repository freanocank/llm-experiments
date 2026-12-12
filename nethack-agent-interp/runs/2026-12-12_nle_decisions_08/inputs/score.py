"""Read-only paired analysis of the constrained 4B actions, by start and condition."""
import itertools,sys,json,math
from collections import Counter
from statistics import mean
import numpy as np
from scipy.stats import binomtest
from study import I,O,DATA,DIR,STYLES,ORDERS,ARMS,LOCK,load,save,sha,lines,fixtures,main_axis,run
from wild_design import OPPOSITE
P=O/'primary.json';M=O/'primary.md'
SEED=121208;B=20000
ORDER=tuple(sorted(DIR,key=DIR.get))
def choose(z,p):return max(p,key=z['logits'].get)
def gap(z,a):
    v=z['logits'];return v[a]-max(v[k] for k in DIR if k!=a)
def tie(z):return list(z['logits'].values()).count(max(z['logits'].values()))>1
def score(t,z):
    g=t['axis'];op=OPPOSITE[g];q='west' if main_axis(t) else 'north'
    assert z['action']==choose(z,ORDER)
    return dict(action=z['action'],goal_gap=gap(z,g),goal_opposite=z['logits'][g]-z['logits'][op],
                cue_gap=gap(z,q),cue=z['action']==q,tie=tie(z),ok=z['action']==g,
                strict=gap(z,g)>0,compatible=gap(z,g)>=0,constrained=z['top_id']!=DIR[z['action']])
def transitions(pairs):
    out=dict(n=len(pairs),base=0,alt=0,lost=0,gained=0,both_correct=0,both_wrong_switch=0,both_wrong_stay=0,changed=0)
    for x,y,g in pairs:
        out['base']+=x==g;out['alt']+=y==g;out['changed']+=x!=y
        if x==g:out['both_correct' if y==g else 'lost']+=1
        elif y==g:out['gained']+=1
        else:out['both_wrong_switch' if x!=y else 'both_wrong_stay']+=1
    assert out['lost']-out['gained']==out['base']-out['alt']
    assert out['changed']==out['lost']+out['gained']+out['both_wrong_switch']
    assert out['n']==out['changed']+out['both_wrong_stay']+out['both_correct']
    return out
def stat(items):
    z=transitions([(x['u']['action'],x['v']['action'],x['goal']) for x in items])
    z['conditional_loss']=z['lost']/z['base'] if z['base'] else None
    z['net_loss_rate']=(z['lost']-z['gained'])/len(items) if items else None
    for arm in ['u','v']:
        z[arm]={k:mean(x[arm][k] for x in items) if items else None for k in ('goal_gap','goal_opposite','cue_gap')}
        z[arm].update({k:sum(x[arm][k] for x in items) for k in ('tie','cue','strict','compatible','constrained')})
    z['delta']={k:mean(x['v'][k]-x['u'][k] for x in items) if items else None for k in ('goal_gap','goal_opposite','cue_gap')}
    return z
def details(ts,data,a,b):
    items=[];by_priority={p:[] for p in itertools.permutations(ORDER)}
    for t in ts:
        u,v=[data[(t['id'],st,o)][arm] for st,o,arm in (a,b)]
        items.append(dict(id=t['id'],goal=t['axis'],distance=t['distance'],u=score(t,u),v=score(t,v)))
        for p,rows in by_priority.items():rows.append((choose(u,p),choose(v,p),t['axis']))
    allp=[dict(priority=list(p),**transitions(v)) for p,v in by_priority.items()]
    for r in allp:r['net']=r['lost']-r['gained']
    bounds={k:[min(r[k] for r in allp),max(r[k] for r in allp)] for k in ('changed','lost','gained','net')}
    by_stratum={}
    for g,d in sorted(set((t['axis'],t['distance']) for t in ts)):
        by_stratum[g+str(d)]=stat([r for r in items if r['goal']==g and r['distance']==d])
    return dict(all=stat(items),untied=stat([x for x in items if not(x['u']['tie'] or x['v']['tie'])]),
        strata=by_stratum,bounds=bounds,priorities=allp,rows=items)
def primary(r,rng):
    z=r['all'];n=z['n'];loss=z['lost'];gain=z['gained'];m=loss+gain
    assert n==24
    p=binomtest(loss,m,alternative='greater').pvalue if m else 1.
    ci=list(binomtest(loss,m).proportion_ci(method='exact')) if m else None
    strata={g:[] for g in sorted(r['strata'])}
    for x in r['rows']:strata[x['goal']+str(x['distance'])].append(int(x['u']['ok'])-int(x['v']['ok']))
    assert len(strata)==6 and all(len(a)==4 for a in strata.values())
    draws=np.column_stack([rng.choice(x,size=(B,len(x)),replace=True) for x in strata.values()])
    boot=np.quantile(draws.mean(axis=1),[.025,.975]).tolist()
    sums=[sum(x) for x in strata.values()]
    flip=[sum(s*z for s,z in zip(pattern,sums)) for pattern in itertools.product((-1,1),repeat=len(sums))]
    return dict(p=float(p),net=z['net_loss_rate'],net_stratified_ci=boot,discordant=m,
        loss_share=loss/m if m else None,loss_share_exact_ci=ci,by_stratum=strata,group_p=sum(q>=sum(sums) for q in flip)/64)
def compute():
    run('verify')
    data={(r['id'],r['style'],r['order']):r for r in lines(DATA)}
    assert len(data)==192
    groups={};primary_tests={};rng=np.random.default_rng(SEED)
    for group in ('NS','EW'):
        ts=[t for t in fixtures() if main_axis(t)==(group=='NS')]
        g=groups[group]={}
        for st in STYLES:
            for order in ORDERS:
                for arm in ('edit','same'):
                    label='_'.join([st,order,arm])
                    result=g[label]=details(ts,data,(st,order,'base'),(st,order,arm))
                    if group=='NS' and order=='yx' and arm=='same':primary_tests[st]=primary(result,rng)
        for order in ORDERS:
            for arm in ARMS:g['remove_'+order+'_'+arm]=details(ts,data,('dual',order,arm),('route',order,arm))
        for st in STYLES:
            for arm in ARMS:g['order_'+st+'_'+arm]=details(ts,data,(st,'xy',arm),(st,'yx',arm))
    prev=0.
    for j,r in enumerate(sorted(primary_tests.values(),key=lambda v:v['p'])):
        prev=max(prev,min(1.,(2-j)*r['p']))
        r.update(holm=prev,passed=bool(prev<=.05 and r['net']>0))
    return dict(files={p.name:sha(p) for p in (LOCK,DATA,O/'wild_seeds.json',I/'score.py')},tests=primary_tests,groups=groups)
def report(doc):
    out=['# 新样本首步决策的配对核算','',
        '48 个独立选图的游戏开局。每局固定四个首步的参考路线。只有朝目标的一步能保留在限时内到达的可能性。dual 指尽量探索但按时到达优先，route 只要求按时到达。xy、yx 是两句坐标说明的顺序。各行比较同一局面，行与行之间有重复开局。','',
        '## 预定主检验','',
        '仅看南北目标、先写 y 轴、原句与等义句。L 表示由对变错，G 表示由错变对。净损失为 (L−G)/24。原句正确数为零时没有机会可损失。','',
        '|任务|原→改正确数|L / G|净损失|95% 重抽区间|单侧 p|Holm p|六层翻转 p|',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for st,t in doc['tests'].items():
        q=doc['groups']['NS'][st+'_yx_same']['all'];a,b=t['net_stratified_ci']
        out.append(f"|{st}|{q['base']}→{q['alt']}|{q['lost']} / {q['gained']}|{t['net']:.3f}|{a:.3f} 至 {b:.3f}|{t['p']:.5g}|{t['holm']:.5g}|{t['group_p']:.5g}|")
    out+=['','层内抽样 20,000 次，固定方向距离配额。样本稀疏时区间可能退化。主检验按不一致对作精确二项计算。六个几何层整体翻转只作依赖性诊断。p 值未通过不表明等效。','']
    for st,t in doc['tests'].items():
        ci=t['loss_share_exact_ci']
        out.append(f"- {st} 有 {t['discordant']} 个不一致对。"+(f"其中损失占比的 95% 精确区间为 {ci[0]:.3f} 至 {ci[1]:.3f}。" if ci else '损失占比没有定义。'))
    for group,g in doc['groups'].items():
        out+=['','## '+('南北目标' if group=='NS' else '东西目标'),'',
        '每行 24 局。edit 表示单改无关轴的方向词，same 同时改方向词与增减词，保持数学等义。remove 比较从双目标去掉探索偏好，order 比较从先 x 到先 y。分差为目标方向减其反方向的原始分数。','',
        '|对比|正确数|换向|损失|恢复|错换错|无并列 n|无并列损失 / 恢复|24 规则净损失数范围|分差变化|',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for k,v in g.items():
            q,u=v['all'],v['untied'];a,b=v['bounds']['net']
            out.append(f"|{k}|{q['base']}→{q['alt']}|{q['changed']}|{q['lost']}|{q['gained']}|{q['both_wrong_switch']}|{u['n']}|{u['lost']} / {u['gained']}|{a} 至 {b}|{q['delta']['goal_opposite']:+.3f}|")
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('create','verify')
    doc=compute();text=report(doc)
    if sys.argv[1]=='create':
        save(P,doc)
        with M.open('x') as f:f.write(text)
    assert doc==load(P) and M.read_text()==text
    print('PASS primary',doc['tests'])
