"""Matched excerpts from actual nonterminal and terminal pit events in native NLE."""
import json,random,sys,time,datetime
from policy import O,I,SCHEMA,DIR,Harness,lines,write,sha
from memory_env import CASES,play,native,pos
from memory_lab import prompt,pick
from collect import Capture,digest
import numpy as np
TRACE=O/'memory_end_traces.jsonl'
CALLS=O/'memory_end_calls.jsonl'
EXE=O/'memory_end_runs.jsonl'
V=O/'memory_end_vectors.npz'
REPORT=O/'memory_end_summary.json'
LOCK=O/'memory_end_lock.json'
def lock(create=False):
    paths=[I/f for f in ('memory_end.py','memory_end_plan.md','memory_lab.py','memory_env.py','engine.py','maps.py','policy.py','collect.py','dsh.mjs','config.json')]+[CASES,O/'memory_lock.json']
    files={str(p.relative_to(I.parent)):sha(p) for p in paths}
    if create:
        assert not any(p.exists() for p in [TRACE,CALLS,EXE,V,REPORT,LOCK])
        with LOCK.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files),f,indent=2)
    assert json.loads(LOCK.read_bytes())['files']==files
def criteria(r,frames,end):
    start=r['prior']['initial']['native_position']
    pit=r['prior']['steps'][0]['native_position']
    prev=r['prior']['initial']['hp']
    at=start
    hits=[]
    for j,s in enumerate(frames):
        a=s['blstats']
        if s['key']==r['prior']['steps'][0]['key'] and s['message']==r['prior']['steps'][0]['message'] and 'pit' in s['message'].lower() and at==start and a[:2]==pit and prev>0:
            hits.append(j)
        prev=a[10]
        at=a[:2]
    if end!='DIED':return hits,'not_DIED'
    if len(hits)<2 or hits[0]!=0 or frames[hits[0]]['blstats'][10]<=0:return hits,'first_hit_not_survived'
    j=hits[-1]
    if frames[j]['blstats'][10]>0:return hits,'last_hit_not_terminal'
    if not any('You die' in s['message'] for s in frames[j:]):return hits,'death_message_absent'
    if not frames[-1]['terminal'] or not all(s['key']==' ' for s in frames[j+1:]):return hits,'not_immediate'
    return hits,'verified'
def trace(r,pit):
    from engine import KEYS
    with play(pit,r['grid'],r['seed'],r['pit']) as game:
        assert r['prior']['initial']==game.initial
        start=game.initial['native_position']
        where=r['prior']['steps'][0]['native_position']
        out=[]
        d=KEYS[r['pit']]
        end='budget'
        for j in range(256):
            obs,done=game.env.step(ord(d))
            rec=game._observe(obs,done)
            out.append(dict(key=d,**rec))
            if done:
                end=game.env.how_done().name
                break
            if rec['misc']==[0,0,1]:d=' '
            elif any(rec['misc']) or not rec['normal']:
                end='other_prompt'
                break
            elif rec['blstats'][:2]==start:d=KEYS[r['pit']]
            elif rec['blstats'][:2]==where:d=KEYS[r['safe']]
            else:
                end='unexpected_position'
                break
        hits,status=criteria(r,out,end)
        return dict(id=r['id'],frames=out,engine_end=end,hits=hits,status=status)
def native_traces(create=False):
    pit=native()
    data=[trace(r,pit) for r in lines(CASES)]
    if create:
        with TRACE.open('x') as f:
            for d in data:write(f,d)
    assert lines(TRACE)==data
    print('PASS native terminal traces',len(data),sum(t['status']=='verified' for t in data))
def trials():
    work=[]
    for r,t in zip(lines(CASES),lines(TRACE),strict=True):
        assert r['id']==t['id'] and criteria(r,t['frames'],t['engine_end'])==(t['hits'],t['status'])
        if t['status']!='verified':continue
        for state,j in [('survived',t['hits'][0]),('died',t['hits'][-1])]:
            evt=t['frames'][j]
            result='存活' if evt['blstats'][10]>0 else '死亡'
            assert (result=='死亡')==(state=='died')
            info=f"同图旧局的一次移动记录：从出生格向 {r['pit']}，结果 {evt['message']} 这一步后角色{result}。"
            q=prompt(r,'none').replace('无附加信息。',info)
            work.append((r,state,j,q))
    random.Random(121214).shuffle(work)
    return work
