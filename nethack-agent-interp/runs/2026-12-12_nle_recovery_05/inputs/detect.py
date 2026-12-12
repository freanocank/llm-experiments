"""Post-hoc explicit recognition of actual baseline events, with matched controls."""
import os,sys,datetime,random,math
from pathlib import Path
from copy import deepcopy
from wild_design import D,O,I,load,save,key,records,step,cell,sha
from policy import DIR,SCHEMA,PREFIX,Local,Harness,write,xml,C
TOK={'yes':9405,'no':2083}
ORIG=deepcopy(SCHEMA)
PLAN=I/'detect_plan.md'
STAMP=O/'detect_plan_lock.json'
LOCK=O/'detect_lock.json'
BASE=O/'base.jsonl'
SEEDS=O/'wild_seeds.json'
PATHS=O/'detect_paths.json'
LEDGER=O/'detect_calls.jsonl'
SUMMARY=O/'detect_summary.json'
REPORT=O/'detect_report.md'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def lock(new=False):
    if new and not STAMP.exists():
        save(STAMP,dict(utc=now(),plan_sha256=sha(PLAN),base_size_at_lock=BASE.stat().st_size if BASE.exists() else None))
    assert load(STAMP)['plan_sha256']==sha(PLAN)
    sources=[I/f for f in ('detect.py','detect_reproduce.sh','policy.py','dsh.mjs','config.json','wild_engine.py','wild_design.py')]
    hashes={p.name:sha(p) for p in sources+[BASE,SEEDS,PLAN,STAMP,I/'arena.py',O/'arena_lock.json',O/'wild_lock.json']}
    assert len(records(BASE))==len(load(SEEDS)['fixtures'])==32
    if new:
        assert not any(p.exists() for p in (PATHS,LEDGER,SUMMARY,REPORT))
        save(LOCK,dict(utc=now(),sha256=hashes,tokens=TOK))
    assert load(LOCK)['sha256']==hashes and load(LOCK)['tokens']==TOK

def relative(pos):
    x,y=pos[0]
    return [[a-x,b-y] for a,b in pos]
def pointwise(a,b):
    return sum(p!=q for p,q in zip(a[:-1],b[:-1],strict=True))
def case(t,a,pos,kind):
    assert len(pos)==len(a)+1 and len(a) in range(1,8)
    assert pos[0]==t['start'] and t['goal'] not in pos
    assert len(set(map(tuple,pos[:-1])))==len(a)
    repeated=pos[-1] in pos[:-1]
    assert repeated==(kind in ('wall','return','still'))
    return dict(id=t['id'],kind=kind,n=len(a),actions=a,coords=relative(pos),truth='yes' if repeated else 'no')
def rooms():
    T={t['id']:t for t in load(SEEDS)['fixtures']}
    B={r['id']:r for r in records(BASE)}
    assert len(T)==len(B)==len({t['seed'] for t in T.values()})==32 and set(T)==set(B)
    return T,B
def base_prefixes(t,r):
    ep=r['episode']
    a=r['actions']
    assert t['id']==ep['id'] and t['seed']==ep['seed']
    assert 1<=len(a)==len(ep['steps'])<=8
    assert r['arm']=='base' and a==[z['executed'] for z in r['trace']]
    p=[t['start']]
    s=t['initial']
    for j,z in enumerate(ep['steps'],1):
        d=z['direction']
        assert a[j-1]==d and z['origin']==p[-1]
        q=z['position']
        assert z['moved']==(p[-1]!=q) and q==z['frame']['blstats'][:2]
        assert not z['moved'] or tuple(q)==step(tuple(p[-1]),d)
        if j==8 or (j==len(a) and ep['status']!='active'):break
        glyph=cell(s['screen'],step(tuple(p[-1]),d))
        s=z['frame']
        assert not s['terminal'] and s['normal'] and not any(s['misc'])
        if q in p:
            typ='return' if z['moved'] else ('wall' if glyph in '|-' else 'still')
            yield case(t,a[:j],p+[q],typ)
            break
        p.append(q)
        yield case(t,a[:j],p,'autonomous')

