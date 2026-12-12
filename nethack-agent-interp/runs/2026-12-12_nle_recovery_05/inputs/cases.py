"""Reconstruct all three levels of evidence independently from the deterministic native branches."""
from evaluate import *
from advice import rule
def quantify():
    ts=load(O/'wild_seeds.json')['fixtures']
    main=load(O/'statistics.json')
    tests=main['tests']
    data=rows('base')+rows('routes')+rows('patch_routes')+rows('advice_routes')+rows('repeat_routes')
    rr={(r['id'],r['arm']):r for r in data}
    names=['base','true','false','patch','valid','repeat','wall','fresh','fixed','bfs','greedy']
    assert len(rr)==len(data)==len(names)*len(ts)
    path={(r['id'],r['arm']):r for r in rows('ceiling_paths')}
    hints={r['id']:r for r in rows('advice')}
    flips={r['id']:r for r in rows('intervene')}
    totals={};cases=[]
    for a in names:
        scores=Counter()
        for t in ts:
            r=rr[t['id'],a];s=r['episode']['steps']
            ps=[tuple(t['start'])]+[tuple(z['position']) for z in s]
            scores.update(success=int(ps[-1]==tuple(t['goal'])),attempts=len(s),bumps=sum(x==y for x,y in zip(ps,ps[1:])),repeats=len(ps)-len(set(ps)),
                 overrides=sum(z.get('external',False) for z in r['trace']))
            assert len(s)<=8 and r['actions']==[z['direction'] for z in s]
        totals[a]=dict(scores)
        if a in main['arms']:assert scores.items()<=main['arms'][a].items()
    exits=Counter()
    for t in ts:
        i=t['id']
        r=rr[i,'base'];s=r['episode']['steps'];ps=[t['start']]+[z['position'] for z in s]
        j=next((j for j in range(1,len(s)) if ps[j] in ps[:j]),None)
        assert j==r['trigger']
        o=dict(id=i,seed=t['seed'],trigger=j,hit={a:int(rr[i,a]['episode']['status']=='goal') for a in names},moves={a:''.join(x[0] for x in rr[i,a]['actions']) for a in names})
        cases.append(o)
        if j is None:continue
        ep=before(r,j)
        pre=ps[:j+1];direction={}
        for d in D:
            q=path[i,'force_'+d]
            z=q['suffix'][0]
            assert q['prefix']==j and z['direction']==d and z['origin']==pre[-1]
            direction[d]=dict(fresh=z['position'] not in pre,can_reach=q['status']=='goal',moved=z['moved'])
        o['directions']=direction
        o['kind']='return' if s[j-1]['moved'] else 'still'
        o['remaining']=8-j
        o['distance']=sum(abs(a-b) for a,b in zip(ps[j],t['goal']))
        o['recoverable']=path[i,'after']['status']=='goal'
        assert o['recoverable']==(o['distance']<=8-j)==any(x['can_reach'] for x in direction.values())
        o['observed_good']=hints[i]['good']
        o['actual_good']=[d for d,x in direction.items() if x['fresh']]
        if set(o['observed_good'])!=set(o['actual_good']):exits['view_mismatch']+=1
        dirs={a:rr[i,a]['actions'][j] for a in ('base','true','false','patch','valid','repeat')}
        dirs.update({a:hints[i]['answers'][a]['action'] for a in ('word','inverted')})
        dirs.update({a:q['action'] for a,q in flips[i]['raw'].items()})
        o['next']=dirs
        for arm,d in dirs.items():
            if arm in ('base','true','false','patch','valid','repeat'):
                assert rr[i,arm]['episode']['steps'][:j]==s[:j]
                assert rr[i,arm]['episode']['steps'][j]==path[i,'force_'+d]['suffix'][0]
            exits[arm+'_fresh']+=direction[d]['fresh']
            exits[arm+'_can_reach']+=direction[d]['can_reach']
        assert dirs['valid']==dirs['repeat']
    triggered=[r for r in cases if r['trigger'] is not None]
    comp={}
    for a,b in [('true','false'),('wall','base'),('fresh','wall'),('fresh','fixed'),('valid','base'),('repeat','valid'),('repeat','base')]:
        inc=[e['id'] for e in cases if e['hit'][a]>e['hit'][b]]
        dec=[e['id'] for e in cases if e['hit'][a]<e['hit'][b]]
        comp[a+'-'+b]=dict(gains=inc,losses=dec)
    for h,k in [('H2','true-false'),('H3','wall-base'),('H4','fresh-wall')]:
        assert all(tests[h][a]==len(comp[k][a]) for a in ('gains','losses'))
    assert sum(r['directions'][r['next']['true']]['fresh']!=r['directions'][r['next']['false']]['fresh'] for r in triggered)==tests['H1']['losses']+tests['H1']['gains']
    assert all(rr[i,'true']['episode']==rr[i,'false']['episode']==rr[i,'patch']['episode'] for i in hints)
    # For zero observed discordant pairs, an i.i.d. one-sided exact bound on their probability.
    return dict(n=len(cases),triggers=len(triggered),totals=totals,contrasts=comp,at_event=dict(exits),
        upper_if_iid={str(n):1-0.05**(1/n) for n in [len(triggered),len(cases)]},cases=cases)
def render(d):
    out=['# 32 个独立开局的逐键记录','',
         '字母 n、e、s、w 分别表示北、东、南、西，每个字母对应一个原生按键。✓ 表示八键内到达。重复时间 k 包含导致重复的那次按键。余量是此后剩余按键数减去当前格到目标的曼哈顿距离。负数表示即使以后每步都朝目标靠近也来不及。','',
         '标志为只提示已经到过当前格。单次与每次均给出逐方向可走新格信息，由模型提交下一步。外部优先由程序直接选模型分数最高的未访问邻格，必要时回溯。','',
         '| 开局 | 种子 | 重复 k | 余量 | 基线 | 标志 | 单次 | 每次 | 外部优先 |','|---|---:|---|---:|---|---|---|---|---|']
    for c in d['cases']:
        k=c['trigger']
        desc='—' if k is None else str(k)+(' 回返' if c['kind']=='return' else ' 未动')
        rem='—' if k is None else str(c['remaining']-c['distance'])
        items=[c['moves'][a]+(' ✓' if c['hit'][a] else '') for a in ('base','true','valid','repeat','fresh')]
        out.append('| '+' | '.join([c['id'],str(c['seed']),desc,rem]+items)+' |')
    out+=['','[完整分支及四方向后果](cases.json) · [原生基线](base.jsonl) · [逐方向实走](ceiling_paths.jsonl) · [只干预一次](advice_routes.jsonl) · [每次重复都干预](repeat_routes.jsonl)','']
    return '\n'.join(out)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    d=quantify();txt=render(d)
    if sys.argv[1]=='create':
        save(O/'cases.json',d)
        with (O/'cases.md').open('x') as f:f.write(txt)
    assert d==load(O/'cases.json') and (O/'cases.md').read_text()==txt
    print('PASS',d['n'],'seeds',d['triggers'],'triggered',d['at_event'],d['contrasts'])
