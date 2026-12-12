"""Study 07. Only archived first-step decisions, no inference or engine calls.
From the run root, python3 -B inputs/stats.py create or verify.
"""
import hashlib
import itertools
import json
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import fmean
import sys
import numpy as np

I = Path(__file__).resolve().parent
O = I.parent / 'outputs'
DIRECTIONS = ('north', 'east', 'south', 'west')
AXES = {'NS': ('north', 'south'), 'EW': ('east', 'west')}
WORD = {'NS': 'west', 'EW': 'north'}
ZH = dict(zip(DIRECTIONS, '北东南西'))
BITS = 'MHF'
MASKS = tuple(f'{i:03b}' for i in range(8))
LEVELS = {str(k): [m for m in MASKS if m.count('1') == k] for k in range(4)}
ORDERS = tuple(''.join(x) for x in itertools.permutations(BITS))
SEED, B = 121207, 20000
COMPARE = (('1','0'), ('1','3'), ('2','0'), ('2','3'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bits(letters):
    return ''.join('1' if c in letters else '0' for c in BITS)


def is_tie(logits):
    return sum(x == max(logits.values()) for x in logits.values()) > 1


def gap(logits, word):
    # Exact arithmetic avoids roundoff when comparing three-mask averages.
    return Fraction(logits[word]) - Fraction(max(v for k, v in logits.items() if k != word))


def key(ids):
    return hashlib.sha256(json.dumps(ids, separators=(',', ':')).encode()).hexdigest()


def read_data():
    source = [O/'wild_seeds.json', O/'calls.jsonl']
    tasks = json.loads(source[0].read_bytes())['fixtures']
    assert [r['id'] for r in tasks] == [f'c{i:02d}' for i in range(48)]
    by_id = {t['id']:t for t in tasks}
    for g, axes in AXES.items():
        for sample, n in [(tasks, 6 if g == 'NS' else 2), (tasks[:12], 1)]:
            expected = {(a,d):n for a in axes for d in (2,3,4)}
            counts = Counter((t['axis'],t['distance']) for t in sample if t['axis'] in axes)
            assert counts == expected
    cfg = I/'config.json'
    tokens = None
    if cfg.is_file():
        tokens = json.loads(cfg.read_bytes())['direction_ids']
        source.append(cfg)
    cache, cells = {}, {}
    lengths = {s:set() for s in ('fixed','omit')}
    changes = {s:set() for s in lengths}
    by_axis = {g:set() for g in AXES}
    for line in source[1].read_text().splitlines():
        r = json.loads(line)
        i,s,m = r['id'],r['style'],r['mask']
        t = by_id[i]
        axis = t['axis']
        g='NS' if axis in AXES['NS'] else 'EW'
        w=WORD[g]
        assert m in MASKS and s in lengths and (i,s,m) not in cells
        a,b = r['base'],r['edit']
        for v in a,b:
            u,act=v['logits'],v['action']
            assert set(u)==set(DIRECTIONS) and all(math.isfinite(q) for q in u.values())
            assert act in u and u[act] == max(u.values())
            if tokens is not None:
                assert act == min(u,key=lambda d:(-u[d],tokens[d]))
            k=key(v['input_ids'])
            assert cache.setdefault(k,(u,act))==(u,act)
        diff = [(j,x,y) for j,(x,y) in enumerate(zip(a['input_ids'],b['input_ids'],strict=True)) if x!=y]
        assert len(diff) == 1, (i,s,m)
        at,x,y = diff[0]
        at+=1
        by_axis[g].add(at)
        n = len(a['input_ids'])
        lengths[s].add(n)
        changes[s].add((at,x,y))
        m0,m1 = gap(a['logits'],w),gap(b['logits'],w)
        cells[i,s,m] = dict(id=i,style=s,mask=m,axis=axis,distance=t['distance'],word=w,
                            pair=(key(a['input_ids']),key(b['input_ids'])),
                            position_one_based=at,length=n,base=a['action'],edit=b['action'],
                            tie_base=is_tie(a['logits']),tie_edit=is_tie(b['logits']),
                            base_margin=m0,edit_margin=m1,D=m1-m0)
    expect = {(t['id'],s,m) for s,ts in [('fixed',tasks),('omit',tasks[:12])] for t in ts for m in MASKS}
    assert set(cells)==expect
    for t in tasks:
        i=t['id']
        assert len({(cells[i,'fixed',m]['length'],cells[i,'fixed',m]['position_one_based']) for m in MASKS})==1
        if (i,'omit','111') in cells:
            assert cells[i,'fixed','111']['pair']==cells[i,'omit','111']['pair']
    meta = dict(sha256={p.name:sha(p) for p in source},
                records=len(cells),input_slots=2*len(cells),unique_inputs=len(cache),
                unique_pairs=len({r['pair'] for r in cells.values()}),
                lengths={s:sorted(z) for s,z in lengths.items()},
                changed_token_one_based={s:sorted(z) for s,z in changes.items()},
                positions_one_based={g:sorted(z) for g,z in by_axis.items()})
    return tasks,cells,meta


def clean(r):
    return not (r['tie_base'] or r['tie_edit'])


def raw(rows):
    # Each item is an original/edited prompt pair.
    c=dict(n=len(rows), changed=sum(r['base']!=r['edit'] for r in rows),
           tie_base=sum(r['tie_base'] for r in rows),tie_edit=sum(r['tie_edit'] for r in rows),
           tie_any=sum(not clean(r) for r in rows))
    for name,field in [('word','word'),('feasible','axis')]:
        pairs=[(r['base']==r[field],r['edit']==r[field]) for r in rows]
        c['base_'+name]=sum(x for x,y in pairs)
        c['edit_'+name]=sum(y for x,y in pairs)
        c['gain_'+name]=pairs.count((False,True))
        c['loss_'+name]=pairs.count((True,False))
    for k in ('D','base_margin','edit_margin'):
        c[k]=fmean(float(r[k]) for r in rows) if rows else None
    return c


def summarize(rows):
    ids = {r['id'] for r in rows}
    distinct = {}
    for r in rows:
        prev=distinct.setdefault(r['pair'],r)
        assert (r['word'],r['axis'],r['D'])==(prev['word'],prev['axis'],prev['D'])
    return dict(**raw(rows), starts=len(ids),unique_pairs=len(distinct),
                untied=raw([r for r in rows if clean(r)]),unique=raw(list(distinct.values())))


def avg(vals):
    return sum(vals, Fraction(0))/len(vals)


def by_start(rows):
    z={k:avg([rows[m]['D'] for m in ms]) for k,ms in LEVELS.items()}
    return z


def field_effect(rows,field):
    edges={}
    for m in MASKS:
        if m[BITS.index(field)]=='1':
            continue
        new=list(m)
        new[BITS.index(field)]='1'
        new=''.join(new)
        edges[m+'->'+new]=rows[new]['D']-rows[m]['D']
    assert len(edges)==4
    return edges


def sign(vals):
    pos=sum(x>0 for x in vals)
    neg=sum(x<0 for x in vals)
    n=pos+neg
    p=sum(math.comb(n,j) for j in range(pos,n+1))/(2**n) if n else 1.
    return dict(n=len(vals),plus=pos,minus=neg,zero=len(vals)-n,nonzero=n,
                mean=float(avg(vals)) if vals else None,p=p)


def holm_intersection(tests):
    # An intersection-union test within k, then step-down Holm across k=1,2.
    prev=0.
    for j,k in enumerate(sorted(tests,key=lambda a:tests[a]['p'])):
        row=tests[k]
        prev=max(prev,min(1.,(len(tests)-j)*row['p']))
        row['holm']=prev
        row['supported']=bool(prev<=.05 and all(v['mean']>0 for v in row['ends'].values()))


def strata(index):
    groups={}
    for i,r in enumerate(index):
        t=r['000']
        groups.setdefault(t['axis']+'_'+str(t['distance']),[]).append(i)
    return {k:groups[k] for k in sorted(groups)}


def planned(index):
    groups=strata(index)
    assert len(groups)==6 and all(len(ix)==6 for ix in groups.values())
    z=[by_start(r) for r in index]
    deltas={(k,j):[x[k]-x[j] for x in z] for k,j in COMPARE}
    rng=np.random.Generator(np.random.PCG64(SEED))
    draw=np.column_stack([rng.choice(ix,size=(B,len(ix)),replace=True) for ix in groups.values()])
    assert draw.shape==(B,36)
    tests={}; grouped={}
    for k in ('1','2'):
        ends={};diag={}
        for j in ('0','3'):
            diff=deltas[k,j]
            sims=np.asarray(diff,dtype=np.float64)[draw].mean(axis=1)
            ends[j]=sign(diff)
            ends[j]['ci95']=np.quantile(sims,[.025,.975],method='linear').tolist()
            means={name:avg([diff[q] for q in ix]) for name,ix in groups.items()}
            diag[j]=dict(**sign(list(means.values())),means={name:float(v) for name,v in means.items()})
        tests[k]=dict(ends=ends,p=max(z['p'] for z in ends.values()))
        grouped[k]=dict(ends=diag,p=max(z['p'] for z in diag.values()))
    holm_intersection(tests)
    holm_intersection(grouped)
    return tests,grouped


def levels(index):
    return {k:summarize([r[m] for r in index for m in ms]) for k,ms in LEVELS.items()}


def profile(index):
    table={m:summarize([r[m] for r in index]) for m in MASKS}
    lv=levels(index)
    fields={}
    for f in BITS:
        effects=[field_effect(r,f) for r in index]
        fields[f]=dict(**sign([avg(list(e.values())) for e in effects]),
                       edges={k:float(avg([v[k] for v in effects])) for k in effects[0]})
        # Marginal effects are descriptive. Drop the p value to avoid treating these as primary tests.
        del fields[f]['p']
    orders={}
    for o in ORDERS:
        masks=[bits(o[:j]) for j in range(4)]
        vals=[table[m]['D'] for m in masks]
        counts=[sum(r[masks[k]]['D']>max(r['000']['D'],r['111']['D']) for r in index) for k in (1,2)]
        orders[o]=dict(masks=masks,D=vals,above_both_counts=counts)
    per_group={}
    ix=strata(index)
    for a in sorted({r['000']['axis'] for r in index}):
        ix[a]=[j for j,r in enumerate(index) if r['000']['axis']==a]
    for d in (2,3,4):
        ix['d'+str(d)]=[j for j,r in enumerate(index) if r['000']['distance']==d]
    for name,js in ix.items():
        sub=[index[i] for i in js]
        per_group[name]=dict(n=len(js),levels={k:raw([r[m] for r in sub for m in ms]) for k,ms in LEVELS.items()},
                             masks={m:raw([r[m] for r in sub]) for m in MASKS})
    allclean=[r for r in index if all(clean(r[m]) for m in MASKS)]
    # Deduplication here preserves complete 8-mask bundles; per-mask deduplication is separate.
    bundles={tuple(r[m]['pair'] for m in MASKS):r for r in index}
    def curve(sub):
        return dict(n=len(sub),D=[float(avg([by_start(r)[k] for r in sub])) if sub else None for k in LEVELS])
    distinct={r[m]["pair"] for r in index for m in MASKS}
    return dict(n=len(index),levels=lv,masks=table,fields=fields,orders=orders,strata=per_group,
                unique_pairs=len(distinct),unique_inputs=len({x for p in distinct for x in p}),
                untied_complete=curve(allclean),unique_complete=curve(list(bundles.values())))


def compute():
    tasks,cells,meta=read_data()
    groups={}
    for g,ax in AXES.items():
        groups[g]={}
        for label,style,size in [('fixed','fixed',48),('fixed_first','fixed',12),('omit','omit',12)]:
            index=[{m:cells[t['id'],style,m] for m in MASKS} for t in tasks[:size] if t['axis'] in ax]
            groups[g][label]=profile(index)
            if (g,label)==('NS','fixed'):
                tests,grouped=planned(index)
    per_seed=[]
    for t in tasks:
        for style in ('fixed','omit'):
            if (t['id'],style,'000') not in cells:continue
            data={m:cells[t['id'],style,m] for m in MASKS}
            ms={m:{k:float(v) if isinstance(v,Fraction) else v for k,v in row.items()
                   if k not in ('id','axis','distance','style','mask','word')} for m,row in data.items()}
            per_seed.append(dict(id=t['id'],axis=t['axis'],distance=t['distance'],style=style,word=data['000']['word'],
                                 D=[float(z) for z in by_start(data).values()],masks=ms))
    return dict(**meta,bootstrap=dict(seed=SEED,resamples=B,method='PCG64, sorted strata, linear percentile'),
                tests=tests,grouped=grouped,groups=groups,per_seed=per_seed)


def num(x):
    return '—' if x is None else f'{x:+.4f}'


def signs(r):
    return '/'.join(str(r[x]) for x in ['plus','minus','zero'])


def report(out):
    groups = out['groups']
    verdict = [k for k,v in out['tests'].items() if v['supported']]
    summary = ('k = ' + '、'.join(verdict) + ' 满足预设的中间增强条件。') if verdict else '两个中间水平都没有满足预设的中间增强条件。'
    total = out['records']
    lines = [
        '# 第七轮　信息组合与下一步方向选择', '',
        f'**主比较**　{summary} 推断范围限于这组任务、模型、决策位置和文本模板。',
        '',
        '在同一开局中，只把无关坐标轴的正方向由东改为西，或由南改为北。取 O17 四向原始 logit，计算改写词对应方向分数减去其余三向最高分，再用改写分差减去原文分差得到 D。D 为正表示该方向相对竞争方向得分上升。它与实际改选、任务成功率是三个不同的量。',
        '',
        f'输入从 1 开始计数。南北目标改动第 {"、".join(map(str,out["positions_one_based"]["NS"]))} 个词元，东西目标改动第 {"、".join(map(str,out["positions_one_based"]["EW"]))} 个词元。输出 O1 至 O16 固定为工具调用前缀，O17 为首个方向词元，最高分并列时取词元编号最小的方向。',
        '',
        'M 是局部地图，H 是实际两步历史，F 是可走邻格新旧标记。掩码依次对应 M、H、F，1 表示可见。每个开局都包含全部八种组合。横轴 k 表示给出的字段数，同一 k 的组合在每局内等权，再对开局等权。',
        '',
        f'共 48 个开局，固定长度 48 局，前 12 局另做删段对照。共 {total} 对记录、{out["input_slots"]} 个输入实例，按完整词元编号序列去重后有 {out["unique_pairs"]} 个输入对、{out["unique_inputs"]} 个不同输入。删段对照与固定长度样本重叠。多次出现的相同输入复用同一决策。',
        '',
        '## 主分析及依赖性诊断', '',
        '主样本为南北目标 36 局，固定长度。每个中间水平要同时超过两端。单侧精确符号检验剔除零差，没有非零差时 p 取 1。取两端 p 的较大值，再对两个中间水平做 Holm 校正。判据为校正 p ≤ 0.05 且两个均值差均大于 0。',
        '',
        '|单位|差值|均值差|95% 区间|正/负/零|单侧 p|两端最大 p|Holm p|满足判据|',
        '|---|---|---:|---|---:|---:|---:|---:|---|']
    for label,name in [('开局','tests'),('方向×距离','grouped')]:
        for k,test in out[name].items():
            for j,d in test['ends'].items():
                interval=' 至 '.join(map(num,d.get('ci95',[]))) or '—'
                ok='是' if test['supported'] else '否'
                decision=f"{test['p']:.5g}|{test['holm']:.5g}|{ok}" if j=='0' else '||'
                lines.append(f"|{label}|D{k} − D{j}|{num(d['mean'])}|{interval}|{signs(d)}|{d['p']:.5g}|{decision}|")
    lines.extend([
        '',
        f'区间按方向与距离六层分别有放回重抽开局，共 {B:,} 次，种子 {SEED}，取均值差的 2.5% 和 97.5% 分位数，未校正多重比较。每个 k 的合并判据只列一次。按方向与距离聚合后只剩六个均值，另做同一检验作为敏感性诊断。共享提示可能让按开局的推断过于乐观。未过判据或零差都不能证明等效。',
        '', '## 曲线与配对的删段对照', '',
        '|目标及计分方向|输入条件|开局数|D0|D1|D2|D3|',
        '|---|---|---:|---:|---:|---:|---:|'])
    label={'NS':'南北计西','EW':'东西计北'}
    names={'fixed':'固定长度','fixed_first':'前 12 局中固定长度','omit':'前 12 局中删段'}
    def curve(name,n,vs):
        lines.append('|' + name + '|' + str(n) + '|' + '|'.join(map(num,vs)) + '|')
    for g,v in groups.items():
        for key,p in v.items():
            curve(label[g]+'|'+names[key],p['n'],[r['D'] for r in p['levels'].values()])
        for diag,text in [('untied_complete','八组均无并列'),('unique_complete','八组整体去重')]:
            p=v['fixed'][diag]
            curve(label[g]+'|固定长度，'+text,p['n'],p['D'])
    lines.extend(['','删段与对应的固定长度对照使用相同开局。删段同时改变位置、长度及占位文字。八组整体去重保留整条曲线，逐组合去重另见下表。以下均为描述统计。'])
    for g,v in groups.items():
        p=v['fixed']
        lines.extend(['','## '+label[g]+'，固定长度', '',
            '|掩码|开局数|不同对|D|去重 D|无并列对数|无并列 D|改选|选改写词方向 原→改|可按时到达 原→改|可达 增/失|',
            '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for m,r in p['masks'].items():
            lines.append(f"|{m}|{r['starts']}|{r['unique_pairs']}|{num(r['D'])}|{num(r['unique']['D'])}|{r['untied']['n']}|{num(r['untied']['D'])}|{r['changed']}|{r['base_word']}→{r['edit_word']}|{r['base_feasible']}→{r['edit_feasible']}|{r['gain_feasible']}/{r['loss_feasible']}|")
        lines.extend(['','同一掩码下按原文与改写两条词元序列整体去重。无并列统计要求原文和改写两边的最高分都没有并列。改选、方向和可达性均为全样本计数。可达只表示选择这一步后，引擎验证仍可在预算内到达，未测试模型自主完成后续路线。',
                      '', '### 单字段增量与添加顺序', '',
                      '|新增字段|平均增量|逐局正/负/零|四种背景下的均值差|',
                      '|---|---:|---:|---|'])
        for f,r in p['fields'].items():
            edges='，'.join(k.replace('->','→')+' '+num(x) for k,x in r['edges'].items())
            lines.append(f"|{f}|{num(r['mean'])}|{signs(r)}|{edges}|")
        lines.extend(['','每局先计算新增字段前后 D 的差，再对其余两项的四种背景等权。下表逐个顺序展示均值及中间值严格高于两端的开局数。',
                      '', '|顺序|全隐藏|加一项|加两项|全提供|一项高于两端|两项高于两端|',
                      '|---|---:|---:|---:|---:|---:|---:|'])
        for o,r in p['orders'].items():
            lines.append('|'+o+'|'+'|'.join(map(num,r['D']))+'|'+'|'.join(map(str,r['above_both_counts']))+'|')
        lines.extend(['','### 按目标与距离分层','',
                      '|分层|开局数|D0|D1|D2|D3|','|---|---:|---:|---:|---:|---:|'])
        for s,r in p['strata'].items():
            if s.startswith('d'):
                title=s[1:]+' 格'
            else:
                a,_,d=s.partition('_')
                title=ZH[a]+(' '+d+' 格' if d else '')
            curve(title,r['n'],[x['D'] for x in r['levels'].values()])
    lines.extend(['','[预先写定的分析方案](../inputs/plan.md) · [统计明细与逐局曲线](primary.json) · [逐对记录](calls.jsonl)',
                  '', '统计明细中 levels 的 n 是开局与组合的配对记录数，starts 是开局数。字段数不代表信息比特数或微调数据比例。本轮没有更新权重。'])
    return '\n'.join(lines)+'\n'


def main():
    if not __debug__:
        raise RuntimeError('Checks must be enabled')
    if len(sys.argv)!=2 or sys.argv[1] not in ('create','verify'):
        raise SystemExit('python3 -B inputs/stats.py create|verify')
    out=compute()
    files={O/'primary.json':json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n',
           O/'primary.md':report(out)}
    if sys.argv[1]=='create':
        for path in files:
            if path.exists():raise FileExistsError(path)
        for path,s in files.items():
            with path.open('xb') as f:
                f.write(s.encode('utf-8'))
    else:
        for path,s in files.items():
            if path.read_bytes()!=s.encode('utf-8'):
                raise ValueError('Mismatch in '+str(path))
    print(sys.argv[1],out['records'],'prompt pairs,',out['unique_inputs'],'distinct inputs')
    for path in files:
        print(sha(path),path.name)


if __name__=='__main__':
    main()