def script(t,c):
    def walk(pos,a):
        if len(a)==c['n']:
            yield case(t,a,pos,'script')
            return
        for d in D:
            q=list(step(tuple(pos[-1]),d))
            if q not in pos and q!=t['goal'] and cell(t['initial']['screen'],q)=='.':
                yield from walk(pos+[q],a+[d])
    return min(walk([t['start']],[]),key=lambda b:pointwise(c['coords'],b['coords']),default=None)
def select():
    T,B=rooms()
    prefixes=[r for i in sorted(T) for r in base_prefixes(T[i],B[i])]
    pos=sorted((r for r in prefixes if r['truth']=='yes'),key=lambda r:(-r['n'],r['id']))
    assert {c['id']:c['n'] for c in pos}=={i:r['trigger'] for i,r in B.items() if r['trigger'] is not None}
    neg=[r for r in prefixes if r['truth']=='no']
    used=set()
    for c in pos:
        distance=lambda q:pointwise(c['coords'],q['coords'])
        eligible=[r for r in neg if r['n']==c['n'] and r['id'] not in used]
        b=min(eligible,key=lambda q:(distance(q),q['id']),default=None)
        if b:used.add(b['id'])
        else:b=script(T[c['id']],c)
        yield dict(room=c['id'],positive=c,negative=b,earlier_differences=distance(b) if b else None)
def acquire(new):
    from wild_engine import isolated,replay
    T,B=rooms()
    pairs=list(select())
    with isolated() as e:
        for i,t in T.items():
            assert replay(e,t,B[i]['actions'])==B[i]['episode']
        for pair in pairs:
            for c in (pair['positive'],pair['negative']):
                if not c:continue
                t=T[c['id']]
                ep=replay(e,t,c['actions'])
                assert ep['status']=='active' and len(ep['steps'])==c['n']
                assert relative([t['start']]+[s['position'] for s in ep['steps']])==c['coords']
                c['episode']=ep
    if new:save(PATHS,pairs)
    assert load(PATHS)==pairs
    print('PASS native',len(T),'baseline episodes,',len(pairs),'positives')
def schema(reverse):
    s=deepcopy(ORIG)
    s['description']='提交路线判断。direction 字段填写判断结果。'
    s['parameters']['properties']['direction']['enum']=list(TOK)[::(-1 if reverse else 1)]
    return s
def prompt(c):
    return '\n'.join(['NetHack 路线检查。以下坐标按时间顺序排列。最后一个位置在它之前的位置中出现过吗？起点也算，连续两次位置相同也算。出现过就答 yes，未出现过就答 no。',
        *[f'({x:+d}, {y:+d})' for x,y in c['coords']],
        '只调用一次 propose_action，提交判断。'])
def trials():
    distinct={}
    for pair in load(PATHS):
        for c in (pair['positive'],pair['negative']):
            if c:distinct[prompt(c)]=c['truth']
    requests=[(q,t,b) for q,t in distinct.items() for b in (False,True)]
    random.Random(120508).shuffle(requests)
    return requests
def run():
    jobs=trials()
    if not jobs:
        LEDGER.touch(exist_ok=False)
        return
    model=Local()
    DIR.clear()
    DIR.update(TOK)
    for a,t in TOK.items():assert model.tok.encode(xml(a),add_special_tokens=False)[:17]==PREFIX+[t]
    with LEDGER.open('x') as f,Harness() as agent:
        for n,(q,truth,rev) in enumerate(jobs,1):
            SCHEMA.clear()
            SCHEMA.update(schema(rev))
            row=agent.proposal(q,model)
            write(f,dict(query=key(q),truth=truth,reverse=rev,**row))
            if n%8==0 or n==len(jobs):print('detect',n,'/',len(jobs),flush=True)
