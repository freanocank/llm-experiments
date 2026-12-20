"""Offline comparisons and descriptive diagnostics. No service, model, or network needed."""
import contextlib, io, statistics, re
from recompute import calculate, read, original, intercept, b, R, g

def analyze():
    with contextlib.redirect_stdout(io.StringIO()):
        scores,groups=calculate()
    raw={x['run']:x for x in read('agent.json')}
    for t in scores:
        x=raw[t['unchanged_control']]
        reviews=[e for e in x['tools'] if e['turn']==8 and re.search(r'batch[1-6]\.txt',e['args']) and e['tool'] in ('read','grep','search')]
        t.update(reviews=len(reviews),review_errors=sum(bool(e['error']) for e in reviews),
                 out_of_turn=[(e['turn'],e['tool']) for e in x['tools'] if 2<=e['turn']<=6],
                 review_calls=sum(e['turn']==8 for e in x['main']),
                 review_sec=x['times'][7]['seconds'], max_input=max(e['input'] for e in x['main']),
                 write_attempts=sum(e['tool']=='write' for e in x['tools']))
    return scores,groups

def aggregate(scores):
    n=sum(t['main_calls'] for t in scores)
    sec=sum(t['elapsed'] for t in scores)
    first=sum(t['wait_s'] for t in scores)
    comp=sum(t['summary_s'] for t in scores)
    observed=(first+comp)/n
    h=scores[0]['threshold']
    predicted=original(h)
    return dict(threshold=h,calls=n,wall=sec,wait=first,comp=comp,rest=sec-first-comp,
                attempts=sum(t['attempts'] for t in scores),failures=sum(t['errors'] for t in scores),
                failed_sec=sum(t['failed_s'] for t in scores),estimate=predicted,actual=observed,
                error_s=observed-predicted,error_pct=100*(observed/predicted-1))

if __name__=='__main__':
    scores,groups=analyze()
    for t in scores:
        print(t['unchanged_control'],*[(k,t[k]) for k in ('main_calls','secondary','reset','wait_s','summary_s','failed_s','reviews','review_errors','review_calls','review_sec','out_of_turn','max_input','write_attempts')])
    for h in sorted(set(t['threshold'] for t in scores)):
        sub=[t for t in scores if t['threshold']==h]
        if len(sub) in (2,4):
            a=aggregate(sub)
            print({k:round(v,3) for k,v in a.items()})
    raw=read('agent.json')
    resets=[q['tokens'] for x in read('phases.json') for q in x['blocks'] if q['summaries']]
    print('reset n/min/median/max',len(resets),min(resets),statistics.median(resets),max(resets))
    for x in raw:
        main=x['main']
        intervals=[q['input']-p['input'] for p,q in zip(main,main[1:]) if not any(p['seq']<c['seq']<q['seq'] for c in x['comp'])]
        print(x['run'],'growth not crossing attempts',intervals)
    points=[q for x in raw for q in x['main'] if q['hit']==38912]
    for name,sub in [('in range',[q for q in points if 42398<=q['input']<=59255]),('above',[q for q in points if q['input']>59255])]:
        diffs=[q['wait']-(intercept+b*q['input']/1000) for q in sub]
        if diffs:print(name,len(diffs),'mean signed error',round(statistics.mean(diffs),3),'MAE',round(statistics.mean(map(abs,diffs)),3))
    for x in read('cache.json'):
        k=x['observations'][-1]
        cap=x['gb']//2*38912
        adj=min(cap,x['observations'][-2]['tokens']//2048*2048)
        print(x['run'],'raw pred',cap,'limited',adj,'hit',k['hit'],'diff%',round((k['hit']/adj-1)*100,2),'pressure',x['max_pressure'],'free%',x['lowest_free_pct'])
