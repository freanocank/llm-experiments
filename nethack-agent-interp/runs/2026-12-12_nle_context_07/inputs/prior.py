"""Study 07 prior observation. Reads only the sealed Study 06 source, no models.
Usage: python3 -B prior.py STUDY_06_DIRECTORY OUTPUT_DIRECTORY
The first call creates prior.json and prior.md. Later calls compare identical bytes.
"""
from collections import Counter
import hashlib
import itertools
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import fmean
import sys

D = ('north', 'east', 'south', 'west')
V = {'north', 'south'}
FILES = ('inputs/config.json','outputs/wild_seeds.json','outputs/decisions.jsonl',
         'outputs/orthogonal_calls.jsonl','outputs/axes_calls.jsonl')
ARMS = ('original', 'budget', 'axis')


def require(v, detail='failed prior audit'):
    if not v:
        raise ValueError(detail)


def decode_sources(src):
    raw = (src / 'run-manifest.json').read_bytes()
    run = json.loads(raw)
    require(run['status'] == 'complete' and run['validation_status'] == 'passed')
    require(run['run_id'] == '2026-12-12_nle_budget_06')
    index = {x['path']: x for x in run['inputs'] + run['outputs']}
    files = {'run-manifest.json':hashlib.sha256(raw).hexdigest()}
    require(files['run-manifest.json']=='5ae8ef4f957e82fc0841aad3a98be5607032994ebe07828f2b02eb7d6d74c203', 'Unrecognized Study 06 manifest')
    data = {}
    for name in FILES:
        buf = (src/name).read_bytes()
        h = hashlib.sha256(buf).hexdigest()
        ref = index['nethack-agent-interp/runs/'+run['run_id']+'/'+name]
        require(ref['bytes']==len(buf) and ref['sha256']==h,name)
        files[name] = h
        data[Path(name).stem] = json.loads(buf) if name.endswith('.json') else [json.loads(z) for z in buf.splitlines()]
    return files,data


def margin(z, direction):
    return z[direction] - max(z[d] for d in D if d != direction)


def change(lhs,rhs,target,cue):
    # Standard deviation across the four logit changes, with divisor 4.
    diff = [rhs['logits'][d] - lhs['logits'][d] for d in D]
    offset = fmean(diff)
    differences = [(j,a,b) for j,(a,b) in enumerate(zip(lhs['input_ids'],rhs['input_ids'],strict=True),1) if a!=b]
    require(len(differences)==1)
    j,old,new=differences[0]
    return dict(input_position=j,old_token=old,new_token=new,
                switch=int(lhs['action']!=rhs['action']),
                returns_change=int(rhs['action']==target)-int(lhs['action']==target),
                goal_margin_change=margin(rhs['logits'],target)-margin(lhs['logits'],target),
                cue_margin_change=margin(rhs['logits'],cue)-margin(lhs['logits'],cue),
                centered_rms=sqrt(fmean((v-offset)**2 for v in diff)))


def extract(data):
    cfg=data['config']
    order = cfg['direction_ids']
    trials = data['decisions']
    tasks = data['wild_seeds']['fixtures']
    require(len(tasks)==len(trials)==96 and set(order)==set(D) and len(cfg['prefix_ids'])==16)
    records = []
    for beg,condition in [(32,'orthogonal_calls'),(64,'axes_calls')]:
        extras=data[condition]
        require(len(extras)==32)
        for k,extra in enumerate(extras,beg):
            t,q=tasks[k],trials[k]
            i=t['id']
            require(i==q['id']==extra['id']==f'b{k:02d}')
            d=t['axis'];n=t['distance']
            vert = d in V
            axis,word,from_text,to_text,unused = (('x','west','向东 x 增加','向西 x 增加',0) if vert else
                                                    ('y','north','向南 y 增加','向北 y 增加',1))
            require(n in (2,4) and d in D)
            require(all(p[unused]==t['start'][unused] for p in t['observed']+[t['goal']]))
            require(t['observed'][1]==t['start'] and t['prefix'][0]==d)
            require(all(len(t['reference'][v]['path'])==n+2*int(v!=d) for v in D))
            original=q['answers']['tight']
            budget=q['answers']['slack']
            edited=extra['answer'] if beg==32 else extra['answers'][axis]
            if beg==32:
                require(extra['word']==word)
            a,b,c = [row['messages'][1]['content'] for row in [original,budget,edited]]
            require(a.endswith('剩余步数（含本步） '+str(n)))
            require(b==a[:-1]+str(n+2))
            require(a.count(from_text)==1 and c==a.replace(from_text,to_text))
            require(budget['rendered']==original['rendered'].replace(a,b))
            require(edited['rendered']==original['rendered'].replace(a,c))
            responses={}
            for arm,row in zip(ARMS,(original,budget,edited),strict=True):
                require(row['messages'][0]==original['messages'][0] and len(row['messages'])==2)
                require(row['tools']==[{'type':'function','function':cfg['tool_schema']}])
                require(row['prefix_ids']==cfg['prefix_ids'])
                z=row['logits']
                require(set(z)==set(D) and all(map(isfinite,z.values())))
                top=[v for v in D if z[v]==max(z.values())]
                action=min(top,key=order.get)
                require(row['action']==action and row['agent']=={'type':'result','requested':1,'actions':[action]})
                responses[arm]=dict(action=action,top=top,logits=z,returning=int(action==d),
                                    possible=int(len(t['reference'][action]['path'])<=(n+2*(arm=='budget'))))
            ties=[arm for arm,v in responses.items() if len(v['top'])>1]
            records.append(dict(id=i,seed=t['seed'],batch=beg,target=d,distance=n,axis=axis,cue=word,
                                length=len(original['input_ids']),responses=responses,tied=ties,
                                budget=change(original,budget,d,word),axis_edit=change(original,edited,d,word)))
    require(len(set(r['seed'] for r in records))==64)
    return records