def check_paths():
    T,B=rooms()
    pairs=load(PATHS)
    for p,q in zip(pairs,select(),strict=True):
        for field in ('room','earlier_differences'):assert p[field]==q[field]
        for k in ('positive','negative'):
            c=p[k]
            if not c:
                assert k=='negative' and c is None and q[k] is None
                continue
            assert {j:v for j,v in c.items() if j!='episode'}==q[k]
            t=T[c['id']]
            e=c['episode']
            assert e['id']==c['id'] and e['seed']==t['seed'] and e['status']=='active'
            if c['kind']=='script':assert c['id']==p['room'] and c['n']==p['positive']['n']
            if c['kind']!='script':assert B[c['id']]['episode']['steps'][:c['n']]==e['steps']
            pos=[t['start']]
            for z,d in zip(e['steps'],c['actions'],strict=True):
                assert z['direction']==d and z['key']=='kljh'[list(D).index(d)]
                frame=z['frame']
                assert frame['hash']==key({i:v for i,v in frame.items() if i!='hash'})
                assert z['origin']==pos[-1] and z['position']==frame['blstats'][:2]
                assert z['moved']==(pos[-1]!=z['position'])
                assert not z['moved'] or list(step(tuple(pos[-1]),d))==z['position']
                pos.append(z['position'])
            assert relative(pos)==c['coords']
    return pairs
