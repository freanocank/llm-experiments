"""Check original dsh calls, model-only interventions, and all saved residual fingerprints."""
from collections import defaultdict
from statistics import mean
import sys
import numpy as np
from cuepatch import I,O,DATA,BANK,LOCK,SOURCE,ARMS,DEPTH,sites,load,lines,save,sha,seal,fingerprint
from evaluate import margin,tied,tokcheck,verify_model
from policy import choose,DIR
from advice import cue,prefix,rule,setup
from arena import trigger

def audit(full):
    seal()
    setup(False)
    tc=tokcheck() if full else None
    cases={r['id']:r for r in load(O/'wild_seeds.json')['fixtures']}
    archived={r['id']:r for r in lines(O/'base.jsonl') if r['trigger'] is not None}
    rows=lines(DATA)
    assert len(rows)==len(archived)==27 and set(archived)=={r['id'] for r in rows}
    group=defaultdict(list)
    excluded=[]
    with np.load(BANK,allow_pickle=False) as bank:
        assert len(bank.files)==27*9
        for s,r in zip(lines(SOURCE),rows,strict=True):
            i=s['id'];a=archived[i];t=cases[i];ep=prefix(a)
            assert r['id']==i and s['trigger']==r['trigger']==a['trigger']==trigger(t,ep)
            good=rule(t,ep)
            assert good==s['good']==r['good']
            if not good:excluded.append(i)
            raw=s['answers']
            for arm in ARMS:
                q=raw[arm]
                verify_model(q,cue(t,ep,arm),tc)
                assert r['base_margin'][arm]==margin(q,good)
                for l in DEPTH:
                    k=f'{i}_{arm}_{l}'
                    arr=bank[k]
                    assert arr.shape==(2560,) and arr.dtype.str=='<u2'
                    assert np.isfinite((arr.astype('<u4')<<16).view('<f4')).all()
                    assert fingerprint(arr)==r['hashes'][k]
                group[arm].append((q,q,q,good))
            vi,ii,wi=[raw[k]['input_ids'] for k in ARMS]
            assert sum(x!=y for x,y in zip(vi,ii,strict=True))==4 and len(vi)-len(wi)==4
            for z,(rec,don,l) in zip(r['patch'],sites(),strict=True):
                assert (z['receiver'],z['donor'],z['depth'])==(rec,don,l)
                assert z['events']==[dict(layer=l,site='residual',before=r['hashes'][f'{i}_{rec}_{l}'],after=r['hashes'][f'{i}_{don}_{l}'])]
                assert z['action']==choose(z['logits']) and set(z['logits'])==set(DIR)
                assert z['margin']==margin(z,good)
                if rec==don or l==32:
                    assert all(z[k]==raw[don][k] for k in ('logits','action','top_id','top'))
                group[f'{rec}_{don}_{l}'].append((z,raw[rec],raw[don],good))
    assert len(excluded)==1 and len(group)==13
    repeated={}
    for j,r in enumerate(lines(SOURCE)):
        signature=tuple(tuple(r['answers'][a]['input_ids']) for a in ARMS)
        if signature in repeated:
            k=repeated[signature]
            assert rows[k]['patch']==rows[j]['patch']
            assert {rows[k]['id'],rows[j]['id']}=={'w15','w23'}
        else:repeated[signature]=j
    assert len(repeated)==26
    stats={}
    for k,g in group.items():
        assert len(g)==27
        d=[margin(z,p)-margin(a,p) for z,a,b,p in g if p]
        stats[k]=dict(n=len(g),eligible=len(d),distinct_new=sum(g[j][0]['action'] in g[j][3] for j in repeated.values()),new=sum(z['action'] in p for z,a,b,p in g),
            changed=sum(z['action']!=a['action'] for z,a,b,p in g),
            donor_same=sum(z['action']==b['action'] for z,a,b,p in g),
            ties=sum(tied(z) for z,a,b,p in g),
            mean_margin=mean(margin(z,p) for z,a,b,p in g if p),
            mean_delta=mean(d),positive=sum(v>0 for v in d),negative=sum(v<0 for v in d),
            zero=d.count(0),good_ties=sum(margin(z,p)==0 for z,a,b,p in g if p))
    return dict(triggers=27,base_replays=81,recomputations=270,vectors=243,
        no_new_neighbor=excluded,statistics=stats,sha256={p.name:sha(p) for p in
        (LOCK,SOURCE,DATA,BANK,I/'cuepatch_check.py',I/'evaluate.py')})

