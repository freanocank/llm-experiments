"""Post hoc prompt sensitivity on unchanged detection prefixes."""
import sys,math,random,os
from pathlib import Path
from statistics import median
import detect as d
from wild_design import I,O,sha,load,save,key,records
from policy import Harness,Local,PREFIX,DIR,SCHEMA,write,xml,C
PLAN=I/'detect_bridge_plan.md'
OLD=I.parents[1]/'2026-12-12_nle_transfer_04/inputs/loop_task.py'
LOCK=O/'detect_bridge_lock.json'
RAW=O/'detect_bridge_calls.jsonl'
DOC=O/'detect_bridge.json'
NOTE=O/'detect_bridge.md'
ARMS=('0505','0405','0404','0504')
def check(new=False):
    d.lock()
    assert d.summarize(False)==load(d.SUMMARY)
    files=[I/'detect_bridge.py',I/'detect_bridge.sh',PLAN,OLD,d.LOCK,d.PATHS,d.LEDGER,d.SUMMARY]
    pins={p.name:sha(p) for p in files}
    if new:
        assert not any(p.exists() for p in [RAW,DOC,NOTE])
        save(LOCK,dict(sha256=pins,utc=d.now(),post_hoc=True))
    assert load(LOCK)['sha256']==pins
def prompt(c,k):
    old_head='NetHack 路线检查。下列坐标按照时间排列，起点也算到过。期间有没有回到此前到过的任一格？有就答 yes，没有就答 no。'
    assert old_head in OLD.read_text() and '位置 {j}  ({x:02d}, {y:02d})' in OLD.read_text()
    src=d.prompt(c).splitlines()
    header=[old_head] if k[:2]=='04' else src[:1]
    footer=['重复到达次数 ?'] if k[:2]=='04' else []
    positions=[f'位置 {j}  ({x:02d}, {y:02d})' for j,(x,y) in enumerate(c['coords'])] if k[2:]=='04' else src[1:-1]
    q='\n'.join([*header,*positions,*footer,src[-1]])
    if k=='0505':assert q==d.prompt(c)
    return q
def trials():
    unique={}
    for p in load(d.PATHS):
        for c in (p['positive'],p['negative']):
            if not c:continue
            q=list(map(tuple,c['coords']))
            assert (q[-1] in q[:-1])==(len(q)!=len(set(q)))==(c['truth']=='yes')
            h=key(d.prompt(c))
            unique[h]=c
    jobs=[(h,k,prompt(c,k),c['truth']) for h,c in unique.items() for k in ARMS[1:]]
    assert len(jobs)==len({v[2] for v in jobs})==66
    random.Random(12120508).shuffle(jobs)
    return jobs
def run():
    jobs=trials()
    model=Local()
    DIR.clear()
    DIR.update(d.TOK)
    SCHEMA.clear()
    SCHEMA.update(d.schema(False))
    for a,t in d.TOK.items():assert model.tok.encode(xml(a),add_special_tokens=False)[:17]==PREFIX+[t]
    with RAW.open('x') as f,Harness() as h:
        for j,(source,k,q,t) in enumerate(jobs,1):
            row=h.proposal(q,model)
            write(f,dict(source=source,arm=k,query=key(q),truth=t,**row))
            if j%10==0 or j==len(jobs):print('bridge',j,'/',len(jobs),flush=True)