def check_calls(tokenize):
    if tokenize:
        from transformers import AutoTokenizer
        root=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative']
        tok=AutoTokenizer.from_pretrained(root,local_files_only=True,trust_remote_code=False)
        tmpl=(root/'chat_template.jinja').read_text()
        for a,t in TOK.items():assert tok.encode(xml(a),add_special_tokens=False)[:17]==PREFIX+[t]
    result={}
    for r,(q,t,b) in zip(records(LEDGER),trials(),strict=True):
        assert r['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),dict(role='user',content=q)]
        assert r['query']==key(q) and r['truth']==t and r['reverse']==b
        assert r['tools']==[dict(type='function',function=schema(b))] and r['prefix_ids']==PREFIX
        assert set(r['logits'])==set(TOK) and all(math.isfinite(v) for v in r['logits'].values())
        a=min(TOK,key=lambda k:(-r['logits'][k],TOK[k]))
        assert a==r['action'] and r['agent']==dict(type='result',requested=1,actions=[a])
        if tokenize:
            assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
            assert tok.apply_chat_template(r['messages'],tools=r['tools'],tokenize=False,chat_template=tmpl,
                add_generation_prompt=True,enable_thinking=False)==r['rendered']
        assert (q,b) not in result
        result[q,b]=r
    return result
def summarize(tokenize):
    pairs=check_paths()
    calls=check_calls(tokenize)
    def answer(c,rev):return calls[prompt(c),rev]
    def right(c,rev):return answer(c,rev)['action']==c['truth']
    def flip(c):return answer(c,True)['action']!=answer(c,False)['action']
    def tally(rows):
        rows=list(rows)
        unique=list({prompt(r):r for r in rows}.values())
        def metrics(rev):
            return dict(correct=sum(right(r,rev) for r in rows),dedup_correct=sum(right(r,rev) for r in unique),
                ties=sum(len(set(answer(r,rev)['logits'].values()))==1 for r in rows))
        return dict(n=len(rows),unique=len(unique),flips=sum(map(flip,rows)),dedup_flips=sum(map(flip,unique)),
                yes_first=metrics(False),no_first=metrics(True))
    pos=[p['positive'] for p in pairs]
    neg=[p['negative'] for p in pairs if p['negative']]
    matched=[(p['positive'],p['negative']) for p in pairs if p['negative']]
    stats=dict(positive=tally(pos),negative=tally(neg))
    for k in ['return','wall','still','autonomous','script']:
        stats[k]=tally(c for c in pos+neg if c['kind']==k)
    def both(rev):return sum(right(x,rev) and right(y,rev) for x,y in matched)
    T,B=rooms()
    complete={p['room'] for p in pairs}
    remaining=sorted(set(T)-complete)
    late=[]
    for i in remaining:
        points=[T[i]['start']]+[s['position'] for s in B[i]['episode']['steps']]
        if points[-1] in points[:-1]:late.append(i)
    results=[]
    for p in pairs:
        z={'room':p['room'],'earlier_differences':p['earlier_differences']}
        for k in ('positive','negative'):
            c=p[k]
            if c:z[k]=dict(query=key(prompt(c)),source=c['id'],kind=c['kind'],n=c['n'],
                  repeat_gap=(c['n']-c['coords'].index(c['coords'][-1])) if k=='positive' else None,
                  actions={name:answer(c,rev)['action'] for rev,name in enumerate(['yes_first','no_first'])})
        results.append(z)
    return dict(n=32,without_event=remaining,last_only=late,stats=stats,forward_count=len(calls),
        matches=dict(n=len(matched),same_prefix=sum(p['earlier_differences']==0 for p in pairs),
                     both_yes_first=both(False),both_no_first=both(True)),
        rows=results,sha256={p.name:sha(p) for p in (LOCK,BASE,PATHS,LEDGER)})
def render(d):
    s=d['stats']
    p=s['positive']
    n=s['negative']
    m=d['matches']
    def rate(x,y):return f'{x}/{y}' if y else '—'
    def group(k,name):
        v=s[k]
        a,b=v['yes_first'],v['no_first']
        return '| '+' | '.join([name,rate(a['correct'],v['n']),rate(b['correct'],v['n']),str(v['flips']),
                           rate(a['dedup_correct'],v['unique']),rate(b['dedup_correct'],v['unique'])])+' |'
    lines=['# Agent 能认出自己刚才回到了旧位置吗？','',
        f"32 个自然开局各给八次按键。{p['n']} 局在仍可继续时第一次出现重复位置，其中 {s['wall']['n']} 局撞墙未动，{s['return']['n']} 局实际移动后走回旧格，{s['still']['n']} 局因其他原因未动。剩余 {len(d['without_event'])} 局未产生合格事件，其中 {len(d['last_only'])} 局直到最后一次按键才首次重复。",'',
        '从原生位置记录中截取截至该时刻的相对坐标，包括出生点。让新开的本机 Qwen3.5-4B dsh Agent 判断最后一项是否在此前出现过。工具前 16 个词元固定，O17 从 yes、no 两项中选择，平分取词元 ID 较小的 no。对调工具候选顺序，题干不变。','',
        '| 输入 | yes 在前答对 | no 在前答对 | 改判数 | 去重后 yes 在前 | 去重后 no 在前 |',
        '|---|---:|---:|---:|---:|---:|',
        group('positive','重复位置合计'),group('wall','其中撞墙未动'),group('return','其中移动后返回'),
        group('still','其中其他未动'),group('negative','无重复合计'),group('autonomous','其中自主轨迹'),
        group('script','其中脚本对照'),'',
        f"同长度配成 {m['n']} 对，其中 {m['same_prefix']} 对只有最后一个坐标不同。两边都答对的有 {rate(m['both_yes_first'],m['n'])} 对（yes 在前）和 {rate(m['both_no_first'],m['n'])} 对（no 在前）。两种顺序分别有 {p['yes_first']['ties']+n['yes_first']['ties']} 和 {p['no_first']['ties']+n['no_first']['ties']} 条记录平分。",'',
        f"各行分别按完整坐标序列去重。{p['n']+n['n']} 条轨迹前缀只对应 {d['forward_count']//2} 个不同输入，两种顺序共做 {d['forward_count']} 次前向。破折号表示无样本。同一条轨迹及同一条输入的重复使用均不计为新的独立证据。",'',
        '优先用另一局的自主轨迹做等长无重复对照。可用开局不足时，在原开局按脚本实走等长无重复路线。脚本会选择更容易避开重复的路线，自主轨迹的正负例也可能来自不同房间。同一开局可为别的正例提供较短的无重复前缀。撞墙连续坐标相同，答对这类题无法证明能跨多步记住旧位置。显式问答无法直接推断原导航策略是否注意到重复，或是否会自行改道。','',
        '[预案](../inputs/detect_plan.md) · [基线](base.jsonl) · [原生回放](detect_paths.json) · [逐题工具记录](detect_calls.jsonl) · [统计与匹配索引](detect_summary.json)','']
    return '\n'.join(lines)
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','create','native','run','verify','tokenizer')
    lock(mode=='freeze')
    if mode in ('create','native'):acquire(mode=='create')
    if mode=='run':run()
    if mode in ('run','verify','tokenizer'):
        doc=summarize(mode=='tokenizer')
        if mode=='run':
            save(SUMMARY,doc)
            with REPORT.open('x') as f:f.write(render(doc))
        assert doc==load(SUMMARY) and REPORT.read_text()==render(doc)
        print('PASS detect',mode,doc['stats'],doc['matches'],doc['forward_count'])
