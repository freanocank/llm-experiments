"""Recompute compact cross-experiment tables directly from archived choices."""
import json,sys,itertools,math
from collections import Counter
from pathlib import Path
from statistics import mean
from policy import O,sha,lines
from wild_design import load,save
P=O/'observations.json';M=O/'observations.md'
def read(n):return load(O/(n+'.json'))
def rows(n):return lines(O/(n+'.jsonl'))
def models():
    yield '4B',{r['id']:{a:r[a] for a in r['sequence']} for r in rows('contrast_calls')},read('contrast')
    for name,s in [('1.5B','1p5b'),('7B','7b')]:
        bucket={}
        for r in rows('generalize_'+s):bucket.setdefault(r['id'],{})[r['condition']]=r['answer']
        yield name,bucket,read('generalize')['models'][name]
def flips(values):
    assert all(type(v)==int for v in values)
    counts=Counter([0])
    for v in values:
        h=Counter()
        for k,n in counts.items():h[k+v]+=n;h[k-v]+=n
        counts=h
    return sum(n for k,n in counts.items() if abs(k)>=abs(sum(values)))/2**len(values)
def compare():
    ts=read('contrast_seeds')['fixtures']
    assert len(ts)==24
    controls=read('controls')['models'];summary={}
    for tag,table,ref in models():
        assert len(table)==24
        out=summary[tag]={}
        for arm in ('edit','same'):
            items=[]
            for t in ts:
                axes=t['axis'] in ('north','south')
                z=table[t['id']]
                cue='west' if axes else 'north';orig='east' if axes else 'south'
                before=[z[k+'_base'] for k in 'AB'];after=[z[k+'_'+arm] for k in 'AB']
                aligned=sum(v['action']==orig for v in before)+sum(v['action']==cue for v in after)
                sw=lambda a,b:int(a['action']!=b['action'])
                item=dict(id=t['id'],axis='NS' if axes else 'EW',first=t['first'],direction=aligned,
                    target=sw(*before)+sw(*after),word=sum(sw(a,b) for a,b in zip(before,after)),
                    tied=any(list(r['logits'].values()).count(max(r['logits'].values()))>1 for r in before+after))
                items.append(item)
            info=ref[arm]['groups']['all']
            changes=[r['word']-r['target'] for r in items]
            result=dict(items=items,p=flips(changes),n=24,positive=sum(x>0 for x in changes),negative=sum(x<0 for x in changes),
                 target=sum(r['target'] for r in items),word=sum(r['word'] for r in items),tied=sum(r['tied'] for r in items),
                 untied_target=sum(r['target'] for r in items if not r['tied']),untied_word=sum(r['word'] for r in items if not r['tied']))
            for k,j in [('target','target'),('word','cue')]:
                assert result[k]==round(48*info['by_type'][j]['switch'])
            assert result['p']==info['two_sided']
            out[arm]=result
        out['aligned']=sum(r['action']==(('east' if k.endswith('_base') else 'west') if t['axis'] in ('north','south') else ('south' if k.endswith('_base') else 'north')) for t in ts for k,r in table[t['id']].items())
        assert all(len(tbl)==6 for tbl in table.values())
        out['controls']=controls[tag]['all']
        if tag=='4B':
            ctl={z['id']:z for z in rows('neutral_calls')}
        else:
            ctl={}
            for z in rows('controls_'+('1p5b' if tag=='1.5B' else '7b')):ctl.setdefault(z['id'],{})[z['condition']]=z['answer']
        out['removal']={}
        for arm in ('base','same','edit','equal','drop'):
            ds=[];goal_options=[]
            for t in ts:
                data={**table[t['id']],**ctl[t['id']]}
                v=[];base=[];possible=0;certain=0
                for a in 'AB':
                    z=data[a+'_'+arm];g=t['targets'][a]['axis']
                    v.append(int(z['action']==g));base.append(int(data[a+'_base']['action']==g))
                    possible+=z['logits'][g]==max(z['logits'].values())
                    certain+=z['logits'][g]>max(s for d,s in z['logits'].items() if d!=g)
                ds.append(sum(v)-sum(base));goal_options.append([sum(v),possible,certain])
            q=out['controls'][arm]
            assert sum(v[0] for v in goal_options)==q['correct']
            assert sum(v[0]==2 for v in goal_options)==q['both']
            out['removal'][arm]=dict(better=sum(d>0 for d in ds),worse=sum(d<0 for d in ds),same=sum(d==0 for d in ds),
                any_tie_max=sum(v[1] for v in goal_options),strict_min=sum(v[2] for v in goal_options),by_room=ds)
    return summary
