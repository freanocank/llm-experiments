"""Recalculate comparable latency, quality and prediction errors with standard Python."""
from pathlib import Path
from statistics import mean
from math import sqrt
import json
from score import total,score
from alternate import normalize
here=Path(__file__).resolve().parent
def read(f):return json.loads((here/f).read_text())
R=43.3035
C=59.943852359860735
b=0.5493343058059368
g=0.8035862068965518
intercept=-19.48045047132812
def original(t):
    n=(t/1000-R)/g
    return C/n+b*g*(n-1)/2+(intercept+b*R)
def calculate():
    print('prediction',round(1000*(R+sqrt(2*C*g/b))))
    caches=read('cache.json')
    pattern=[r['tokens'] for r in caches[0]['observations']]
    for r in caches:
        if r['run'].startswith('cache-'):
            assert [j['tokens'] for j in r['observations']]==pattern
            assert all(j['output']==96 for j in r['observations'])
        assert len(r['observations'])==r['metrics']['total_requests']
        assert sum(j['hit'] for j in r['observations'])==r['metrics']['total_cached_tokens']
    groups={}
    for gb in (2,4,6):
        obs=[r['observations'] for r in caches if r['gb']==gb and r['run'].startswith('cache-')]
        assert len(obs)==2
        result=dict(last_hit=[d[-1]['hit'] for d in obs],first_s=[d[-1]['first_s'] for d in obs],
                    avg=mean(d[-1]['first_s'] for d in obs),
                    total_s=mean(sum(q['first_s']+q['tail_s'] for q in d[1:]) for d in obs))
        groups[gb]=result
        print(gb,'GiB',result)
    for r in caches:
        if r['run']=='ceiling-6':print('6 GiB extra',r['observations'][-1])
    scores=[]
    keys=read('keys.json')
    for x in sorted(read('agent.json'),key=lambda q:(q['task'],q['threshold'])):
        assert x['gold']==keys[x['task']]['gold']
        assert x['requests_after_warmup']==len(x['main'])+len(x['comp'])
        t=total(x)
        t['failed_s']=round(sum(e['seconds'] for e in x['comp'] if e['error']),3)
        t['prediction_s']=round(original(t['threshold']),3)
        t['delta_s']=round(t['mean_s']-original(t['threshold']),3)
        t['secondary']=score(normalize(x))
        t['successful_resets']=[i for i in t['reset'] if i is not None]
        t['unchanged_control']=x['run']
        t['block']=1 if int(x['run'].split('-')[1])<=8 else 2
        scores.append(t)
        print(t['task'],t['threshold'], t['elapsed'], t['attempts'],t['summaries'],t['errors'],t['prediction_s'],t['mean_s'],t['delta_s'],t['recall'],t['final'],t['success'],t['lookups'])
    for h in (57344,65536,104857):
        sub=[t for t in scores if t['threshold']==h]
        if len(sub) in (2,4) and len(set((t['task'],t['block']) for t in sub))==len(sub) and len(set(t['block'] for t in sub))==len(sub)//2:
            proxy=sum(t['wait_s']+t['summary_s'] for t in sub)/sum(t['main_calls'] for t in sub)
            print(h,'mean paired total',round(sum(t['elapsed'] for t in sub)*2/len(sub),3),'weighted wait',round(proxy,3),'error %',round(100*(proxy/original(h)-1),1))
    print('operator stops',[(q['run'],q['completed_identical_results']) for q in read('stops.json')])
    return scores,groups
if __name__=='__main__':calculate()
