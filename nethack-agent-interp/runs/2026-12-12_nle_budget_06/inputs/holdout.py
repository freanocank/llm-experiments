"""Study 06 Qwen2.5 7B replication on the next preselected 32 starts."""
import sys
import math
from itertools import product
from functools import lru_cache
from collections import Counter
from replica06 import (I,O,C,Harness,log_line,CONDS,PINS,SPECS,TOKENS,fixtures,
                       hashlib,json,now,platform,time,lock,prompt,model_id,
                       model_dir,local_files,tok_for,tokenize,lines,check_one,sha,write,
                       frozen as prior_frozen,paths as prior_paths,jobs as prior_jobs)
from replica_check import AXES,compare,exact,stats
from wild_design import visible
from decision import validate
TAG='7B'
LOCK=O/'holdout_lock.json'
DATA=O/'holdout_7b.jsonl'
META=O/'holdout_7b_meta.json'
SUMMARY=O/'holdout_summary.json'
REPORT=O/'holdout_report.md'


def jobs():
    for n,t in enumerate(fixtures()[32:64]):
        j=n%len(CONDS)
        for a in CONDS[j:]+CONDS[:j]:
            yield t['id'],a,prompt(t,a)


def lookup(i,x,rows,geometry):
    ratings=[r['action'] for r in rows if r['condition']==x and
            (not geometry or i==strata_by_id[r['id']])]
    assert len(ratings)==(4 if geometry else 32)
    return min(TOKENS,key=lambda d:(-ratings.count(d),TOKENS[d]))


def training():
    data,meta=prior_paths(TAG)
    rows=lines(data)
    m=json.loads(meta.read_bytes())
    assert m['local_sha256']==PINS[TAG] and sha(data)==m['sha256'][data.name]
    for job,row in zip(prior_jobs(),rows,strict=True):
        check_one(TAG,job,row)
    return rows


def label(t):
    return t['axis']+'_'+str(t['distance'])


def frozen(new=False):
    prior_frozen()
    ts=fixtures()[:64]
    global strata_by_id
    strata_by_id={t['id']:label(t) for t in ts}
    assert len({t['seed'] for t in ts})==64
    for t in ts:
        seen=[t['start']]+t['observed']
        for direction,record in t['reference'].items():
            assert record['path'][0]==direction
            assert (len(record['path'])<=t['distance'])==(direction==t['axis'])
        assert seen[0]==seen[2] and seen[0]!=seen[1]
    assert len({tuple(visible(t,t['initial'])) for t in ts})==64
    for half in (ts[:32],ts[32:]):
        assert Counter(label(t) for t in half)=={d+'_'+str(k):4 for k in (2,4) for d in AXES}
    assert len({q for _,_,q in list(prior_jobs())+list(jobs())})==256
    refs=[I/'holdout_plan.md',I/'holdout.py',I/'holdout.sh',I/'replica06.py',
          I/'replica_check.py',I/'decision.py',I/'dsh.mjs',I/'policy.py',
          I/'config.json',O/'decision_lock.json',O/'wild_seeds.json',O/'replica_lock.json',
          *prior_paths(TAG),O/'replica_summary.json']
    rows=training()
    tasks=[]
    for i,a,q in jobs():
        tasks.append(dict(id=i,condition=a,sha256=hashlib.sha256(q.encode()).hexdigest(),
                 geometry=lookup(strata_by_id[i],a,rows,True),condition_only=lookup(None,a,rows,False)))
    specs=dict(files={p.name:sha(p) for p in refs},model=model_id(TAG),local_sha256=PINS[TAG],tasks=tasks)
    if new and not LOCK.exists():
        assert not any(p.exists() for p in (DATA,META,SUMMARY,REPORT))
        write(LOCK,dict(utc=now(),inputs=specs))
    assert json.loads(LOCK.read_bytes())['inputs']==specs
    return specs


def paths(tag):
    assert tag==TAG
    return DATA,META