def audit(tok=False):
    original=d.check_calls(tok)
    calls={(key(q),'0505'):row for (q,reverse),row in original.items() if not reverse}
    if tok:
        from transformers import AutoTokenizer
        path=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative']
        tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
        template=(path/'chat_template.jinja').read_text()
    for (source,k,q,t),r in zip(trials(),records(RAW),strict=True):
        assert r['source']==source and r['arm']==k and r['truth']==t and r['query']==key(q)
        assert r['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),dict(role='user',content=q)]
        assert r['tools']==[dict(type='function',function=d.schema(False))] and r['prefix_ids']==PREFIX
        assert set(r['logits'])==set(d.TOK) and all(math.isfinite(v) for v in r['logits'].values())
        a=min(d.TOK,key=lambda s:(-r['logits'][s],d.TOK[s]))
        assert a==r['action'] and r['agent']==dict(type='result',requested=1,actions=[a])
        assert (source,k) not in calls
        calls[source,k]=r
        if tok:
            assert tokenizer.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
            assert tokenizer.apply_chat_template(r['messages'],tools=r['tools'],tokenize=False,chat_template=template,
                    add_generation_prompt=True,enable_thinking=False)==r['rendered']
    assert len(calls)==88
    return calls
def summarize(tok=False):
    calls=audit(tok)
    rows=load(d.SUMMARY)['rows']
    assert len(rows)==27 and all('negative' in r for r in rows)
    pos=[p['positive'] for p in rows]
    neg=[p['negative'] for p in rows]
    pairs=[(r['positive'],r['negative']) for r in rows]
    unique=lambda seq:list({v['query']:v for v in seq}.values())
    up=unique(pos)
    un=unique(neg)
    only=[(r['positive'],r['negative']) for r in rows if r['earlier_differences']==0]
    def choice(c,k):return calls[c['query'],k]['action']
    def hit(c,k):return choice(c,k)==calls[c['query'],k]['truth']
    def dist(c,k):
        v=calls[c['query'],k]['logits']
        return v['yes']-v['no']
    def stats(k,a):
        return dict(n=len(a),hit=sum(hit(c,k) for c in a),ties=sum(dist(c,k)==0 for c in a))
    def paired(k,a):
        g=[dist(x,k)-dist(y,k) for x,y in a]
        return dict(n=len(a),both=sum(hit(x,k) and hit(y,k) for x,y in a),higher=sum(v>0 for v in g),
                    median=median(g) if g else None,deltas=g)
    def arm(k):
        types={tag:stats(k,[v for v in pos+neg if v['kind']==tag]) for tag in ('wall','still','return','script','autonomous')}
        return dict(pos=stats(k,pos),neg=stats(k,neg),unique_positive=stats(k,up),unique_negative=stats(k,un),
            paired=paired(k,pairs),same_prefix=paired(k,only),types=types,
            lengths=sorted(set(len(calls[c['query'],k]['input_ids']) for c in up+un)))
    def effect(a,b,seq):
        return dict(n=len(seq),new_hit=sum(not hit(c,a) and hit(c,b) for c in seq),
                    new_miss=sum(hit(c,a) and not hit(c,b) for c in seq))
    edges={}
    for a,b in [('0505','0405'),('0504','0404'),('0505','0504'),('0405','0404')]:
        edges[a+'_'+b]=dict(pos=effect(a,b,pos),neg=effect(a,b,neg),unique=effect(a,b,up+un))
    return dict(arms={k:arm(k) for k in ARMS},edges=edges,n_new=66,n_reused=22,
          sha256={p.name:sha(p) for p in [LOCK,RAW,d.LEDGER,d.SUMMARY]})
def render(doc):
    def f(v,k='hit'):return f"{v[k]}/{v['n']}" if v['n'] else '—'
    def line(values):return '| '+' | '.join(values)+' |'
    def label(k):return k[:2]+' 问法，'+k[2:]+' 格式'
    def row(k,z):
        return line([label(k),f(z['pos']),f(z['neg']),f(z['unique_positive']),f(z['unique_negative']),
             f(z['paired'],'both'),f(z['paired'],'higher'),f(z['same_prefix'],'higher')])
    def edge(name,r):
        a,b=name.split('_')
        def flips(g):return str(g['new_hit'])+' / '+str(g['new_miss'])
        return line([label(a)+' → '+label(b),flips(r['pos']),flips(r['neg']),flips(r['unique'])])
    arms=doc['arms']
    def typ(k,z):
        return line([label(k)]+[f(z['types'][t]) for t in ['return','wall','still','autonomous','script']])
    return '\n'.join(['# 同一条路线，换问法还是换坐标写法更影响答案？','',
      '这是看到[原问答结果](detect_report.md)后追加的探索性对照。固定 27 条真实首次重复前缀和 27 条等长无重复前缀，保留房间、轨迹和提问时刻。每条正例首次重复都发生在最后一项，因此两种问法答案相同。','',
      '- 05 问法只问最后一个位置，明确相邻两次坐标相同也算。04 问法问整段有没有回到旧格，同时带有“重复到达次数 ?”占位符。换问法同时改变多项文字，特别是对撞墙未动的解释。',
      '- 05 格式写作 `(+1, -1)`，04 格式写作 `位置 2  (01, -1)`。四组都以起点为零。这里只复用 04 的排版，原 04 实验采用地牢绝对坐标。',
      '- 本地 Qwen3.5-4B dsh，yes 始终排在前面。强制 16 个工具前缀词元后在 O17 二选一。原 05 条件复用 22 次不同输入的读数，其余三组各做 22 次前向。','',
      '| 组合 | 正例答对 | 负例答对 | 正例去重 | 负例去重 | 成对都对 | 正例分差更大 | 仅末坐标不同，正例分差更大 |',
      '|---|---:|---:|---:|---:|---:|---:|---:|',
      *[row(k,z) for k,z in arms.items()],'',
      '分差为 yes 减 no 的 logit。正例分差更大只说明相对排序。相同坐标序列重复出现时复用同一答案，按轨迹计数与去重后的计数分列。最后两列按成对轨迹数计算。','',
      '## 按轨迹来源分开看','',
      '| 组合 | 移动返回 | 可见墙未动 | 其他未动 | 自主负例 | 脚本负例 |',
      '|---|---:|---:|---:|---:|---:|',
      *[typ(k,z) for k,z in arms.items()],'',
      '## 每次只切换一个因素','',
      '每格按“由错到对 / 由对到错”计数。前两行改变问法，后两行改变坐标格式。','',
      '| 改动 | 27 条正例 | 27 条负例 | 22 个不同输入 |',
      '|---|---:|---:|---:|',
      *[edge(k,z) for k,z in doc['edges'].items()],'',
      '这里固定了提问时机。原第 04 批包含在重复之后继续移动的任务，第 05 批的返回均为两步折返或未移动。不能据此把两批实验的差异归因于提问早晚。','',
      '[追加预案](../inputs/detect_bridge_plan.md) · [本批原读数](detect_calls.jsonl) · [新增读数](detect_bridge_calls.jsonl) · [对照结果](detect_bridge.json)',''])
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','run','verify','tokenizer')
    check(mode=='freeze')
    if mode=='freeze':print('Frozen bridge',len(trials()),'queries')
    if mode=='run':run()
    if mode!='freeze':
        s=summarize(mode=='tokenizer')
        if mode=='run':
            save(DOC,s)
            with NOTE.open('x') as f:f.write(render(s))
        assert load(DOC)==s and NOTE.read_text()==render(s)
        print('PASS',mode,{k:(v['pos']['hit'],v['neg']['hit'],v['paired']['both']) for k,v in s['arms'].items()})