def report(d):
    s=d['statistics']
    names={'valid':'正确','inverted':'相反','word':'问号'}
    rows=['# 四方向提示能否通过一个输出位置改变下一步？','',
          f"从原地牢的 27 个首次重复点回放，每个点有三条原始 Agent 提案。正确标注、相反标注、问号条件分别选中新格 {s['valid']['new']}、{s['inverted']['new']}、{s['word']['new']} 次。其中 {d['no_new_neighbor'][0]} 没有可用的新格，保留在动作分母，分差只在其余 26 个点计算。",'',
          '接收方保留自己的文字输入和先前缓存。在固定工具前缀末词 O16，换入同一局面对应供体的整层残差，重算方向首词 O17。分差取新格方向最高 logit 减其他方向最高 logit，变化相对原接收方。改选和供体同向按四方向计数。','',
          '| 接收方 | 供体 | 层 | 新格 /27 | 改选 /27 | 供体同向 /27 | 最高分并列 | 平均分差变化 /26 |',
          '|---|---|---:|---:|---:|---:|---:|---:|']
    for a,b,l in sites():
        v=s[f'{a}_{b}_{l}']
        rows.append(f"| {names[a]} | {names[b]} | {l} | {v['new']} | {v['changed']} | {v['donor_same']} | {v['ties']} | {v['mean_delta']:+.3f} |")
    a=s['inverted_valid_24'];b=s['valid_inverted_24']
    rows+=['',f"在第 24 层，给相反提示换入正确提示的向量后，{a['new']}/26 个有新格的局面选择新格，分差上升 {a['positive']}/26 次。反向替换后仅 {b['new']}/26 选择新格，分差下降 {b['negative']}/26 次。",'',
      'w15 与 w23 的三组输入均相同，逐项替换结果也完全相同。作为追加核验，把这两点合并后，有新格的独特输入降至 25 组。'+f"此时第 24 层正向及反向替换选择新格分别为 {a['distinct_new']}/25、{b['distinct_new']}/25。",'',
      '两条有标注的输入只换四个词元。问号条件保留方向名称，但分词短四个词元，无法完全分离标注内容与长度。自身替换复现原输出，第 32 层替换直接复现供体，均为流程校验。这里的目标是走到可见可走的未访邻格，未判断该步是否更接近终点。','',
      '本项是看过原提案后追加的阳性对照。81 条原始回放与 270 次后缀重算共享 27 个触发点。原始提案由 dsh 收取，替换结果只作离线评分。没有执行后续移动，无法推出通关收益、模型自行维护记忆或单个神经元的作用。','',
      '[方案](../inputs/cuepatch_plan.md) · [逐点分数与指纹](cuepatch_calls.jsonl) · [汇总](cuepatch_summary.json) · [原始提案](advice.jsonl)。从批次根目录执行 `bash inputs/cuepatch_reproduce.sh verify`，`full` 另核对本地模型文件及原始分词。空白结果目录用 `run` 重新计算。']
    return '\n'.join(rows)+'\n'

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'],['full'])
    m=sys.argv[1]
    d=audit(m=='full')
    out=O/'cuepatch_summary.json';txt=O/'cuepatch_report.md'
    if m=='create':
        save(out,d)
        with txt.open('x') as f:f.write(report(d))
    assert d==load(out) and txt.read_text()==report(d)
    print('PASS cuepatch',m,d['triggers'],d['vectors'],d['recomputations'])
