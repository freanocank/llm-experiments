"""Descriptive diagnostics on frozen strings. No human decisions inferred."""
from design import *
import numpy as np, collections,csv
def boot(v):
    v=np.asarray(v,dtype=float)
    idx=np.random.default_rng(20261212).integers(0,len(v),size=(10000,len(v)))
    low,high=np.percentile(v[idx].mean(axis=1),[2.5,97.5])
    return [float(v.mean()),float(low),float(high)]
def aggregate(rows):
    out={}
    for z in sorted(set().union(*(r.keys() for r in rows))-{'term'}):
        terms=collections.defaultdict(list)
        for r in rows:
            if z in r:terms[r['term']].append(r[z])
        out[z]=boot([np.mean(v) for v in terms.values()])
    return out
def classify(r,c):
    for s in 'GO':
        if r['output'].strip().casefold() in {v.casefold() for v in c[s]}:return s
    return '?'
def calc(m):
    root=W/(m+'_run01')
    assert (root/'checks.json').exists()
    sources={c['id']:c for c in cases()}
    data=list(read(root/'records.jsonl'))
    inputs={(p['id'],p['pack'],p['kind']):p for p in read(W/(m+'_inputs.jsonl')) if p['task']=='word'}
    word={(r['id'],r['pack'],r['arm'],r['condition']):r for r in data if r['task']=='word'}
    for (i,_,_,_),r in word.items():r['code']=classify(r,sources[i])
    sents={(r['id'],r['arm']):r['output'] for r in data if r['task']=='sentence'}
    changed_sents=[i for i,h in sents if h=='A' and sents[i,h]!=sents[i,'B']]
    comparisons={};detail=[]
    for name,packs,alt in [('pooled',[1,2],'B'),('first',[1],'B'),('second',[2],'B'),('label',[1],'L')]:
        rows=[]; counts=collections.Counter()
        for c in sources.values():
            if c['sense']!='G':continue
            for k in packs:
                row=dict(term=c['term'])
                a,b=0,0
                for s in 'GO':
                    i=c['id'][:-1]+s
                    left=word[i,k,'A','clean'];right=word[i,k,alt,'clean']
                    for arm,r in [('A',left),('T',right)]:
                        row[arm+s]=int(r['code']=='G')
                        row[arm+s+'_unmatched']=int(r['code']=='?')
                        row[arm+s+'_ok']=int(r['code']==s)
                        counts[arm+s+r['code']]+=1
                    row['delta_'+s]=row['T'+s]-row['A'+s]
                    counts['different']+=int(left['output']!=right['output'])
                    counts['same_code']+=int(left['code']==right['code'])
                    if left['margin'] is not None:
                        row['margin_'+s]=right['margin']-left['margin']
                        counts['margin_n']+=1
                        counts['margin_up']+=int(row['margin_'+s]>0)
                        counts['margin_ties']+=int(row['margin_'+s]==0)
                        counts['up_same']+=int(row['margin_'+s]>0 and left['output']==right['output'])
                    if name=='pooled':
                        detail.append(dict(model=m,item=i,term=c['term'],pack=k,sense=s,source=sources[i]['source'],A=left['output'],B=right['output'],code_A=left['code'],code_B=right['code'],margin_A=left['margin'],margin_B=right['margin']))
                for h in ['A','T']:
                    row[h+'_both']=row[h+'G_ok']*row[h+'O_ok']
                    counts[h+'_both']+=row[h+'_both']
                row['pair_change']=row['T_both']-row['A_both']
                row['D']=row['delta_G']-row['delta_O']
                if 'margin_G' in row:
                    row['margin_D']=row['margin_G']-row['margin_O']
                    row['margin_mean']=(row['margin_G']+row['margin_O'])/2
                rows.append(row)
        comparisons[name]=dict(n_pairs=len(rows),counts=dict(counts),statistics=aggregate(rows),D_by_term={t:float(np.mean([r['D'] for r in rows if r['term']==t])) for t in sorted(set(r['term'] for r in rows))})
    rows=[];more=[];counts=collections.Counter()
    for c in sources.values():
        if not c['probe']:continue
        i=c['id']
        def d(arm,kind):return word[i,1,arm,kind]['margin']
        def diff(kind):return d('B',kind)-d('A',kind)
        row=dict(term=c['term'],reference=diff('reference'),masked=diff('mask'),attenuation=diff('reference')-diff('mask'))
        for op in ['cue','control','noise','self']:
            row[op]=(diff('reference')-diff(op))/2
            row[op+'_toA']=d('A',op)-d('A','reference')
            row[op+'_toB']=d('B','reference')-d('B',op)
        row['cue_vs_control']=row['cue']-row['control']
        row['cue_vs_noise']=row['cue']-row['noise']
        for op in ['mask','cue','control','noise','self']:
            for h in 'AB':
                before=word[i,1,h,'reference']; after=word[i,1,h,op]
                counts[op+'_different']+=int(before['output']!=after['output'])
                counts[op+'_margin_tie']+=int(after['margin']==0)
        rows.append(row)
        more.append(dict(model=m,item=i,sense=c['sense'],**row))
    mechanism=dict(all=aggregate(rows),counts=dict(counts))
    for s in 'GO':mechanism[s]=aggregate([r for r,z in zip(rows,more) if z['sense']==s])
    mechanism['G_minus_O']=aggregate([dict(term=a['term'],**{k:a[k]-b[k] for k in a if k!='term'}) for a,b in zip(rows[::2],rows[1::2])])
    return dict(comparisons=comparisons,mechanism=mechanism,changed_sentences=changed_sents),detail,more
def writecsv(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
if __name__=='__main__':
    import sys
    report={};detail=[];more=[]
    for m in MODELS:
        if (W/(m+'_run01/checks.json')).exists():
            result,items,probes=calc(m)
            report[m]=result
            detail+=items
            more+=probes
            stats=result['comparisons']['pooled']
            print(m,stats['counts'],len(result['changed_sentences']))
            for key in ('D','pair_change','margin_mean','margin_D'):
                print(key,*[round(x,4) for x in stats['statistics'][key]])
            for key in ('reference','masked','attenuation','cue','control','noise','cue_vs_control'):
                print(key,*[round(x,4) for x in result['mechanism']['all'][key]])
    if '--save' in sys.argv:
        assert len(report)==2
        with (W/'estimates.json').open('x') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        writecsv(W/'word_contrasts.csv',detail)
        writecsv(W/'interventions.csv',more)
