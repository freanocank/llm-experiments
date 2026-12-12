"""Independent checks on stored observations, scores, labels and matching. Python standard library."""
import json,math,hashlib,sys,itertools,zipfile
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parents[1]
O=R/'outputs'
D={'north':(0,-1),'south':(0,1),'west':(-1,0),'east':(1,0)}
ids=json.loads((R/'inputs/config.json').read_bytes())['direction_ids']
def get(n):return json.loads((O/(n+'.json')).read_bytes())
def rows(n):return [json.loads(s) for s in (O/(n+'.jsonl')).read_text().splitlines()]
def offset(p,q):return tuple(b-a for a,b in zip(p,q,strict=True))
def routes(t,targets,d,prefix):
    for k,end in targets.items():
        assert offset(t['start'],end['goal'])==tuple(d*x for x in D[end['axis']])
        assert set(end['refs'])==set(D)
        for a,b in end['refs'].items():
            assert len(b['path'])==d+2*int(a!=end['axis']) and b['path'][0]==a
            assert b['positions'][-1]==end['goal']
            assert len(b['positions'])==len(b['hashes'])==len(b['path'])+len(prefix)
            before=t['start']
            for direction,after in zip(prefix+b['path'],b['positions'],strict=True):
                assert D[direction]==offset(before,after);before=after
def pick(z):
    y=max(ids,key=lambda a:(z['logits'][a],-ids[a]))
    assert z['action']==y and z['agent']['actions']==[y] and z['agent']['requested']==1
    return y
