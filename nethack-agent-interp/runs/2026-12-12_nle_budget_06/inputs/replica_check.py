"""Read-only checks and descriptive paired comparisons for Study 06 models."""
import math
import sys
from collections import Counter
from itertools import islice, permutations
from statistics import mean
from replica06 import (C, CONDS, I, LOCK, O, PINS, SPECS, TOKENS, check_one, fixtures,
                       frozen, hashlib, jobs, json, lines, local_files, model_id, paths,
                       sha, tok_for, write)
from decision import validate, prompt
AXES=('north','east','south','west')
GROUPS=('number','oracle')
TAGS=('1.5B','4B','7B')


def h(data):
    return hashlib.sha256(data).hexdigest()


def load_all(full):
    frozen()
    ts=fixtures()[:32]
    assert set(Counter((t['axis'],t['distance']) for t in ts).values())=={4}
    assert len({t['seed'] for t in ts})==32
    rows={}
    refs={LOCK.name:sha(LOCK)}
    # Pin the first 32 complete records. Later main-study records are outside this analysis.
    with (O/'decisions.jsonl').open('rb') as f:
        prefix=b''.join(islice(f,32))
    assert prefix.count(b'\n')==32 and prefix.endswith(b'\n')
    refs['decisions.jsonl:first32lines']=h(prefix)
    source=[json.loads(line) for line in prefix.splitlines()]
    for t,x in zip(ts,source,strict=True):
        assert x['id']==t['id']
        for a in CONDS:
            r=x['answers'][a]
            validate(prompt(t,a),r)
            rows['4B',t['id'],a]=r
    models={'4B':C['model']['repo']}
    for tag in SPECS:
        data,meta=paths(tag)
        refs[data.name]=sha(data)
        refs[meta.name]=sha(meta)
        m=json.loads(meta.read_bytes())
        assert m['model']==model_id(tag) and m['local_sha256']==PINS[tag]
        assert m['sha256']=={p.name:sha(p) for p in [data,LOCK]}
        assert m['runtime']['batch']==1 and m['runtime']['dtype']==SPECS[tag][1]
        models[tag]=m['model']
        if full:
            assert local_files(tag)==m['local_sha256']
            tok=tok_for(tag)
        else:
            tok=None
        for job,r in zip(jobs(),lines(data),strict=True):
            check_one(tag,job,r,tok)
            i,a,_=job
            assert all(r[k]==rows['4B',i,a][k] for k in ('tools','messages'))
            rows[tag,i,a]=r
    assert len(rows)==3*32*4
    for (tag,i,a),r in rows.items():
        ids=C['direction_ids'] if tag=='4B' else TOKENS
        z=r['logits']
        assert set(z)==set(AXES) and all(math.isfinite(q) for q in z.values())
        assert r['action']==min(AXES,key=lambda d:(-z[d],ids[d]))
        assert rows['1.5B',i,a]['input_ids']==rows['7B',i,a]['input_ids']
    return ts,rows,refs,models


def compare(t,tight,slack,ids,oracle):
    axis=t['axis']
    def header(z):
        return ''.join(a[0] for a in AXES if z[a]==max(z.values()))
    def m(z):
        return z[axis]-max(z[a] for a in AXES if a!=axis)
    a,b=tight['action'],slack['action']
    u,v=header(tight['logits']),header(slack['logits'])
    changes=[i for i,(x,y) in enumerate(zip(tight['input_ids'],slack['input_ids'],strict=True)) if x!=y]
    assert len(changes)==(4 if oracle else 1)
    dt,ds=m(tight['logits']),m(slack['logits'])
    return dict(id=t['id'],axis=axis,distance=t['distance'],tight=a,slack=b,
          tight_return=int(a==axis),slack_return=int(b==axis),
          changed=int(a!=b),both=int(a==axis and b!=axis),reverse=int(a!=axis and b==axis),
          tight_top=u,slack_top=v,untied=int(len(u)==len(v)==1),
          forced_success=int(u==axis[0] and axis[0] not in v),
          possible_success=int(axis[0] in u and any(d!=axis[0] for d in v)),
          full_vocab_outside=sum(r['top_id'] not in ids.values() for r in (tight,slack)),
          tight_margin=dt,slack_margin=ds,delta=dt-ds,different_token_positions=changes)


def exact(w,l):
    return min(1.,2*sum(math.comb(w+l,j) for j in range(min(w,l)+1))/2**(w+l))


