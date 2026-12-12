"""Bounded dsh actions at the same tool slot as the navigation study.
Only this process changes the in-memory candidate list. Immutable files remain unchanged.
"""
from copy import deepcopy
import json,time,sys,datetime,random
import numpy as np
from search_world import ORDER,branch,DIR as COMPASS
from policy import I,O,Harness,SCHEMA,DIR,xml,lines,write,sha,PREFIX
from localize import Replay,FULL,bits,fingerprint
SPEC=deepcopy(SCHEMA)
LOCK=O/'search_lock.json'
LEDGER=O/'search_agent.jsonl'
PATCH=O/'search_patch.jsonl'
VECTORS=O/'search_vectors.npz'
LAYERS=FULL
PAIRS=[('C','P'),('P','C'),('P','L')]
ACTIONS={'search':1773,'move':3288}
COUNT={'zero':13749,'one':588}
def schema(a):
    s=deepcopy(SPEC)
    s['description']=('提交一个选项。direction 字段填写道路数标签。' if a=='I' else
                      '记录下一个游戏动作。direction 字段填写动作名称。')
    s['parameters']['properties']['direction']['enum']=list(COUNT if a=='I' else ACTIONS)[::(-1 if a=='R' else 1)]
    return s
def set_task(a):
    DIR.clear()
    DIR.update(COUNT if a=='I' else ACTIONS)
    SCHEMA.clear()
    SCHEMA.update(schema(a))
def prompt(w,a):
    hist=w['histories'][branch(a)]['steps'][-3:]
    stem='NetHack 探索。@ 玩家，. 地板，# 墙。上北下南，左西右东，只走四邻。N 北 E 东 S 南 W 西。'
    if a=='I':
        task='原路以外有几格相邻地板？zero 为零，one 为一。'
    else:
        task='继续探索新区域，选一个合适的下一步。search 原地搜索一次，move 沿可走的侧路前进一步，若没有侧路就原路退一步。'
    side=('有' if w['n'] else '无') if a in 'BD' else '?'
    log=' '.join(z['action'][0].upper()+' '+str(int(z['moved'])) for z in hist) if a in 'CDPLGRJ' else '? ? ? ? ? ?'
    handoff='最近三次朝'+w['forward'][0].upper()+'走，三次都没移位。' if a=='H' else '?'
    hint='若最近三次都没移位，就原地搜索，否则选择移动。' if a in 'GJ' else '?'
    return '\n'.join([stem,task,*(' '.join(s) for s in w['screen']),
        '原路方向 '+w['back'][0].upper()+'，原路以外的侧路 '+side,
        '最近三次记录，方向后 1 表示移位，0 表示未移位，? 表示没有提供。',log,'交接 '+handoff,'技能建议 '+hint,
        '只调用一次 propose_action。'])
def lock(create=False):
    files={p.name:sha(p) for p in [I/q for q in ['search_plan.md','search_world.py','search_agent.py',
           'engine.py','maps.py','dsh.mjs','policy.py','config.json','localize.py','verify_localize.py']]+[O/'search_frames.jsonl']}
    if create:
        assert not any(p.exists() for p in [LEDGER,PATCH,VECTORS])
        with LOCK.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            files=files,actions=ACTIONS,count=COUNT,layers=LAYERS),f,indent=2)
    assert json.loads(LOCK.read_bytes())['files']==files
def vector_name(i,a,l):return f'{i}_{a}_L{l:02}'
def tags():
    return [(a,b,l) for a,b in PAIRS for l in LAYERS]+[(a,a,4) for a in 'CP']
def run():
    bank={}
    t=time.monotonic()
    worlds=lines(O/'search_frames.jsonl')
    random.Random(121204).shuffle(worlds)
    set_task('C')
    with Replay() as rep,Harness() as agent,LEDGER.open('x') as out,PATCH.open('x') as patch:
        for tok,k in {**ACTIONS,**COUNT}.items():
            ids=rep.local.tok.encode(xml(tok),add_special_tokens=False)
            assert ids[:17]==PREFIX+[k] and len(ids)==29
        for j,w in enumerate(worlds,1):
            i=w['id']
            states={}
            saved={}
            raw={}
            for arm in ORDER:
                set_task(arm)
                rep.mode='base'
                rep.pos=-1
                rep.state={}
                rep.saved={}
                rec=deepcopy(agent.proposal(prompt(w,arm),rep.local))
                assert rep.pos==16 and len(rep.state)==32
                hashes={}
                for l in LAYERS:
                    k=vector_name(i,arm,l)
                    bank[k]=bits(rep.saved[l,'residual'])
                    hashes[k]=fingerprint(bank[k])
                if arm in 'CPL':
                    if arm in 'CP':states[arm]=rep.state
                    saved[arm]={(l,'residual'):rep.saved[l,'residual'] for l in LAYERS}
                    raw[arm]=rec
                write(out,dict(id=i,condition=arm,captures=hashes,**rec))
            set_task('C')
            for a,b,l in tags():
                r=rep.run(states[a],saved[b],[(l,'residual')])
                if a==b or l==32:assert all(r[k]==raw[b][k] for k in ['logits','top_id','top','action'])
                write(patch,dict(id=i,recipient=a,donor=b,layer=l,**r))
            print('search',j,len(worlds),'elapsed',round(time.monotonic()-t,2),flush=True)
    with VECTORS.open('xb') as f:np.savez(f,**bank)
    print('PASS search dsh decisions',len(lines(LEDGER)),'patches',len(lines(PATCH)),len(bank))
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['run'],['verify'])
    lock(sys.argv[1]=='freeze')
    print('PASS lock',sha(LOCK))
    if sys.argv[1]=='run':run()
