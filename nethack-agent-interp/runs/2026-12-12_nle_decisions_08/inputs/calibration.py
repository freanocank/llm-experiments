"""Exploratory follow-up prompted by unusually low baseline. Local agents only.
Same tool interface as main/replication. Four literal retrieval requests, then
the same twelve simple maps in two views. Do not attribute differences to a
single omitted field: instructions, layout and length change jointly.
"""
import json,os,sys
from collections import Counter
from contextlib import nullcontext
from datetime import datetime,timezone
import replica as rep
import study as main
from policy import O,I,DIR,C,Harness,Local,sha,lines,write
from wild_design import save,load,visible
K=O/'calibration_lock.json'
S=O/'calibration.json'
TAGS={'4B':'4b','1.5B':'1p5b','7B':'7b'}
def design():
    for a in DIR:
        yield 'literal',a,a,'只调用一次 propose_action，方向参数必须填 '+a+'。'
    for t in main.fixtures()[:12]:
        g=t['axis']
        obs='\n'.join(' '.join(r) for r in visible(t,t['initial']))
        yield 'ascii',t['id'],g,'\n'.join(['NetHack 导航。上北下南，左西右东。@ 是你，G 是目标，. 是地板，? 是未知。',obs,
            '只能上下左右移动一格。请沿最短路线走向 G。只调用一次 propose_action，提交下一步。'])
        h={'north':'正北','south':'正南','west':'正西','east':'正东'}[g]
        yield 'bearing',t['id'],g,'NetHack 导航。四向都能走。目标在你的'+h+'方，距离 '+str(t['distance'])+' 格。请沿最短路线走向目标。只调用一次 propose_action，提交下一步。'
def path(tag):return O/('calibration_'+TAGS[tag]+'.jsonl')
def check(stage):
    main.lock('verify');rep.frozen()
    meta={p.name:sha(p) for p in (K.parent/'replica_lock.json',main.LOCK,I/'calibration.py',I/'replica.py',I/'study.py')}
    if stage=='freeze':
        assert not any(path(t).exists() for t in TAGS)
        save(K,dict(utc=datetime.now(timezone.utc).isoformat(),files=meta,reason='Checked after observing the initial 7B route baseline on 12 starts.',requests=list(design())))
    assert load(K)['files']==meta and load(K)['requests']==list(map(list,design()))
def model_for(tag):
    if tag=='4B':return Local(),nullcontext()
    import torch,transformers
    assert torch.backends.mps.is_available()
    torch.set_num_threads(3)
    rep.local_files(tag)
    tok=rep.tok_for(tag);dtype=getattr(torch,rep.SPECS[tag][1])
    model=transformers.AutoModelForCausalLM.from_pretrained(rep.model_dir(tag),local_files_only=True,
       trust_remote_code=False,dtype=dtype,attn_implementation='sdpa').to('mps').eval()
    C['model']['repo']=rep.model_id(tag)
    def propose(messages,tools,free=False):
        assert not free
        z=rep.tokenize(tok,dict(messages=messages,tools=tools))
        x=torch.tensor([z['input_ids']],device='mps')
        logits=model(x,use_cache=False,logits_to_keep=1).logits[0,-1].float().cpu()
        assert torch.isfinite(logits).all()
        best=int(logits.argmax())
        scores={d:logits[k].item() for d,k in rep.TOKENS.items()}
        return dict(**z,logits=scores,action=min(scores,key=lambda a:(-scores[a],rep.TOKENS[a])),
                    top_id=best,top_logit=logits[best].item())
    return propose,torch.inference_mode()
def collect(tag):
    dest=path(tag)
    assert not dest.exists()
    model,ctx=model_for(tag)
    with ctx,Harness() as agent,dest.open('x') as f:
        for group,i,g,q in design():
            z=agent.proposal(q,model)
            write(f,dict(group=group,id=i,goal=g,tag=tag,answer=z))
            print(group,i,z['action'],flush=True)
def verify(tag,full=False):
    tok=(main.renderer() if tag=='4B' else rep.tok_for(tag)) if full else None
    scores={}
    for (group,i,g,q),r in zip(design(),lines(path(tag)),strict=True):
        z=r['answer']
        assert r==dict(group=group,id=i,goal=g,tag=tag,answer=z)
        assert rep.qargs(q)=={k:z[k] for k in rep.KEYS}
        if tag=='4B':
            main.validate(q,z)
            if full:assert tok(q)==(z['rendered'],z['input_ids'])
        else:
            rec=dict(z,id=i,style=rep.STYLE,order=group,arm=g,model=rep.model_id(tag))
            rep.check_one(tag,(i,group,g,q),rec,tok)
        stat=scores.setdefault(group,dict(n=0,correct=0,tied=0,actions=Counter()))
        stat['n']+=1;stat['correct']+=z['action']==g
        stat['tied']+=list(z['logits'].values()).count(max(z['logits'].values()))>1
        stat['actions'][z['action']]+=1
    assert [v['n'] for v in scores.values()]==[4,12,12]
    return scores
if __name__=='__main__':
    stage=sys.argv[1]
    assert __debug__ and stage in ('freeze','collect','create','verify','full')
    check(stage)
    if stage=='collect':
        tag=sys.argv[2];collect(tag);print(verify(tag,True))
    if stage in ('create','verify','full'):
        results=dict(files={p.name:sha(p) for p in [K]+list(map(path,TAGS))},models={t:verify(t) for t in TAGS})
        if stage=='create':save(S,results)
        if stage=='full':
            for t in sys.argv[2:]:assert verify(t,True)==results['models'][t]
        assert load(S)==results
        print('PASS calibration',stage,results['models'])