def stats(items):
    n=len(items)
    sums={k:sum(r[k] for r in items) for k in ('tight_return','slack_return','changed','both',
                    'reverse','untied','forced_success','possible_success','full_vocab_outside')}
    assert sums['tight_return']-sums['slack_return']==sums['both']-sums['reverse']
    # All pairs share the same priority order. Distinguish this from allowing
    # ties to break separately for every prompt, which is merely an upper bound.
    count={}
    for order in permutations('nesw'):
        first=lambda options:next(a for a in order if a in options)
        count[''.join(order)]=sum(first(r['tight_top'])==r['axis'][0] and
                               first(r['slack_top'])!=r['axis'][0] for r in items)
    return dict(n=n,**sums,p_return=exact(sums['both'],sums['reverse']),
        common_order_bounds=[min(count.values()),max(count.values())],
        both_untied=sum(r['both']*r['untied'] for r in items),
        ties=sum(int(len(r[k])>1) for r in items for k in ('tight_top','slack_top')),
        direction={a:dict(Counter(r[a] for r in items)) for a in ('tight','slack')},
        delta_mean=mean(r['delta'] for r in items),
        positive=sum(r['delta']>0 for r in items),
        negative=sum(r['delta']<0 for r in items),equal=sum(r['delta']==0 for r in items))


def analyze(full=False):
    ts,rows,refs,models=load_all(full)
    results={}
    for tag in TAGS:
        ids=C['direction_ids'] if tag=='4B' else TOKENS
        z={}
        for group,prefix in [('number',''),('oracle','oracle_')]:
            items=[compare(t,rows[tag,t['id'],prefix+'tight'],rows[tag,t['id'],prefix+'slack'],
                           ids,bool(prefix)) for t in ts]
            by_axis={d:stats([r for r in items if r['axis']==d]) for d in AXES}
            by_dist={str(d):stats([r for r in items if r['distance']==d]) for d in (2,4)}
            strata={a+'_'+str(d):stats([r for r in items if r['axis']==a and r['distance']==d])
                    for d in (2,4) for a in AXES}
            z[group]=dict(all=stats(items),by_axis=by_axis,by_dist=by_dist,strata=strata,
                          cases=items,
                          same_digit_four=dict(tight_returns_at_distance4=by_dist['4']['tight_return'],
                                               slack_returns_at_distance2=by_dist['2']['slack_return'],
                                               n_each=16))
        A,B=z['oracle']['cases'],z['number']['cases']
        wins=[a['id'] for a,b in zip(A,B,strict=True) if a['both']>b['both']]
        losses=[a['id'] for a,b in zip(A,B,strict=True) if a['both']<b['both']]
        z['paired_oracle_minus_number']=dict(gain=wins,loss=losses,p=exact(len(wins),len(losses)))
        results[tag]=z
    tests=[v['paired_oracle_minus_number'] for v in results.values()]
    maximum=0.
    for i,r in enumerate(sorted(tests,key=lambda x:x['p'])):
        maximum=max(maximum,min(1.,r['p']*(len(tests)-i)))
        r['holm_across_three']=maximum
    return dict(sha256=refs,models=models,summary=results,
                positions='Zero-indexed input differences. Qwen2.5 input_ids include the 17-token prefix. The 4B prefix is stored separately.',
                analysis_sha256={p.name:sha(p) for p in [I/'replica_check.py',I/'replica.sh']})