def run(tag):
    frozen()
    import torch,transformers,jinja2,numpy,tokenizers
    assert torch.backends.mps.is_available()
    torch.set_num_threads(3)
    data,meta=paths(tag)
    assert not meta.exists()
    begin=now()
    print(begin,tag,'verifying weights',flush=True)
    hashes=local_files(tag)
    tok=tok_for(tag)
    requests=list(jobs())
    rows=lines(data) if data.exists() else []
    assert len(rows)<=len(requests)==128
    for job,row in zip(requests,rows):check_one(tag,job,row,tok)
    print(now(),tag,'templates',len(requests),'already complete',len(rows),flush=True)
    dtype_name=SPECS[tag][1]
    dtype=getattr(torch,dtype_name)
    model=transformers.AutoModelForCausalLM.from_pretrained(model_dir(tag),local_files_only=True,
          trust_remote_code=False,dtype=dtype,attn_implementation='sdpa').to('mps').eval()
    assert len(model.model.layers)==28 and model.dtype==dtype
    C['model']['repo']=model_id(tag)
    def decide(messages,tools,free=False):
        assert not free
        row=tokenize(tok,dict(messages=messages,tools=tools))
        x=torch.tensor([row['input_ids']],device='mps')
        logits=model(x,use_cache=False,logits_to_keep=1).logits[0,-1].float().cpu()
        assert torch.isfinite(logits).all()
        scores={d:logits[k].item() for d,k in TOKENS.items()}
        best=int(logits.argmax())
        direction=min(TOKENS,key=lambda d:(-scores[d],TOKENS[d]))
        return dict(**row,logits=scores,top_id=best,top_logit=logits[best].item(),action=direction)
    t0=time.monotonic()
    with torch.inference_mode(),data.open('a') as out,Harness() as agent:
        for j,job in enumerate(requests[len(rows):],len(rows)+1):
            i,a,q=job
            row=dict(id=i,condition=a,model=C['model']['repo'],**agent.proposal(q,decide))
            check_one(tag,job,row)
            log_line(out,row)
            if j%8==0 or j==1:print(now(),tag,j,round(time.monotonic()-t0,1),flush=True)
    frozen()
    assert len(lines(data))==128
    write(meta,dict(started_utc=begin,ended_utc=now(),resumed_after=len(rows),model=model_id(tag),revision=None,
          runtime=dict(python=platform.python_version(),platform=platform.platform(),torch=torch.__version__,
                       numpy=numpy.__version__,transformers=transformers.__version__,jinja2=jinja2.__version__,
                       tokenizers=tokenizers.__version__,batch=1,device='MPS',dtype=dtype_name,
                       padding=False,use_cache=False,attention='sdpa'),
          local_sha256=hashes,sha256={p.name:sha(p) for p in [data,LOCK]}))
    print(now(),tag,'complete',flush=True)

@lru_cache(None)
def bounds(n,k):
    def low(k):
        if k==0:return 0.
        lo,hi=0.,1.
        for _ in range(70):
            q=(lo+hi)/2
            if sum(math.comb(n,j)*q**j*(1-q)**(n-j) for j in range(k,n+1))<.0125:lo=q
            else:hi=q
        return (lo+hi)/2
    return low(k),1-low(n-k)


def paired(rows):
    n=len(rows)
    u=[x['id'] for x in rows if x['diff']>0]
    v=[x['id'] for x in rows if x['diff']<0]
    if n:
        g,l=bounds(n,len(u)),bounds(n,len(v))
        ci=[g[0]-l[1],g[1]-l[0]]
    return dict(n=n,number=sum(x['number']['both'] for x in rows),
                oracle=sum(x['oracle']['both'] for x in rows),gains=u,losses=v,
                difference=(len(u)-len(v))/n if n else None,ci95=ci if n else None,
                p=exact(len(u),len(v)) if n else None)


def flip(groups):
    net={k:len(x['gains'])-len(x['losses']) for k,x in groups.items()}
    m=abs(sum(net.values()))
    total=2**len(net)
    tail=sum(abs(sum(x*y for x,y in zip(net.values(),signs)))>=m
             for signs in product((-1,1),repeat=len(net)))
    return dict(net=net,total=total,tail=tail,p=tail/total)


def block(ts,raw):
    rows={(r['id'],r['condition']):r for r in raw}
    assert len(rows)==len(raw)==128
    out=[]
    for t in ts:
        i=t['id']
        case=dict(id=i,axis=t['axis'],distance=t['distance'],stratum=label(t))
        for name,prefix in [('number',''),('oracle','oracle_')]:
            a,b=rows[i,prefix+'tight'],rows[i,prefix+'slack']
            case[name]=compare(t,a,b,TOKENS,bool(prefix))
        case['diff']=case['oracle']['both']-case['number']['both']
        out.append(case)
    def split(k):
        return {str(v):paired([x for x in out if x[k]==v]) for v in sorted({x[k] for x in out})}
    axes,cells=split('axis'),split('stratum')
    return dict(paired=paired(out),by_axis=axes,by_cell=cells,by_distance=split('distance'),
                clean=paired([x for x in out if x['number']['untied'] and x['oracle']['untied']]),
                axis_flip=flip(axes),cell_flip=flip(cells),cases=out,
                number=stats([x['number'] for x in out]),oracle=stats([x['oracle'] for x in out]))