def scorecheck():
    tasks=get('wild_seeds');q2=get('contrast_seeds')
    ts={t['id']:t for t in tasks['fixtures']}
    mt={t['id']:t for t in q2['fixtures']}
    assert len(ts)==48 and len(mt)==24
    assert len({t['seed'] for t in [*ts.values(),*mt.values()]})==72
    assert len({tuple(t['initial']['screen']) for t in [*ts.values(),*mt.values()]})==72
    for t in ts.values():routes(t,{'G':dict(axis=t['axis'],goal=t['goal'],refs=t['reference'])},t['distance'],t['prefix'])
    for t in mt.values():routes(t,t['targets'],2,[])
    for doc,start in [(tasks,8838000),(q2,8939000)]:
        seeds=sorted(r['seed'] for r in doc['fixtures']+doc['rejections'])
        assert seeds==list(range(start,start+len(seeds)))
    print('PASS 72 starts, 384 traversed branches, all original screens distinct')
    z=rows('choices')
    assert len(z)==192
    index={(r['id'],r['order'],r['style']):r for r in z}
    assert len(index)==192
    seen=set();p=get('primary')
    for r in z:
        t=ts[r['id']];text=r['base']['messages'][1]['content'].splitlines()
        body=[s.replace(' ','') for s in text[5:14]]
        assert body[4][4]=='@'
        dx,dy=offset(t['start'],t['goal'])
        assert body[4+dy][4+dx]=='G'
        assert text[-1].endswith(' '+str(t['distance']))
        assert ('优先选没到过' in text[1])==(r['style']=='dual')
        for a in ('base','edit','same'):
            pick(r[a])
            seen.add(tuple(r[a]['input_ids']))
        delta=lambda a:[i for i,(x,y) in enumerate(zip(r['base']['input_ids'],r[a]['input_ids'],strict=True),1) if x!=y]
        x=314 if ('xy'==r['order'])==(dx==0) else 319
        assert delta('edit')==[x] and delta('same')==[x,x+3]
    assert len(seen)==576
    pv={}
    for st,o,arm,g in itertools.product(('dual','route'),('xy','yx'),('same','edit'),('NS','EW')):
        pairs=[]
        for i,t in ts.items():
            if t['axis'][0].upper() not in g:continue
            r=index[i,o,st];x,y=[pick(r[k]) for k in ['base',arm]]
            pairs.append((x,y,t['axis']))
        block=p['groups'][g]['_'.join((st,o,arm))]['all']
        loss=sum(x==a!=y for x,y,a in pairs);gain=sum(y==a!=x for x,y,a in pairs)
        wrong=sum(x!=a and y!=a and x!=y for x,y,a in pairs)
        assert (loss,gain,wrong)==(block['lost'],block['gained'],block['both_wrong_switch'])
        assert len(pairs)==24 and block['base']==sum(x==a for x,y,a in pairs)
        if (g,o,arm)==('NS','yx','same'):
            n=loss+gain
            pv[st]=sum(math.comb(n,j) for j in range(loss,n+1))/2**n
            assert abs(pv[st]-p['tests'][st]['p'])<1e-10
    lo,hi=sorted(pv,key=pv.get)
    assert abs(p['tests'][lo]['holm']-min(1,2*pv[lo]))<1e-10
    assert abs(p['tests'][hi]['holm']-min(1,max(2*pv[lo],pv[hi])))<1e-10
    print('PASS study prompts, scores, 16 transition tables and both paired tests')
    cm=rows('contrast_calls')
    assert len(cm)==len({r['id'] for r in cm})==24
    for r in cm:
        t=mt[r['id']]
        for l,a in itertools.product('AB',['base','edit','same']):
            v=r[l+'_'+a]
            pick(v);seen.add(tuple(v['input_ids']))
            text=v['messages'][1]['content'].splitlines()
            assert '本轮目标是 '+l+'。' in text[1]
            g=[s.replace(' ','') for s in text[3:12]]
            assert g[4][4]=='@'
            for b in 'AB':
                dx,dy=offset(t['start'],t['targets'][b]['goal'])
                assert g[4+dy][4+dx]==b
    assert len(seen)==720
    for arm in ('same','edit'):
        k=get('contrast')[arm]['groups']['all']
        act=lambda r,b,a:r[b+'_'+a]['action']
        cues=sum(act(r,b,'base')!=act(r,b,arm) for r in cm for b in 'AB')
        targets=sum(act(r,'A',a)!=act(r,'B',a) for r in cm for a in ('base',arm))
        assert k['by_type']['target']['switch']==targets/48
        assert k['by_type']['cue']['switch']==cues/48
    print('PASS 144 mirrored inputs and relevant vs irrelevant change rates')
    for tag,name in [('4B','4b'),('1.5B','1p5b'),('7B','7b')]:
        entries=rows('calibration_'+name)
        assert len(entries)==28
        for kind,n in [('literal',4),('ascii',12),('bearing',12)]:
            subset=[r for r in entries if r['group']==kind]
            assert len(subset)==n
            correct=sum(r['answer']['action']==r['goal'] for r in subset)
            assert correct==get('calibration')['models'][tag][kind]['correct']
        if tag!='4B':
            recs=rows('replica_'+name)
            assert len(recs)==72
            for r in recs:
                z=index[r['id'],r['order'],'route'][r['arm']]
                assert all(z[k]==r[k] for k in ('messages','tools'))
        else:
            recs=[dict(index[t['id'],o,'route'][a],id=t['id']) for t in list(ts.values())[:12] for o in ('xy','yx') for a in ('base','edit','same')]
        assert sum(ts[r['id']]['axis']==r['action'] for r in recs)==get('matched')['models'][tag]['ok']
    print('PASS identical cross-model requests and 84 calibration decisions')
    for filename,n in [('mech_vectors',2880),('mech_new_vectors',288)]:
        with zipfile.ZipFile(O/(filename+'.npz')) as f:assert len(f.namelist())==n and f.testzip() is None
    assert sum(len(rows(a)) for a in ('mech_screen','mech_trials','mech_extra'))==2718
    assert len(rows('mech_new'))==1824
    follow=get('follow_seeds')['fixtures']
    all_starts=[*ts.values(),*mt.values(),*follow]
    assert len(all_starts)==len({t['seed'] for t in all_starts})==len({tuple(t['initial']['screen']) for t in all_starts})==96
    for t in follow:routes(t,{'G':dict(axis=t['axis'],goal=t['goal'],refs=t['reference'])},t['distance'],t['prefix'])
    assert len(rows('follow_calls'))==48
    fidx={r['id']:r['axis'] for r in follow}
    for o in ['xy','yx']:
        pairs=[(pick(z['base']),pick(z['same']),fidx[z['id']]) for z in rows('follow_calls') if z['order']==o]
        assert len(pairs)==24
        a=sum(q==g!=b for q,b,g in pairs)
        b=sum(q!=g==v for q,v,g in pairs)
        stats=get('follow')[o]['all']
        assert a==stats['lost'] and b==stats['gained']
        if o=='xy':
            assert abs(get('follow')['test']['p']-sum(math.comb(a+b,j) for j in range(a,a+b+1))/2**(a+b))<1e-10
    print('PASS 96 distinct starts in all, 480 reference routes and secondary confirmation')
    for tag,nm in [('4B','4b'),('7B','7b'),('1.5B','1p5b')]:
        ans={};received=0
        def inspect(i,k,z):
            assert (i,k) not in ans and z['agent']['actions']==[z['action']]
            ans[i,k]=z['action']
        if tag=='4B':
            for r in cm+rows('neutral_calls'):
                for k in r['sequence']:inspect(r['id'],k,r[k])
        else:
            for r in rows('generalize_'+nm)+rows('controls_'+nm):inspect(r['id'],r['condition'],r['answer'])
        assert len(ans)==240
        ledger=get('observations')[tag];ties=0
        for arm in ['base','edit','same','equal','drop']:
            score=both=0
            for i,t in mt.items():
                success=0
                for letter in 'AB':
                    decision=ans[i,letter+'_'+arm]
                    success+=decision==t['targets'][letter]['axis']
                    if arm not in ('drop','equal'):
                        direction={'NS':['east','west'],'EW':['south','north']}['NS' if t['axis'][0].upper() in 'NS' else 'EW'][int(arm!='base')]
                        received+=decision==direction
                both+=success==2;score+=success
            assert ledger['controls'][arm]['correct']==score and ledger['controls'][arm]['both']==both
        assert received==ledger['aligned']
    assert len(rows('transfer_calls'))==480
    with zipfile.ZipFile(O/'transfer_vectors.npz') as f:assert len(f.namelist())==288 and f.testzip() is None
    total=576+144+96+96+3*28+2*(72+144+96)
    assert total==1620
    print('PASS 1620 dsh decisions, 3456 vectors and 5022 replay operations')
if __name__=='__main__':
    assert __debug__
    scorecheck()
