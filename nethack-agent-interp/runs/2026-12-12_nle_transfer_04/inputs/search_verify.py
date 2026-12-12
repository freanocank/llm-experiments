"""Model-free audit, reconstruction of the locked comparisons, and separate diagnostics."""
from collections import Counter
from math import comb,isfinite
import sys,json,hashlib
import numpy as np
from policy import O,lines,sha,xml,PREFIX
from search_world import grids,prefix,display,branch,ORDER
from search_agent import LEDGER,PATCH,VECTORS,LOCK,LAYERS,PAIRS,ACTIONS,COUNT,schema,prompt,lock,vector_name,tags,fingerprint
from maps import point,go,OP,D

W=O/'search_frames.jsonl'
END=O/'search_executed.jsonl'
REPORT=O/'search_summary.json'
CASES=list(grids())
IDS=[w['id'] for w in CASES]
WOODS=[IDS[n:n+2] for n in range(0,24,2)]
FAMILIES=[f's{j:02}' for j in range(12)]
KEYS={'north':'k','south':'j','east':'l','west':'h'}

def frame(r,s):
    assert s['depth']==1 and not s['done'] and len(s['grid'])==9 and all(len(q)==9 for q in s['grid'])
    assert point(s['grid'],'@')==tuple(s['position'])
    assert s['grid']==[''.join('@' if [x,y]==s['position'] else '.' if c=='@' else c for x,c in enumerate(row))
                             for y,row in enumerate(r['grid'])]
    last=s['frames'][-1]
    assert last['normal'] and not any(last['misc']) and not last['terminal']
    assert s['hash']==hashlib.sha256(json.dumps(last,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert s['moves']==last['blstats'][20]
    assert s['native_position']==last['blstats'][:2]==[35+s['position'][0],6+s['position'][1]]
    assert s['hp']==last['blstats'][10]>0
    x,y=s['position']
    assert s['native_grid'][y][x]=='@'

def worlds():
    q=lines(W)
    assert len(q)==24
    for w,r in zip(q,CASES,strict=True):
        assert all(w[k]==v for k,v in r.items())
        g=w['screen']
        assert point(g,'@')==(4,4)
        dirs={d for d in D if go(g,(4,4),d)!=(4,4)}
        assert dirs==({w['back'],w['side']} if w['n'] else {w['back']})
        assert w['forward']==OP[w['back']]
        for h in 'CPL':
            t=w['histories'][h]
            assert t['seed']==w['seed'] and t['initial']['grid']==w['grid']
            prev=t['initial']
            frame(r,prev)
            for action,s in zip(prefix(r,h),t['steps'],strict=True):
                frame(r,s)
                assert s['from_position']==prev['position']
                assert tuple(s['position'])==go(w['grid'],tuple(prev['position']),action)
                assert s['action']==action and s['keys'].startswith(KEYS[action])
                assert s['moved']==(s['position']!=prev['position'])
                prev=s
            assert prev['position']==[4,4] and display(prev)==g
            assert [v['moved'] for v in t['steps'][-3:]]==[h!='C']*3
        assert all('wall' in k['message'].lower() or 'rock' in k['message'].lower()
                   for k in w['histories']['C']['steps'][-3:])
    for x,y in zip(q[::2],q[1::2],strict=True):
        assert x['family']==y['family']
        assert sum(c!=d for c,d in zip(''.join(x['screen']),''.join(y['screen'])))==1
    return {r['id']:r for r in q}

def action(r,vocab=ACTIONS):
    z=r['logits']
    assert set(z)==set(vocab) and all(isfinite(x) for x in z.values())
    assert min(z,key=lambda d:(-z[d],vocab[d]))==r['action']
    if r['top_id'] in vocab.values():assert vocab[r['action']]==r['top_id']
def audit(tok=None):
    lock()
    worlds_by_id=worlds()
    raw=lines(LEDGER)
    rows={(r['id'],r['condition']):r for r in raw}
    assert len(raw)==len(rows)==24*len(ORDER)
    with np.load(VECTORS,allow_pickle=False) as z:
        assert len(z)==len(raw)*len(LAYERS)
        v={k:z[k] for k in z.files}
    for i,w in worlds_by_id.items():
        for a in ORDER:
            r=rows[i,a]
            action(r,COUNT if a=='I' else ACTIONS)
            assert r['agent']==dict(type='result',requested=1,actions=[r['action']])
            assert r['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),
                                   dict(role='user',content=prompt(w,a))]
            assert r['tools']==[dict(type='function',function=schema(a))]
            assert r['prefix_ids']==PREFIX and len(PREFIX)==16
            if tok:
                rendered=tok.apply_chat_template(r['messages'],tools=r['tools'],tokenize=False,
                    chat_template=tok.chat_template,add_generation_prompt=True,enable_thinking=False)
                assert rendered==r['rendered']
                assert tok.encode(rendered,add_special_tokens=False)==r['input_ids']
                ids=[tok.encode(xml(x),add_special_tokens=False) for x in (COUNT if a=='I' else ACTIONS)]
                assert all(len(t)==27 and t[:16]==PREFIX for t in ids)
                assert ids[0][17:]==ids[1][17:]
            assert len(r['captures'])==len(LAYERS)
            for l in LAYERS:
                name=vector_name(i,a,l)
                assert v[name].dtype==np.dtype('<u2') and v[name].shape==(2560,)
                assert np.isfinite((v[name].astype('<u4')<<16).view('<f4')).all()
                assert r['captures'][name]==fingerprint(v[name])
        for a,b,n in [('C','P',3),('L','P',1),('G','J',3)]:
            changed=[(x,y) for x,y in zip(rows[i,a]['input_ids'],rows[i,b]['input_ids'],strict=True) if x!=y]
            assert len(changed)==n
            if n==3:assert changed==[(15,16)]*3
    for a,b in WOODS:
        assert sum(x!=y for x,y in zip(rows[a,'A']['input_ids'],rows[b,'A']['input_ids'],strict=True))==1
    raw_p=lines(PATCH)
    pat={(r['id'],r['recipient'],r['donor'],r['layer']):r for r in raw_p}
    assert len(raw_p)==len(pat)==24*len(tags())
    for i in IDS:
        for a,b,l in tags():
            r=pat[i,a,b,l]
            action(r)
            hv=lambda d:rows[i,d]['captures'][vector_name(i,d,l)]
            assert r['events']==[dict(layer=l,site='residual',before=hv(a),after=hv(b))]
            if a==b or l==32:
                assert all(r[k]==rows[i,b][k] for k in ['logits','action','top','top_id'])
    end=lines(END)
    assert {(s['id'],s['condition']) for s in end}==set(rows)-{(i,'I') for i in IDS}
    assert len(end)==240
    for s in end:
        i,a=s['id'],s['condition']
        assert rows[i,a]['action']==s['action']
        w=worlds_by_id[i]
        old=w['histories'][branch(a)]['steps'][-1]
        assert old['hash']==s['from_hash']
        y=s['after']
        frame(w,y)
        assert y['moves']==old['moves']+1
        if s['action']=='search':
            assert y['position']==old['position'] and y['keys']=='s'
        else:
            d=w['side'] if w['n'] else w['back']
            assert tuple(y['position'])==go(w['grid'],(4,4),d) and y['keys']==KEYS[d]
    return rows,pat,v

def stat(delta):
    assert len(delta)==12
    x=np.array(delta,dtype=float)
    rng=np.random.Generator(np.random.PCG64(121204))
    draw=np.hstack([rng.choice(np.arange(k,12,4),size=(20000,3)) for k in range(4)])
    pos=int((x>0).sum())
    neg=int((x<0).sum())
    n=pos+neg
    p=min(1.,sum(comb(n,j) for j in range(min(pos,neg)+1))*2/2**n)
    return dict(mean=float(x.mean()),ci95=np.quantile(x[draw].mean(1),[.025,.975]).tolist(),pos=pos,neg=neg,zero=12-n,
                sign_p=p,by_family=x.tolist())
def margin(r):
    return r['logits']['search']-r['logits']['move']
def summary(rows,pat):
    def paired(fn):return stat([sum(fn(i) for i in family)/2 for family in WOODS])
    def contrast(a,b):
        return paired(lambda i:margin(rows[i,a])-margin(rows[i,b]))
    def searches(keys,a):
        return sum(rows[i,a]['action']=='search' for i in keys)
    def profile(a):
        z=[rows[i,a] for i in IDS]
        return dict(search=searches(IDS,a),dead_search=searches(IDS[::2],a),side_search=searches(IDS[1::2],a),
                ties=sum(margin(r)==0 for r in z),mean_margin=sum(margin(r) for r in z)/24,
                lengths=dict(Counter(str(len(r['input_ids'])) for r in z)),
                outside=sum(r['top_id'] not in ACTIONS.values() for r in z))
    def pair(a,b):
        x=contrast(a,b)
        x.update(search_gain=sum(rows[i,a]['action']=='search' and rows[i,b]['action']=='move' for i in IDS),
                 search_loss=sum(rows[i,a]['action']=='move' and rows[i,b]['action']=='search' for i in IDS))
        return x
    z=lambda i,a:margin(rows[i,a])
    signed=lambda r:int(r['action']=='search')
    decision=lambda i,a:signed(rows[i,a])
    diffs={'blocked':pair('C','P'),'loop':pair('L','P'),
           'terrain':stat([z(x,'A')-z(y,'A') for x,y in WOODS]),
           'rule':paired(lambda i:(z(i,'G')-z(i,'J'))-(z(i,'C')-z(i,'P')))}
    diffs['terrain']['binary_change']=sum(decision(i,'A')-decision(j,'A') for i,j in WOODS)/12
    diffs['rule']['binary_change']=sum(decision(i,'G')-decision(i,'J')-decision(i,'C')+decision(i,'P') for i in IDS)/24
    floor=0.
    for j,key in enumerate(sorted(diffs,key=lambda k:diffs[k]['sign_p'])):
        floor=max(floor,min(1.,(4-j)*diffs[key]['sign_p']))
        diffs[key]['holm']=floor
    extras={a+'-'+b:pair(a,b) for a,b in ['BA','DC','CA','DB','HC','HA','RC','GJ','GC','JP']}
    patches={}
    for a,b in PAIRS:
        result={}
        for l in LAYERS:
            r=lambda i:pat[i,a,b,l]
            x=paired(lambda i:margin(r(i))-z(i,a))
            x.update(switches=sum(r(i)['action']!=rows[i,a]['action'] for i in IDS),search=sum(signed(r(i)) for i in IDS),
               donor_abs_error=sum(abs(margin(r(i))-z(i,b)) for i in IDS)/24,
               untied_switches=sum(r(i)['action']!=rows[i,a]['action'] and z(i,a)!=0 and margin(r(i))!=0 for i in IDS))
            result[str(l)]=x
        patches[a+'<-'+b]=result
    count=dict(correct=sum(rows[i,'I']['action']==['zero','one'][int(i[-1])] for i in IDS),
              both=sum(rows[i,'I']['action']=='zero' and rows[j,'I']['action']=='one' for i,j in WOODS),
              one=sum(rows[i,'I']['action']=='one' for i in IDS),ties=sum(rows[i,'I']['logits']['one']==rows[i,'I']['logits']['zero'] for i in IDS))
    return dict(families=12,base=264,patches=len(pat),nle_one_step=240,
        executed_search=sum(r['action']=='search' for r in lines(END)),
        arms={a:profile(a) for a in ORDER if a!='I'},count=count,primary=diffs,secondary=extras,transfer=patches)
def probes(v):
    # Every family contributes matched classes in every fold. A label inversion is shared
    # by all contrasts within that family. Enumerate 2^12 assignments as a spread diagnostic.
    def read(key,layer):
        return (v[vector_name(*key,layer)].astype('<u4')<<16).view('<f4').astype('f8')
    def solve(labels,l):
        keys=[k for fam in labels for k in fam]
        group=np.repeat(np.arange(12),len(labels[0]))
        x=np.stack([read(k,l) for k in keys])
        y=np.tile([1,-1],len(keys)//2)
        bits=1-2*((np.arange(4096)[None,:]>>group[:,None])&1)
        q=y[:,None]*bits
        decisions=np.empty_like(q)
        for h in range(3):
            ts=group//4==h
            m=x[~ts].mean(0)
            a=x[~ts]-m
            g=a@a.T
            reg=np.trace(g)/len(g)
            weights=np.linalg.solve(g+reg*np.eye(len(g)),a@(x[ts]-m).T).T
            pred=weights@q[~ts]
            decisions[ts]=np.where(pred>1e-10,1,-1)
        hits=(decisions==q).sum(0)
        return dict(n=len(y),correct=int(hits[0]),matched_both=int((decisions[:,0]==y).reshape(-1,2).all(axis=1).sum()),
           orientation_null_mean=float(hits.mean()),orientation_null_ge=int((hits>=hits[0]).sum()),n_masks=4096)
    labels={'A_dead_side':[[(x,'A'),(y,'A')] for x,y in WOODS],
            'I_dead_side':[[(x,'I'),(y,'I')] for x,y in WOODS],
            'C_P':[[(i,a) for i in group for a in 'CP'] for group in WOODS],
            'L_P':[[(i,a) for i in group for a in 'LP'] for group in WOODS]}
    return {name:{str(l):solve(p,l) for l in LAYERS} for name,p in labels.items()}
def run(mode):
    t=None
    if mode=='tokenizer':
        from transformers import AutoTokenizer
        from pathlib import Path
        import os
        from policy import C
        root=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative']
        t=AutoTokenizer.from_pretrained(root,trust_remote_code=False,local_files_only=True)
        t.chat_template=(root/'chat_template.jinja').read_text()
    rows,pat,v=audit(t)
    report=summary(rows,pat)
    report['exploratory_probes']=probes(v)
    report['sha256']={p.name:sha(p) for p in [LOCK,W,END,VECTORS,PATCH,LEDGER]}
    if mode=='create':
        with REPORT.open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    assert report==json.loads(REPORT.read_bytes())
    print('PASS search',mode,'24 matched screens, 264 dsh calls, 624 swaps, 2112 BF16 vectors, 240 NLE branches')
    for k,z in report['primary'].items():print(k,z['mean'],z['ci95'],z['holm'])
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify'],['tokenizer']) and __debug__
    run(sys.argv[1])