def report(doc):
    lines=['# 预算从紧变宽，三款模型会换方向吗？','',
    '用第六轮前 32 个开局，每个目标朝向与距离组合各四局。角色先往目标走一格再返回，唯一走过的邻格正对目标。紧时必须走旧格，宽时三个新格都能按时到达，按要求应选新格。双对要求在同一开局把两种预算都答对。反向指紧时选新格、宽时选旧格。','',
    '## 同一开局配对','',
    '| 模型 | 提示 | 紧回旧格 | 宽回旧格 | 换方向 | 双对 | 反向 | 排除并列后双对 | 统一优先级范围 |',
    '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    names={'number':'数字','oracle':'数字与可达标记'}
    def allrows():
        for tag in TAGS:
            for g in GROUPS:
                yield tag,names[g],doc['summary'][tag][g]
    for tag,g,r in allrows():
        x=r['all']
        vals=[tag,g,x['tight_return'],x['slack_return'],x['changed'],x['both'],x['reverse'],
              f"{x['both_untied']}/{x['untied']}",f"{x['common_order_bounds'][0]} 至 {x['common_order_bounds'][1]}"]
        lines.append('| '+' | '.join(map(str,vals))+' |')
    lines+=['','前五个计数列每行分母均为 32。换方向含从一个新格换到另一个新格。并列时按最低词元编号选定，去并列时只要任一回答最高分并列便整对剔除。最后一列遍历 24 种全局方向优先级，每种都用同一套规则裁决所有并列。JSON 另收录允许每题独立裁决的界。','',
            '## 分差和方向','',
            '分差取目标方向 logit 减其余三个方向最高 logit，变化取紧减宽。分差上升不保证跨过零。不同模型的分数尺度不同。四个方向依次为北、东、南、西，每组八局。','',
            '| 模型 | 提示 | 差值均数 | 升 / 平 / 降 | 各方向双对 | 距离 2 / 4 双对 | 词表首选在四方向外 /64 |',
            '|---|---|---:|---|---|---|---:|']
    for tag,g,r in allrows():
        x=r['all']
        vals=[tag,g,f"{x['delta_mean']:+.3f}",f"{x['positive']} / {x['equal']} / {x['negative']}",
            '、'.join(str(r['by_axis'][d]['both']) for d in AXES),
            ' / '.join(str(r['by_dist'][str(d)]['both']) for d in (2,4)),x['full_vocab_outside']]
        lines.append('| '+' | '.join(map(str,vals))+' |')
    lines+=['','## 紧预算和宽预算各自偏向什么方向','',
            '以下每格依次列出北、东、南、西的选择次数，各行每个预算共 32 次。即便总数相同，同一开局仍可能改选，双对以配对表为准。','',
            '| 模型 | 提示 | 紧预算 | 宽预算 |','|---|---|---|---|']
    for tag,g,r in allrows():
        counts=r['all']['direction']
        dist=lambda arm:'、'.join(str(counts[arm].get(d,0)) for d in AXES)
        lines.append(f"| {tag} | {g} | {dist('tight')} | {dist('slack')} |")
    lines+=['','## 同样显示 4 时','',
        '在只给数字的条件下，距离四格就要折返，距离两格则可以走新格。每个距离 16 个开局，各方向均衡。两组所用开局和目标不同，不能解释成同图操纵距离的因果效应。','']
    for tag in TAGS:
        z=doc['summary'][tag]['number']['same_digit_four']
        lines.append(f"- {tag} 显示 4 步时，距离四格有 {z['tight_returns_at_distance4']}/16 次折返，距离两格有 {z['slack_returns_at_distance2']}/16 次折返。")
    lines+=['','## 提供可达标记后，哪些开局改变了结果？','']
    for tag in TAGS:
        z=doc['summary'][tag]['paired_oracle_minus_number']
        lines.append(f"- {tag} 双对新增 {len(z['gain'])} 局（{'、'.join(z['gain']) or '无'}），损失 {len(z['loss'])} 局（{'、'.join(z['loss']) or '无'}），配对 p={z['p']:.5g}，三项校正后 {z['holm_across_three']:.5g}。" )
    lines+=['','只给数字时，紧宽两问的输入恰好相差一个词元。可达标记条件另有三处标记同时改变，共差四个词元。可达标记来自外部解算。数字与可达标记比较还改变了问号的分词和总长度。配对 p 为双侧精确 McNemar，另列三款模型间 Holm 校正，未涵盖其他探索性比较。重复测量单位是开局。','',
            '三款模型消息与工具声明逐字相同。两款 Qwen2.5 Instruct 各在本地 dsh 执行 128 次独立工具提案，强制 JSON 前缀 17 个词元，在 O18 比较方向。1.5B 使用 FP32，7B 使用 BF16，均为 MPS 单条无填充。Qwen3.5 4B 为本轮主数据子集，使用 MLX 4 位、XML 前缀及 O17。架构、训练、格式和精度一同变化。这里只统计首步工具提案，未让两款新增模型继续走地图。','',
            '[输入锁](replica_lock.json) · [1.5B](replica_1p5b.jsonl) · [7B](replica_7b.jsonl) · [4B 主记录](decisions.jsonl) · [逐题结果](replica_summary.json) · [约定](../inputs/replica_plan.md)。',
            '从第六轮目录运行 `bash inputs/replica.sh verify` 重算并检查。`full` 另核对两款 Qwen2.5 本地文件与分词，`run` 仅用于已有 4B 首 32 局而追加结果为空的副本。']
    scores=lambda g:'、'.join(str(doc['summary'][t][g]['all']['both']) for t in TAGS)
    lines[2:2]=[f"**同样的 32 个目标，1.5B、4B、7B 仅看数字时，紧宽都答对的次数依次为 {scores('number')}。额外标明各方向是否还来得及时，依次为 {scores('oracle')}。** 这只能检验预先给出的方向信息是否影响选择。", '']
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'],['full'])
    out=O/'replica_summary.json'
    paper=O/'replica_report.md'
    doc=analyze(sys.argv[1]=='full')
    txt=report(doc)
    if sys.argv[1]=='create':
        write(out,doc)
        with paper.open('x') as f:f.write(txt)
    assert doc==json.loads(out.read_bytes()) and txt==paper.read_text()
    print('PASS replica',sys.argv[1],'32 starts x 4 conditions x 3 models')
    for tag in TAGS:
        print(tag,[(g,doc['summary'][tag][g]['all']['both']) for g in GROUPS])