def summarize(rows):
    require(rows)
    sizes=Counter((r['target']+str(r['distance'])) for r in rows)
    scores = {}
    for arm in ('budget','axis_edit'):
        edits=[r[arm] for r in rows]
        scores[arm]=dict(switches=sum(e['switch'] for e in edits),
            switch_ids=[r['id'] for r in rows if r[arm]['switch']],
            position_one_based=sorted(set(e['input_position'] for e in edits)),
            return_switches=sum(abs(e['returns_change']) for e in edits),
            mean_centered_rms=fmean(e['centered_rms'] for e in edits),
            mean_goal_margin_change=fmean(e['goal_margin_change'] for e in edits),
            mean_abs_goal_margin_change=fmean(abs(e['goal_margin_change']) for e in edits),
            mean_cue_margin_change=fmean(e['cue_margin_change'] for e in edits))
    # Geometry-level sign flips measure sensitivity to clustering.
    only_axis=sum(r['axis_edit']['switch']>r['budget']['switch'] for r in rows)
    only_budget=sum(r['axis_edit']['switch']<r['budget']['switch'] for r in rows)
    net=Counter()
    for r in rows:
        net[r['target']+str(r['distance'])]+=r['axis_edit']['switch']-r['budget']['switch']
    p=sum(abs(sum(x*y for x,y in zip(signs,net.values())))>=abs(sum(net.values()))
          for signs in itertools.product([-1,1],repeat=len(net)))/2**len(net)
    return dict(n=len(rows),cells=dict(sizes),edits=scores,only_axis=only_axis,only_budget=only_budget,
                tied_ids=[r['id'] for r in rows if r['tied']],
                rms_axis_larger=sum(r['axis_edit']['centered_rms']>r['budget']['centered_rms'] for r in rows),
                mean_rms_difference=fmean(r['axis_edit']['centered_rms']-r['budget']['centered_rms'] for r in rows),
                group_net=dict(net),group_flip_reference=p,
                returns={a:sum(r['responses'][a]['returning'] for r in rows) for a in ARMS},
                possible={a:sum(r['responses'][a]['possible'] for r in rows) for a in ARMS},
                directions={a:dict(Counter(r['responses'][a]['action'] for r in rows)) for a in ARMS})


def compute(src):
    files,raw=decode_sources(src)
    rows=extract(raw)
    data={}
    for axis,start in itertools.product(('x','y'),(64,32)):
        subset=[r for r in rows if r['axis']==axis and r['batch']==start]
        require(len(subset)==16 and set(Counter((r['target'],r['distance']) for r in subset).values())=={4})
        data[axis+str(start)]={'all':summarize(subset),'untied':summarize([r for r in subset if not r['tied']])}
    return dict(files=files,groups=data,rows=rows)