def report(data):
    p=read('primary');f=read('follow');m=read('mech_new_summary');tr=read('transfer')
    text=['# 第八轮实验核对表','','新数据为三批互不重叠的 48、24、24 个开局。可达表示朝正确方向迈出首步后，还有足够步数沿引擎验证的参考路线到达。所有模型都在本地 dsh 框架下选择工具参数。没有自主续走。','','## 1　新样本检验与独立复验','','主批次只在先 y 后 x 的南北目标上比较等义改写，每项 24 个开局。复验是在主批次的次要分析后另选 24 个开局，只检验先 x、无探索偏好的一项。','',
    '|批次与条件|原句正确|等义句正确|损失|恢复|错换错|p|','|---|---:|---:|---:|---:|---:|---:|']
    for label,r,pval in [('主批，双目标',p['groups']['NS']['dual_yx_same'],p['tests']['dual']['holm']),('主批，仅到达',p['groups']['NS']['route_yx_same'],p['tests']['route']['holm']),('复验，仅到达',f['xy'],f['test']['p'])]:
        v=r['all']
        text.append(f"|{label}|{v['base']}|{v['alt']}|{v['lost']}|{v['gained']}|{v['both_wrong_switch']}|{pval:.4g}|")
    text+=['','主批 p 值经 Holm 校正。复验为单项精确配对检验。三项均未过 0.05。原句正确数限制能观测到的损失。复验中所有损失都来自正南目标，不能声称对南北对称。参见 [完整主表](primary.md)、[复验明细](follow.json) 及 [第七轮复核](reeval.md)。','',
    '## 2　切换 A/B 目标和改无关轴的方向词','','另一批 24 个新房间，每张都有相距四格、分别离起点两步的 A 和 B。地图与目标标记固定。每个房间有两个目标设置与两个措辞版本，共四份输入。横向比较两次改目标，纵向比较两次改说明。两个分母各为 48，推断单位是 24 个房间。','',
    '|模型|措辞|改目标换向 / 48|改说明换向 / 48|说明影响更大的房间|相反|打平|无并列时目标 / 说明换向次数|',
    '|---|---|---:|---:|---:|---:|---:|---:|']
    for tag,rec in data.items():
        for arm,label in [('edit','只改方向'),('same','等义改写')]:
            r=rec[arm]
            text.append(f"|{tag}|{label}|{r['target']}|{r['word']}|{r['positive']}|{r['negative']}|{24-r['positive']-r['negative']}|{r['untied_target']} / {r['untied_word']}（{24-r['tied']} 房）|")
    text+=['','同一局内两次比较的均值差作双侧符号翻转枚举，原始值和逐局结果在 [observations.json](observations.json)。这些是探索性结果。目标字母与方向词不同类，坐标说明在这批地图中从不决定正确方向。4B 输入中单改方向与改目标各差一个词元，另外两个模型的分词不同。','',
    '## 3　删句和替换说明的检查','','下表显示正确首步次数，分母 48。括号内是同一张图切换目标 A 和 B 两次都正确的房间数，分母 24。最后一列包含每张图的两种目标与三种原始坐标措辞，共 144 次提案。','',
    '|模型|正确坐标说明|反向约定|等义说明|地点用字母标记|删除说明|跟随坐标方向词 / 144|',
    '|---|---:|---:|---:|---:|---:|---:|']
    for tag,r in data.items():
        cells=[str(r['controls'][k]['correct'])+'（'+str(r['controls'][k]['both'])+'）' for k in ('base','edit','same','equal','drop')]
        text.append('|'+tag+'|'+'|'.join(cells)+'|'+str(r['aligned'])+'|')
    text+=['','换成“地点用字母标记”只在 4B 确保与原句同为 481 个词元且 A/B 目标位置相同。替换还可能提高字母显著性。删句也改变提示长度。两项均在看到 4B 原句低分后追加，未留出独立地图。','',
    '## 4　内部干预','','旧局面 c25 筛选第 20 层第 12 头，以同层第 16 头为向量变化范数接近的对照。第 16 个输出词元是工具前缀末位，替换后读取下一方向。比较哪个头能使正确方向分差更接近提供方。各列为候选更近、更远或相同的局数，随后是接收方原先的正确数和干预后的正确数。','',
    '|样本|更近 / 更远 / 相同|p|干预前|第 12 头|对照第 16 头|第 24 层整段残差|',
    '|---|---:|---:|---:|---:|---:|---:|']
    for st,label in [('dual','双目标，24 局'),('route','仅到达，24 局')]:
        q=m['candidate_control'][st+'_same'];g=m['groups'][st+'_same_restore']
        vals=[g[k]['all']['full'] for k in ['20_h12','20_h16','24_residual']]
        text.append(f"|{label}|{q['positive']} / {q['negative']} / {q['zero']}|{q['holm']:.5g}|{vals[0]['before_correct']}|"+"|".join(str(x['after_correct']) for x in vals)+'|')
    v=tr['primary'];a=[tr['groups']['equal_to_base_'+k]['all'] for k in ['20_h12','20_h16','24_residual']]
    text.append(f"|A/B 任务，48 次|{v['positive']} / {v['negative']} / {v['zero']}|{v['p']:.5g}|{a[0]['before']}|"+"|".join(str(x['after']) for x in a)+'|')
    text+=['','前两行是把原句内部向量移入等义句，p 值按这两项做 Holm 校正。最后一行为追加分析，等长中性说明移入坐标说明，先在每个房间平均两目标再按 24 个房间检验。p 对应分差接近程度，不能用来证明动作改善。第 24 层替换的信息量更大。','',
    '## 5　同样的工具能否按要求选择方向','','|模型|直接指定工具参数 / 4|只给字符图 / 12|明说目标方位 / 12|','|---|---:|---:|---:|']
    for tag,rec in read('calibration')['models'].items():
        text.append('|'+tag+'|'+'|'.join(str(rec[k]['correct']) for k in ['literal','ascii','bearing'])+'|')
    text+=['','后两列使用主批前 12 个开局，改变了输入结构和可读线索，属于事后诊断。[原始结构下的三模型复核](matched.md) 另列。不能用这些数值推断模型总体能力或参数规模效应。']
    return '\n'.join(text)+'\n'
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('create','verify')
    out=compare();text=report(out)
    if sys.argv[1]=='create':
        save(P,out)
        with M.open('x') as f:f.write(text)
    assert out==load(P) and M.read_text()==text
    print('PASS paired controls, action counts and room-weighted comparisons')
