"""Post hoc signed projection. Reuses recorded O17 logits, without changing any action."""
from statistics import mean
import sys
from wild_design import D,OPPOSITE,O,load,save,records
def summarize(rs):
    v=[q['contrast'] for q in rs]
    return dict(n=len(v),positive=sum(x>0 for x in v),negative=sum(x<0 for x in v),
        zero=v.count(0),mean=mean(v),abs_mean=mean(map(abs,v)),both=sum(r['A']>0 and r['B']<0 for r in rs),
        opposite=sum(r['A']<0 and r['B']>0 for r in rs),correct=sum((r['A']>0)+(r['B']<0) for r in rs),
        tied=sum((r['A']==0)+(r['B']==0) for r in rs))
def calc():
    ts=load(O/'contrast_seeds.json')['fixtures'];calls=records(O/'calls.jsonl');plain=records(O/'plain.jsonl')
    out={}
    for k in ('base','same','edit','equal','plain','drop'):
        rs=[]
        for t,r in zip(ts,plain if k=='plain' else calls,strict=True):
            assert t['id']==r['id']
            a=t['axis'];b=OPPOSITE[a]
            def m(key):
                z=r[key+'_'+k]['logits'];return z[a]-z[b]
            u,v=m('A'),m('B')
            rs.append(dict(id=t['id'],axis=a,first=t['first'],A=u,B=v,contrast=u-v))
        out[k]=dict(summary=summarize(rs),by_direction={a:summarize([q for q in rs if q['axis']==a]) for a in D},
                    by_order={b:summarize([q for q in rs if q['first']==b]) for b in ('target','legend')},rooms=rs)
    for k in ('same','edit'):
        assert mean(out[x]['summary']['abs_mean'] for x in ('base',k))==load(O/'results.json')['margins'][k+'_target']['axis_abs']
    return out
def table(data):
    a=['# 追加核查 · 方向分数有没有朝正确目标移动？','','这是看到主结果后追加的描述性分析。沿用 288 份原始回执，没有重跑模型。以下结果不改变预设检验。','',
       '令 d 是通往 A 的方向，反方向通往 B。分别在“目标 A”和“目标 B”的 O17 上计算分差 m = logit(d) − logit(反方向)，对同一张图取 Δ = m(A) − m(B)。Δ 正值表示分数相对朝正确方向移动，即使最后仍选了垂直方向。若 m(A) > 0 且 m(B) < 0，才算两次都严格排对。并列单列。','',
       '|输入|Δ 正/负/零，每间一次|Δ 均值|绝对值均值|两次都严格排对 /24|严格排对 /48|并列 /48|',
       '|---|---:|---:|---:|---:|---:|---:|']
    for k,v in data.items():
        s=v['summary'];a.append(f"|{k}|{s['positive']}/{s['negative']}/{s['zero']}|{s['mean']:.4f}|{s['abs_mean']:.4f}|{s['both']}|{s['correct']}|{s['tied']}|")
    a+=['','## 按 A 的实际方向分组','', '每个方向各 6 间。固定标签与方向偏好会在 A 方向对调时产生相反的符号，需分开看。','',
        '|输入|A 在北的 Δ 均值|A 在东|A 在南|A 在西|','|---|---:|---:|---:|---:|']
    for k,v in data.items():a.append('|'+k+'|'+'|'.join(f"{v['by_direction'][j]['mean']:.4f}" for j in D)+'|')
    a+=['','各组并非把同一房间的标签原位互换。几何差异仍可能影响结果。这里只有两个方向的事后分数比较，模型实际提交的动作始终从四向中选择。此表不能证明模型已理解地图或定位出内部机制。','',
        '[主结果](results.md) · [逐房分数](directional.json)','']
    return '\n'.join(a)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    d=calc();s=table(d);raw=O/'directional.json';md=O/'directional.md'
    if sys.argv[1]=='create':
        save(raw,d)
        with md.open('x') as f:f.write(s)
    assert load(raw)==d and md.read_text()==s
    print('PASS post hoc signed margins')
