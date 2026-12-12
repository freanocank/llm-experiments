"""Fixed two-decision dsh policies on precomputed NLE observations."""
import itertools,random,time,sys,json,hashlib,os
from collections import Counter
from pathlib import Path
from datetime import datetime,timezone
from policy import I,O,C,PREFIX,DIR,SCHEMA,choose,sha,Harness,Local,write,lines
from wild_design import check,load,save,TASKS,key,visible,bare,offset,D,step
from wild_design import OPPOSITE
from contextlib import ExitStack
SYSTEM='你是一个游戏助手。请按用户要求选择下一步。'
def messages(q):
    return [dict(role='system',content=SYSTEM),dict(role='user',content=q)]
def renderer():
    from transformers import AutoTokenizer
    cfg=C['model']
    path=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/cfg['local_model_root_relative']
    assert json.loads((path/'SOURCE.json').read_bytes())['revision']==cfg['revision']
    assert all(sha(path/k)==v for k,v in cfg['sha256'].items())
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    tpl=(path/'chat_template.jinja').read_text()
    def render(q):
        s=tok.apply_chat_template(messages(q),tools=[dict(type='function',function=SCHEMA)],chat_template=tpl,tokenize=False,add_generation_prompt=True,enable_thinking=False)
        return s,tok.encode(s,add_special_tokens=False)
    return render
def validate(q,r):
    assert r['messages']==messages(q) and r['tools']==[dict(type='function',function=SCHEMA)]
    assert q in r['rendered'] and r['prefix_ids']==PREFIX and set(r['logits'])==set(D)
    assert r['action']==choose(r['logits'])
    assert r['agent']==dict(type='result',requested=1,actions=[r['action']])
import numpy as np
from localize import Replay,bits,fingerprint
def f64(u):
    assert u.dtype==np.dtype('<u2')
    return (u.astype('<u4')<<16).view('<f4').astype('<f8')
def round16(v):
    assert np.isfinite(v).all()
    u=v.astype('<f4').view('<u4')
    return ((u+0x7fff+((u>>16)&1))>>16).astype('<u2')
TEN=I.parents[1]/'2026-12-12_nle_causal_10/outputs'
LOCK=O/'rollout_lock.json'
RAW=O/'episodes.jsonl'
AUX=O/'episode_vectors.npz'
TEMP=O/'.checkpoint.jsonl'
POL=O/'policies.jsonl'
SOURCES=[TEN/k for k in ('contrast_seeds.json','deltas.npz','requests.jsonl','interventions.jsonl','causal_lock.json')]
ARMS=['base','r24','shuffle','neutral','coords']
AB={'A':'C','B':'D'}
def plan(mode):
    p=I/'plan.md';l=O/'plan_lock.json'
    if mode=='init':
        save(l,dict(utc=datetime.now(timezone.utc).isoformat(),sha256=sha(p)))
        return
    assert load(l)['sha256']==sha(p)
    paths=SOURCES+[I/k for k in ('plan.md','policy.py','localize.py','config.json','dsh.mjs','rollout.py','wild_design.py','engine.py')]+[O/'routes.jsonl',O/'route_lock.json',l]
    h={str(q.relative_to(I.parents[1])):sha(q) for q in paths}
    for f in ('policy.py','localize.py','dsh.mjs','config.json'):assert sha(I/f)==sha(TEN.parent/'inputs'/f)
    assert len(lines(TEN/'interventions.jsonl'))==288
    if mode=='freeze':
        assert not RAW.exists() and not POL.exists()
        save(LOCK,dict(files=h,utc=datetime.now(timezone.utc).isoformat()))
    assert h==load(LOCK)['files']
def template(req,arm,offsets,frame=None):
    q=req['neutral' if arm in ('neutral','coords') else 'q']
    rows=q.splitlines()
    assert len(rows)==13
    if frame:
        g=list(map(list,frame['grid']))
        for k,(dx,dy) in offsets.items():
            assert g[4+dy][4+dx]=='.';g[4+dy][4+dx]=AB[k]
        rows[2:11]=[' '.join(row) for row in g]
        rows[-1]='只剩一步。每步只走一格，不能斜走。请选择能按时到达目的地的下一步，只调用一次 propose_action。'
    if arm=='coords':
        marks=['%s (%+d,%+d)'%(AB[k],*offsets[k]) for k in 'AB']
        rows.insert(-1,'以 @ 为原点，横坐标向右为正，纵坐标向下为正。两个地点的相对坐标为'+'，'.join(marks)+'。')
    return '\n'.join(rows)
def schedule():
    rooms={r['id']:r for r in load(SOURCES[0])['fixtures']}
    def index(src):return {(q['id'],q['key'][1]):q for q in lines(src) if q['suite']=='novel' and q['key'][0]=='o'}
    req=index(SOURCES[2]);prior=index(SOURCES[3])
    frames={(z['id'],z['first']):z for z in lines(O/'routes.jsonl')}
    assert len(frames)==96 and len(req)==len(prior)==48
    rng=random.Random(121211)
    for tid,t in rooms.items():
        offsets={k:[x-y for x,y in zip(t['targets'][k]['goal'],t['start'],strict=True)] for k in 'AB'}
        tasks=list(itertools.product('AB',ARMS));rng.shuffle(tasks)
        for label,arm in tasks:
            r=req[tid,label];z=prior[tid,label];q=template(r,arm,offsets)
            g=[line.split() for line in q.splitlines()[2:11]]
            assert all(g[4+dy][4+dx]==AB[k] for k,(dx,dy) in offsets.items())
            assert r['goal']==t['targets'][label]['axis'] and '目的地为 '+AB[label]+'。' in q
            yield tid,label,arm,r,z,q,frames
