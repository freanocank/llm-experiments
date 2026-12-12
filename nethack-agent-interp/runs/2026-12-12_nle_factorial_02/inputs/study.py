"""Stateless dsh calls in isolated contexts. Full records, no network."""
import random,sys,time,json,statistics,hashlib
from policy import O,I,C,Harness,Local,lines,write,DIR,STEM,choose,SCHEMA
D=list(DIR)
OPP=dict(north='south',east='west',south='north',west='east')
def maps(split):
    return [r for r in lines(O/'maps.jsonl') if r['split']==split]
def stepgrid(r,goal,first):
    original=r['routes'][first]['steps'][0]['grid']
    if goal==first:return original
    # Both targets are two cells away. Repaint the requested target without modifying visible terrain.
    a=[list(s) for s in original]
    for d,k in ((first,'.'),(goal,'G')):
        x,y=[p-b+4 for p,b in zip(r['targets'][d],r['start'])]
        if d==first:assert a[y][x]=='G'
        a[y][x]=k
    return [''.join(s) for s in a]
def gridtext(grid,compact=False):
    return '\n'.join(grid if compact else [' '.join(s) for s in grid])
def text(grid,hint='unknown',compact=False,mark=None):
    stem=STEM
    if mark:
        stem=stem.replace('G 是目标','G 和 X 是标记，只有 '+mark+' 是目标').replace('走向 G','走向目标')
    return '\n'.join([stem,gridtext(grid,compact),'Route hint: '+hint])
def dual(r,g,mark):
    rows=[list(s) for s in r['grids'][g]]
    assert 'X' not in ''.join(r['grids'][g])
    for d,k in [(g,mark),(OPP[g],'X' if mark=='G' else 'G')]:
        x,y=[p-b+4 for p,b in zip(r['targets'][d],r['start'])]
        rows[y][x]=k
    return [''.join(s) for s in rows]
def trials(stage):
    jobs=[]
    for r in maps('dev' if stage=='dev' else 'test'):
        for g in D:
            def add(q,**more):
                jobs.append((dict(id=r['id'],goal=g,**more),q))
            grid=r['grids'][g]
            if stage=='dev':
                add(text(grid),step=1)
                add(text(stepgrid(r,g,g)),step=2)
            elif stage=='neutral':add(text(grid))
            elif stage=='compact':add(text(grid,compact=True))
            elif stage=='factorial':
                for h in D:add(text(grid,h),hint=h)
            elif stage=='binding':
                for m in ['G','X']:add(text(dual(r,g,m),mark=m),mark=m)
            elif stage=='free' and int(r['id'][1:])<12:add(text(grid))
            elif stage=='steps':
                pass
    if stage=='steps':
        first={(x['id'],x['goal']):x for x in lines(O/'neutral.jsonl')}
        for r in maps('test'):
            for g in D:
                a=first[r['id'],g]
                for d in sorted({g,a['action'],correct(a,1)}):
                    jobs.append((dict(id=r['id'],goal=g,first=d),text(stepgrid(r,g,d))))
    random.Random(121202).shuffle(jobs)
    return jobs
def fit(dev):
    return {str(st):{d:statistics.fmean(a['logits'][d] for a in dev if a['step']==st) for d in D} for st in [1,2]}
def correct(a,step):
    bias=json.loads((O/'calibration.json').read_text())[str(step)]
    return choose({d:a['logits'][d]-bias[d] for d in D})
def commands():
    first={(x['id'],x['goal']):x for x in lines(O/'neutral.jsonl')}
    steps={(x['id'],x['goal'],x['first']):x for x in lines(O/'steps.jsonl')}
    for (i,g),a in sorted(first.items()):
        for arm in ['raw','calibrated','forced_raw','forced_calibrated']:
            cal='calibrated' in arm
            d=g if 'forced' in arm else correct(a,1) if cal else a['action']
            b=steps[i,g,d]
            sec=correct(b,2) if cal else b['action']
            yield dict(id=i,goal=g,arm=arm,actions=[d,sec])
def tokenize():
    import os
    from pathlib import Path
    from transformers import AutoTokenizer
    base=Path(os.getenv('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative']
    return AutoTokenizer.from_pretrained(str(base),local_files_only=True)
def preflight():
    tok=tokenize()
    encode=lambda t:tok.encode(t,add_special_tokens=False)
    def diff(a,b,n):
        assert len(a)==len(b) and sum(u!=v for u,v in zip(a,b))==n
    for r in maps('dev')+maps('test'):
        for g in D:
            base=encode(text(r['grids'][g]))
            for d in D:
                diff(base,encode(text(r['grids'][d])),2*int(g!=d))
                diff(base,encode(text(r['grids'][g],d)),1)
            x=text(dual(r,g,'X'),mark='X')
            y=text(dual(r,OPP[g],'G'),mark='G')
            diff(encode(x),encode(y),1)
    print('PASS matched lengths, 2 token locations for G, 1 for hint or binding')
def run(stage):
    if stage=='preflight':return preflight()
    if stage!='dev':
        from lock import check
        check()
    assert stage in ['dev','neutral','factorial','free','binding','compact','steps']
    todo=trials(stage)
    assert len(todo)==dict(dev=96,neutral=192,factorial=768,free=48,binding=384,compact=192,steps=len(todo))[stage]
    t=time.monotonic()
    print(time.strftime('%Y-%m-%d %H:%M:%S %z'),stage,len(todo),flush=True)
    local=Local()
    with Harness() as agent,(O/(stage+'.jsonl')).open('x') as fp:
        for n,(meta,q) in enumerate(todo,1):
            a=agent.proposal(q,local,stage=='free')
            write(fp,{**meta,**a})
            if n%32==0 or n==len(todo):print(stage,n,len(todo),round(time.monotonic()-t,2),flush=True)
    if stage=='dev':
        with (O/'calibration.json').open('x') as f:json.dump(fit(lines(O/'dev.jsonl')),f,indent=2)
    if stage=='steps':
        with (O/'commands.jsonl').open('x') as f:
            for r in commands():write(f,r)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    run(sys.argv[1])