def render(doc):
    g=doc['groups']
    text=['# 第六轮同局面复核　改变方向和改变折返决定有何区别？','',
    '只读取已归档的本地 Qwen3.5-4B（MLX 4 bit）首步。每个相同开局有三个输入，原提示为紧预算。预算条件只将剩余按键数加二。坐标条件仍用紧预算，只改与目标垂直的坐标轴正方向说明。历史、当前位置和目标在该轴上的相对坐标都为零。均已核对原始词元、四个方向的分数与 dsh 工具回执。','',
    '## 方向选择','',
    '南北目标把 x 正方向说明中的东换成西。b64 至 b95 中有 16 个南北目标，原先在这批数据发现现象。b32 至 b63 的 16 个南北目标后来才增加坐标改写，已有其原始预算回答。东西目标的对照只把 y 说明中的南换成北。','',
    '| 目标与批次 | 样本 | 局数 | 改步数后换向 | 改坐标后换向 | 折返数，原始 / 改步数 / 改坐标 |',
    '|---|---|---:|---:|---:|---:|']
    names={'x64':'南北 b64–95','x32':'南北 b32–63','y64':'东西 b64–95','y32':'东西 b32–63'}
    for key,name in names.items():
        for q in (('all','全体'),('untied','去并列')):
            s=g[key][q[0]]
            if q[0]=='untied' and s['n']==g[key]['all']['n']:continue
            x=s['edits']
            r=' / '.join(str(s['returns'][a]) for a in ARMS)
            text.append(f"| {name} | {q[1]} | {s['n']} | {x['budget']['switches']} | {x['axis_edit']['switches']} | {r} |")
    text+=['','以四方向中分数最高者为提案，并列取词元编号最小者。去并列时只要三份输入中的任何一份最高分并列，整局一并剔除。南北两批的预算改选分别出现在 b66 和 b58，均有并列，都是从一个新格换到另一个新格。两批坐标条件全改向西。折返指首步回到刚走过的旧格，在这里也是朝目标移动。三份输入的折返决定始终相同。','',
    '**改预算改变了任务本身的可行范围。** 南北目标的三种输入分别有 0、16、0 局保留可达机会，每批分母 16。多出的 16 局来自放宽预算后四向均可达，不能归给模型择路。这里比较的是首步，未重新执行游戏。','',
    '## 连续分数','',
    '先固定工具调用的前 16 个输出词元。第 17 个输出位置（O17）是首个方向词元。对同一开局的两份输入，将此处四个候选方向的原始分数（logit）变化分别减去四方向变化的均值，再取均方根。这样消除对四向相同的平移，不依赖某个特定方向或是否越过决策界限。目标分差取目标方向分数减其余三向最高分，表中给出分差变化绝对值的平均数。','',
    '| 目标与批次 | 样本 | 步数位移 | 坐标位移 | 坐标位移更大 / 局数 | 步数改目标分差 | 坐标改目标分差 |',
    '|---|---|---:|---:|---:|---:|---:|']
    for key,name in names.items():
        for q in (('all','全体'),('untied','去并列')):
            s=g[key][q[0]]
            if q[0]=='untied' and s['n']==g[key]['all']['n']:continue
            a,b=s['edits']['budget'],s['edits']['axis_edit']
            text.append(f"| {name} | {q[1]} | {a['mean_centered_rms']:.3f} | {b['mean_centered_rms']:.3f} | {s['rms_axis_larger']} / {s['n']} | {a['mean_abs_goal_margin_change']:.3f} | {b['mean_abs_goal_margin_change']:.3f} |")
    ax=g['x64']['all']['edits']
    text+=['','## 这组对照仍有哪些混淆','',
    f"- 南北目标改 x 说明的输入词元位置为 {ax['axis_edit']['position_one_based'][0]}，预算为 {ax['budget']['position_one_based'][0]}，均从 1 计。两种改写各改一个词元，但词类、离输出的距离和语义不同，不能据此认定无关信息普遍占优势。",
    '- 两批都只覆盖四种南北方向与距离组合。按组合共同翻转两种干预的换向差值，枚举 16 种正负号组合，两批双侧尾部比例各为 0.125。该敏感性参照假设组间独立且零假设下符号对称，不能作为随机分派检验。去并列结果还会受条件筛选影响。',
    '- 本复核在看过原研究后追加，两个批次分列。没有改变训练数据或更新模型权重，没有逐级改变信息量，也没有检验非单调性。有关训练中稀释效应的类比只可用于提出新问题。',
    '','[逐开局分数、修改词元和六份来源的 SHA-256](prior.json)','']
    return '\n'.join(text)


def main():
    if len(sys.argv)!=3:
        raise SystemExit('Usage: prior.py STUDY_06_DIRECTORY OUTPUT_DIRECTORY')
    src=Path(sys.argv[1]).resolve()
    target=Path(sys.argv[2]).resolve()
    require(not target.is_relative_to(src),'Output directory inside immutable Study 06')
    doc=compute(src)
    target.mkdir(parents=True,exist_ok=True)
    for name,data in [('prior.json',json.dumps(doc,indent=2,ensure_ascii=False,allow_nan=False)+'\n'),('prior.md',render(doc))]:
        dest=target/name
        if not dest.exists():
            with dest.open('x',encoding='utf-8') as f:f.write(data)
        require(dest.read_bytes()==data.encode('utf-8'),name)
    print('PASS Study 06 prior audit, 64 matched triples, 6 source hashes')


if __name__=='__main__':main()