def reference(tasks,rows,ts,mode):
    fixed={(x['id'],x['condition']):x[mode] for x in tasks}
    actual={(x['id'],x['condition']):x['action'] for x in rows}
    assert set(fixed)==set(actual)
    byarm={a:sum(fixed[t['id'],a]==actual[t['id'],a] for t in ts) for a in CONDS}
    pairs={}
    for label_,pre in [('number',''),('oracle','oracle_')]:
        pairs[label_]=[t['id'] for t in ts if fixed[t['id'],pre+'tight']==t['axis'] and
                       fixed[t['id'],pre+'slack']!=t['axis']]
    return dict(agree=sum(byarm.values()),by_condition=byarm,paired_success_ids=pairs)


def initial(new=False):
    spec=frozen(new)
    ts=fixtures()[:32]
    prior=block(ts,training())
    source=json.loads((O/'replica_summary.json').read_bytes())['summary'][TAG]
    for name in ('number','oracle'):
        assert prior[name]==source[name]['all']
    assert (prior['paired']['number'],prior['paired']['oracle'])==(0,18)
    assert prior['axis_flip']['p']==.25 and prior['cell_flip']['p']==.0625
    return spec,prior


def analyze(full=False):
    spec,prior=initial()
    meta=json.loads(META.read_bytes())
    assert meta['sha256']=={p.name:sha(p) for p in (DATA,LOCK)}
    assert meta['model']==model_id(TAG) and meta['local_sha256']==PINS[TAG]
    assert meta['runtime']['batch']==1 and meta['runtime']['dtype']=='bfloat16'
    if full:
        assert local_files(TAG)==PINS[TAG]
        tok=tok_for(TAG)
    else:tok=None
    rows=lines(DATA)
    ts=fixtures()[32:64]
    used={t['id']:t for t in ts}
    reference_4b={r['id']:r['answers'] for r in lines(O/'decisions.jsonl')[32:64]}
    for job,row in zip(jobs(),rows,strict=True):
        i,a,q=job
        check_one(TAG,job,row,tok)
        assert all(math.isfinite(x) for x in row['logits'].values())
        assert row['prompt_length']>0 and len(row['input_ids'])==row['prompt_length']+17
        src=reference_4b[i][a]
        validate(prompt(used[i],a),src)
        assert all(src[k]==row[k] for k in ('messages','tools'))
    assert not ({tuple(x['input_ids']) for x in training()} & {tuple(x['input_ids']) for x in rows})
    assert len(set(tuple(x['input_ids']) for x in rows))==128
    held=block(ts,rows)
    p=held['paired']
    return dict(sha256={p.name:sha(p) for p in [LOCK,DATA,META,O/'decisions.jsonl']},
                discovery=prior,holdout=held,seed_level_positive_replication=p['p']<.05 and p['difference']>0,
                reference={mode:reference(spec['tasks'],rows,ts,mode) for mode in ('geometry','condition_only')})


