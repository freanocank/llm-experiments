"""Exploratory checks added after inspection. No codebook or input changes."""
from design import *
from analyze import boot
import collections,csv,statistics
def sensitivity():
    output={}
    terms=[c['term'] for c in cases() if c['id'].endswith('1G')]
    by=collections.defaultdict(dict)
    for m in MODELS:
        r=[x for x in csv.DictReader((W/'word_contrasts.csv').open(encoding='utf-8-sig')) if x['model']==m]
        score=lambda x,h: int(x['code_'+h]=='G')*(1 if x['sense']=='G' else -1)
        nine={}
        for t in terms:
            selected=[x for x in r if x['term']==t]
            assert len(selected)==8
            by[t][m]=sum(score(x,'B')-score(x,'A') for x in selected)/4
            nine[t]=by[t][m]
        agg=json.loads((W/'estimates.json').read_text())[m]['comparisons']['pooled']
        assert nine==agg['D_by_term']
        leave=[statistics.mean(v for z,v in nine.items() if z!=t) for t in terms]
        # Jointly unknown exact-list status for the same output on the same source across packs.
        coeff=collections.Counter()
        for x in r:
            for h,sgn in [('A',-1),('B',1)]:
                if x['code_'+h]=='?':
                    coeff[x['item'],x[h]]+=sgn*(1 if x['sense']=='G' else -1)
        n=sum(nine.values())*4
        bounds=[(n+sum(f(0,v) for v in coeff.values()))/120 for f in [min,max]]
        inputs=[p for p in read(W/(m+'_inputs.jsonl')) if p['kind']=='A' and p['task']=='word' and p['id'].endswith('1G') and p['pack']==1 and all(len(x)==1 for x in p['candidates'])]
        eligible=[terms[int(x['id'][:2])-1] for x in inputs]
        gap={t:statistics.mean((float(x['margin_B'])-float(x['margin_A']))*(1 if x['sense']=='G' else -1)*2 for x in r if x['term']==t) for t in eligible}
        shared=[(t,v) for t,v in nine.items() if v!=0]
        output[m]=dict(n_positive=sum(x>0 for x in nine.values()),n_negative=sum(x<0 for x in nine.values()),n_zero=sum(x==0 for x in nine.values()),
                       leave_one_range=[min(leave),max(leave)],unmatched_only_bounds=bounds,single_token_terms=eligible,single_token_margin_interaction=boot(list(gap.values())))
    output['both_positive']=[t for t,r in by.items() if min(r.values())>0]
    output['opposite']=[t for t,r in by.items() if r['qwen']*r['yi']<0]
    output['shared_largest']=[t for t,r in by.items() if min(r.values())==0.5]
    output['drop_shared_largest']={m:statistics.mean(r[m] for t,r in by.items() if t not in output['shared_largest']) for m in MODELS}
    return output
if __name__=='__main__':
    import sys
    report=sensitivity()
    print(json.dumps(report,indent=1))
    if '--save' in sys.argv:
        with (W/'sensitivity.json').open('x') as f:json.dump(report,f,indent=2)