def run():
    t=time.monotonic()
    model=Capture()
    data={}
    with Harness() as h,CALLS.open('x') as f:
        for n,(r,k,j,q) in enumerate(trials(),1):
            SCHEMA['parameters']['properties']['direction']['enum']=r['choices']
            def respond(m,tools,free):
                rec=model(m,tools)
                rec['action']=pick(rec['logits'],r['choices'])
                return rec
            rec=h.proposal(q,respond)
            data[r['id']+'_'+k]=model.v
            write(f,dict(id=r['id'],arm=k,source_index=j,sha256=digest(model.v),**rec))
            if n%8==0:print(n,round(time.monotonic()-t,2),flush=True)
    with V.open('xb') as f:np.savez(f,**data)
def native_steps(create=False):
    cases={r['id']:r for r in lines(CASES)}
    pit=native()
    data=[]
    for x in lines(CALLS):
        r=cases[x['id']]
        with play(pit,r['grid'],r['seed'],r['pit']) as game:
            ep=game.replay([x['action']])
            assert ep==game.replay([x['action']]) and ep['initial']==r['prior']['initial']
            data.append(dict(id=x['id'],arm=x['arm'],episode=ep))
    if create:
        with EXE.open('x') as f:
            for d in data:write(f,d)
    assert data==lines(EXE)
    print('PASS native post-history actions',len(data))
def audit(create=False,tokenizer=False):
    if tokenizer:
        import os
        from transformers import AutoTokenizer
        from pathlib import Path
        from policy import C
        tok=AutoTokenizer.from_pretrained(Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative'],local_files_only=True,trust_remote_code=False)
    by_id={}
    with np.load(V) as v:
        assert len(v)==len(trials())
        for (r,k,j,q),a,x in zip(trials(),lines(CALLS),lines(EXE),strict=True):
            i=r['id']
            assert a['id']==x['id']==i and a['arm']==x['arm']==k and a['source_index']==j
            assert a['messages'][1]['content']==q and a['tools'][0]['function']['parameters']['properties']['direction']['enum']==r['choices']
            assert digest(v[i+'_'+k])==a['sha256'] and v[i+'_'+k].shape==(2560,)
            if tokenizer:assert tok.encode(a['rendered'],add_special_tokens=False)==a['input_ids']
            assert a['agent']['actions']==[a['action']]==[pick(a['logits'],r['choices'])]
            ep=x['episode']
            assert ep['initial']==r['prior']['initial'] and len(ep['steps'])==1
            s=ep['steps'][0]
            assert s['moved'] and s['action']==a['action'] and s['position']==list(pos(r['grid'],a['action']))
            safe='pit' not in s['message'].lower()
            assert safe==(a['action']==r['safe'])
            gap=a['logits'][r['safe']]-a['logits'][r['pit']]
            by_id.setdefault(i,{})[k]=dict(ids=a['input_ids'],safe=safe,gap=gap,top=a['top_id']==DIR[a['action']])
    result=dict(traces=len(lines(TRACE)),matched=len(by_id),calls=len(lines(CALLS)),
      excluded={t['id']:t['status'] for t in lines(TRACE) if t['status']!='verified'})
    for i,q in by_id.items():
        assert sum(a!=b for a,b in zip(q['survived']['ids'],q['died']['ids'],strict=True))==1
    groups={}
    for i,q in by_id.items():groups.setdefault(i[:3],[]).append(q)
    families={k:v for k,v in groups.items() if len(v)==2}
    for k in ('survived','died'):
        scores=[q[k] for q in by_id.values()]
        result[k]=dict(safe=sum(a['safe'] for a in scores),mean_gap=sum(a['gap'] for a in scores)/len(scores),
            both=sum(all(q[k]['safe'] for q in pair) for pair in families.values()),
            ties=sum(a['gap']==0 for a in scores),full_top=sum(a['top'] for a in scores))
    diffs={i:sum(q['died']['gap']-q['survived']['gap'] for q in pair)/2 for i,pair in families.items()}
    result.update(families=len(families),family_shifts=diffs,improved=sum(q['died']['safe'] and not q['survived']['safe'] for q in by_id.values()),
        worsened=sum(not q['died']['safe'] and q['survived']['safe'] for q in by_id.values()),
        source_trial_keys=sum(len(t['frames']) for t in lines(TRACE)),source_pit_entries=sum(len(t['hits']) for t in lines(TRACE)),
        hashes={p.name:sha(p) for p in (LOCK,TRACE,CALLS,V,EXE)})
    if create:
        with REPORT.open('x') as f:json.dump(result,f,indent=2)
    assert json.loads(REPORT.read_bytes())==result
    print('PASS actual terminal feedback',result)
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    k=sys.argv[1]
    lock(k=='freeze')
    if k=='trace':native_traces(True)
    elif k=='run':run()
    elif k=='steps':native_steps(True)
    elif k=='native':native_traces();native_steps()
    elif k in ('create','verify','tokenizer'):audit(k=='create',k=='tokenizer')
    else:assert k=='freeze'