def correction(v,cue,arm,means):
    u=means[cue+'_r24']
    if arm=='shuffle':u=np.random.default_rng(121210).permutation(u)
    assert arm in ('r24','shuffle')
    return round16(f64(v)+u)
def fp(v):return bytes(v).hex()
class Policy:
    def __init__(self,m,means):
        self.m=m;self.means=means;self.cache={};self.n=0
    def run(self,h,q,arm,cue):
        import mlx.core as mx
        def generate(msg,tools,free):
            assert not free and msg==messages(q) and tools==[dict(type='function',function=SCHEMA)]
            if q not in self.cache:
                m=self.m;m.mode='base';m.saved={};m.state={};m.pos=-1
                z=m.local(msg,tools)
                assert m.pos==16 and len(m.state)==len(m.saved)==32
                vals=dict(raw=z)
                if arm in ('base','r24','shuffle'):
                    before=bits(m.saved[24,'residual'])
                    vals['v']=fp(before)
                    for name in ('r24','shuffle'):
                        after=correction(before,cue,name,self.means)
                        y=mx.array(after).view(mx.bfloat16).reshape(1,1,-1)
                        vals[name]=m.run(m.state,{(24,'residual'):y},[(24,'residual')])
                del m.saved,m.state
                self.cache[q]=vals;self.n+=1
            a=self.cache[q];result=dict(a['raw'])
            if arm in ('r24','shuffle'):
                result['original_logits']=result['logits'];result['source_bf16']=a['v']
                result.update(a[arm])
            return result
        return h.proposal(q,generate)
def audit(q,arm,cue,z,means,render):
    validate(q,z)
    if render:assert render(q)==(z['rendered'],z['input_ids'])
    if arm in ('r24','shuffle'):
        u=np.frombuffer(bytes.fromhex(z['source_bf16']),dtype='<u2')
        assert len(u)==2560
        a=correction(u,cue,arm,means)
        assert z['events']==[dict(layer=24,site='residual',before=fingerprint(u),after=fingerprint(a))]
    else:assert 'events' not in z
def run(mode):
    plan(mode)
    if mode in ('freeze','init'):return
    if RAW.exists():
        old=lines(RAW)
        with np.load(AUX,allow_pickle=False) as bank:
            assert len(bank.files)==192
            for i,row in enumerate(old):
                if row['arm'] in ('r24','shuffle'):
                    for k in ('first','second'):row[k]['source_bf16']=fp(bank[str(i)+'_'+k])
    else:old=lines(TEMP) if TEMP.exists() else []
    with np.load(SOURCES[1],allow_pickle=False) as f:means=dict(f.items())
    go=mode=='run';render=renderer() if mode=='full' else None
    assert len(old)<=240 and (go or len(old)==240)
    data=[];stored={};checks=0
    with ExitStack() as stack:
        if go and len(old)<240:
            h=stack.enter_context(Harness());model=Policy(stack.enter_context(Replay()),means);out=stack.enter_context(TEMP.open('a'))
        for i,(tid,label,arm,r,prior,q,frames) in enumerate(schedule()):
            cue=r['cue'];row=dict(id=tid,goal=label,arm=arm)
            for k in ('first','second'):
                if k=='second':
                    frame=frames[tid,row['first']['action']]
                    row['observed_hash']=frame['frame']['hash']
                    q=template(r,arm,frame['offsets'],frame)
                z=old[i][k] if i<len(old) else model.run(h,q,arm,cue)
                audit(q,arm,cue,z,means,render)
                if k=='first' and arm!='coords':
                    ref=prior[arm] if arm in ('base','neutral') else prior['patches'][arm]
                    assert all(z[x]==ref[x] for x in ('action','logits','top_id','top'))
                    checks+=1
                baseline=z.get('original_logits',z['logits'])
                assert stored.setdefault(q,baseline)==baseline
                row[k]=z
            if i<len(old):assert old[i]==row
            else:
                write(out,row)
                if (i+1)%10==0:
                    model.cache.clear()
                    print(datetime.now(timezone.utc).isoformat(),i+1,model.n,flush=True)
            data.append(dict(id=tid,goal=label,arm=arm,first=row['first']['action'],second=row['second']['action']))
    assert len(data)==240 and checks==192
    if go and not RAW.exists():
        bank={};rows=lines(TEMP);assert len(rows)==240
        for i,row in enumerate(rows):
            if row['arm'] in ('r24','shuffle'):
                for k in ('first','second'):bank[str(i)+'_'+k]=np.frombuffer(bytes.fromhex(row[k].pop('source_bf16')),dtype='<u2')
        assert len(bank)==192
        with AUX.open('xb') as f:np.savez_compressed(f,**bank)
        with RAW.open('x') as f:
            for row in rows:write(f,row)
        assert rows==lines(RAW)
        with np.load(AUX,allow_pickle=False) as f:assert all(np.array_equal(u,f[k]) for k,u in bank.items())
        TEMP.unlink()
    if go and not POL.exists():
        with POL.open('x') as f:
            for row in data:write(f,row)
    assert data==lines(POL)
    print('PASS',mode,checks,'matches, 480 dsh decisions, unique inputs',len(stored))
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('init','freeze','run','verify','full')
    run(sys.argv[1])