def report(d):
    held=d['holdout']; p=held['paired']; prev=d['discovery']
    def pp(n):return f'{100*n:+.2f}'
    def win(q):return f"{len(q['gains'])} / {len(q['losses'])}"
    def counts(k):return '、'.join(str(held['by_axis'][a][k]) for a in AXES)
    lines=['# 7B 的可达标记效果能在另外 32 个开局重现吗？','',
        f"**新开局里，只给剩余步数时有 {p['number']}/32 局紧宽都选对，增加可达标记后有 {p['oracle']}/32 局。** 配对差 {pp(p['difference'])} 个百分点，保守 95% 区间 [{pp(p['ci95'][0])}, {pp(p['ci95'][1])}]。按事先写下的开局级判据，"
        + ('方向相同且通过 .05。' if d['seed_level_positive_replication'] else '未能确认正向改善。'),
        '',
        '从 b00–b31 的三款模型结果中选择 7B。随后锁定 b32–b63 的提示、模型摘要、对照表与分析代码，才运行这 128 次新工具调用。留出的对象是 7B 没有作答过的开局，4B 主研究已在这批地图上采集。两批的种子、可见网格和完整提示均不重叠，几何构型相同。','',
        '## 这次任务怎样算对','',
        '紧时只有沿旧格朝目标返回才能按时到达，宽时允许先去任何新格。紧时折返、宽时选新格才记为双对。两种输入都有地图、坐标、新格标记与数字。可达标记直接给出选各方向后能否按时到达。以下只统计工具提案，未重跑后续路线。','',
        '| 批次 | 数字双对 | 加标记双对 | 增 / 减 | 开局配对 p | 八组翻转 | 四组翻转 |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for name,x in [('原 32 局',prev),('新 32 局',held)]:
        q=x['paired']
        lines.append(f"| {name} | {q['number']} | {q['oracle']} | {win(q)} | {q['p']:.5g} | {x['cell_flip']['p']:.5g} | {x['axis_flip']['p']:.5g} |")
    c=held['clean']
    lines+=['',f"在新批次剔除四问中任一次最高分并列的开局，还剩 {c['n']} 局。两条件双对分别为 {c['number']}、{c['oracle']}，增 / 减为 {win(c)}。",'',
          '| 新 32 局 | 紧时折返 | 宽时折返 | 方向改变 | 双对 | 刚好相反 |',
          '|---|---:|---:|---:|---:|---:|']
    for name,cond in [('数字','number'),('数字与可达标记','oracle')]:
        x=held[cond]
        lines.append(f"| {name} | {x['tight_return']} | {x['slack_return']} | {x['changed']} | {x['both']} | {x['reverse']} |")
    lines+=['','## 哪些目标方向贡献了变化','',
            '每格四个不同开局，各项为数字双对 → 加标记双对。','',
            '| 距离 | 方向 | 原四局 | 新四局 | 新批增 / 减 |','|---:|---|---:|---:|---:|']
    for distance in (2,4):
        for axis,zh in zip(AXES,'北东南西'):
            k=axis+'_'+str(distance)
            a,b=prev['by_cell'][k],held['by_cell'][k]
            lines.append(f"| {distance} | {zh} | {a['number']} → {a['oracle']} | {b['number']} → {b['oracle']} | {win(b)} |")
    lines+=['',f"按北、东、南、西的顺序，新批 8 局一组的双对数分别为数字 {counts('number')}，加标记 {counts('oracle')}。",'',
            '## 不看地图，只按原批次的常见选择预测','',
            '每个对照均在采集新回答前锁定。不看新开局的格子，只用原 32 局最常选的方向预测新批模型。条件指是否提供标记和预算紧宽。第二行再按方向、距离分组，每组四条训练记录。并列按方向词元编号。','',
            '| 预测依据 | 动作相同 /128 | 数字双对 /32 | 加标记双对 /32 |','|---|---:|---:|---:|']
    for name,mode in [('条件','condition_only'),('条件、目标方向、距离','geometry')]:
        x=d['reference'][mode];y=x['paired_success_ids']
        lines.append(f"| {name} | {x['agree']} | {len(y['number'])} | {len(y['oracle'])} |")
    lines+=['','匹配率衡量行为在这几种几何构型中有多容易预测。模型仍可能利用了可见地图。','',
            '## 统计边界与复查','',
            '双侧精确 McNemar 检验按开局配对，区间对增益与损失概率分别求 97.5% 双侧 Clopper–Pearson 界并保守相减。按开局推断依赖可交换性，固定配额限制了外推。八组为方向×距离，四组为方向。每组共享同一符号，枚举净差绝对值不小于观测值的比例，仅在组独立且零假设下对称时作敏感性参照。按四个方向分组翻转的双侧最小值为 .125。原 32 局只用于发现现象。','',
            'Qwen2.5-7B-Instruct 使用本机 MPS BF16、dsh 独立 Agent、17 词元 JSON 工具前缀，读取 O18，四方向最高分并列按最低词元编号裁决。额外标记由程序解算，插入标记也改变了问号的分词长度。','',
            '[方案](../inputs/holdout_plan.md) · [冻结的对照预测和输入指纹](holdout_lock.json) · [逐次工具记录](holdout_7b.jsonl) · [统计与逐题结果](holdout_summary.json) · [前批结果](replica_report.md)。',
            '运行 `bash inputs/holdout.sh verify` 离线重算，`full` 另校验权重和分词。`run` 仅在已完成前批、主决策及续走，且本复验未完成的副本使用。']
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    assert __debug__
    mode,=sys.argv[1:]
    if mode in ('check','freeze'):
        initial(mode=='freeze')
        print('PASS holdout',mode,'32 new starts, 128 prompts, 256 baseline action predictions, 0 new model calls')
    elif mode=='run':
        assert (O/'follow_summary.json').exists() and len(lines(O/'decisions.jsonl'))==96
        run(TAG)
    else:
        assert mode in ('create','verify','full')
        doc=analyze(mode=='full')
        text=report(doc)
        if mode=='create':
            write(SUMMARY,doc)
            with REPORT.open('x') as f:f.write(text)
        assert doc==json.loads(SUMMARY.read_bytes()) and text==REPORT.read_text()
        print('PASS holdout',mode,doc['holdout']['paired'],doc['holdout']['cell_flip'],doc['holdout']['axis_flip'])
