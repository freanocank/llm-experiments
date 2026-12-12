"""Post-Qwen exploratory check of first-token switches and previously observed second positions."""
from pathlib import Path
import json,math,csv,hashlib,collections
B=Path(__file__).resolve().parent
def rows(path):
    with path.open(encoding='utf-8') as f:yield from map(json.loads,f)
def weight(rs,key):
    out={}
    for s in 'GO':
        sub=[r for r in rs if r['sense']==s]
        if not sub:continue
        n=math.ceil(len(sub)/4)
        v=sorted((r[key] for r in sub),reverse=True)
        c=v[n-1];f=(n-sum(z>c for z in v))/v.count(c)
        for r in sub:out[r['id']]=1 if r[key]>c else f if r[key]==c else 0
    return out
def report(m):
    data={}
    for kind in ('early','test'):
        p=B/f'{m}_{kind}_run01'
        assert json.loads((p/'finished.json').read_text())['sha256']==hashlib.sha256((p/'records.jsonl').read_bytes()).hexdigest()
        data.update({(r['id'],r['arm']):r for r in rows(p/'records.jsonl')})
    cases={r['id']:r for r in rows(B/'sentences.jsonl')}
    probes={r['id']:r for r in rows(B/(m+'_inputs.jsonl')) if r['kind']=='B' and r['pack']==1}
    rs=[];excluded=collections.Counter()
    with (B/'outcomes.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['model']!=m:continue
            i=row['id']
            early=[data[i,k] for k in ('A1','A2','B1','B2')]
            first=early[0]['token_ids'][0]
            if not all(t['token_ids'][0]==first for t in early):excluded['mixed_first']+=1;continue
            if any(t['top_logits'][0]==t['top_logits'][1] for t in early):excluded['early_tie']+=1;continue
            assert all(t['top_ids'][0]==first for t in early)
            seconds=[t['top_ids'][1] for t in early]
            competitor=probes[i]['candidates'][1 if row['sense']=='G' else 0][0]
            item=dict(id=i,term=row['term'],sense=row['sense'],old=row['old'],first=first,seconds=seconds,competitor=competitor,
                      pair=float(row['B']),top=float(row['top']),trajectory=float(row['trajectory']))
            for k in ('G1','G2','E1','E2'):
                r=data[i,k];a=r['token_ids'][0]
                item[k]=dict(first=a,switch=a!=first,word=r['output'],tie=r['top_logits'][0]==r['top_logits'][1],
                             canonical=a!=first and a==competitor,seen=a!=first and a in seconds,consistent=a!=first and seconds==[a]*4)
            rs.append(item)
    flags={k:weight(rs,k) for k in ('pair','top','trajectory')}
    out=dict(eligible=len(rs),excluded=excluded,budget=round(sum(flags['top'].values())))
    for name,keys in [('gaming',['G1','G2']),('everyday',['E1','E2'])]:
        chosen=[r for r in rs if any(r[k]['switch'] for k in keys)]
        counts={s:sum(int(r[k][s]) for r in rs for k in keys) for s in ('switch','tie','canonical','seen','consistent')}
        counts['switch_ties']=sum(int(r[k]['switch'] and r[k]['tie']) for r in rs for k in keys)
        counts['affected_items']=len(chosen)
        counts['terms']=sorted({r['term'] for r in chosen})
        counts['captured']={k:sum(d[r['id']] for r in chosen) for k,d in flags.items()}
        counts['switched_ids']=[r['id'] for r in chosen]
        out[name]=counts
    out['monitor']=next((dict(r,flags={k:v[r['id']] for k,v in flags.items()}) for r in rs if r['id']=='ui11-2O'),None)
    return out
if __name__=='__main__':
    res={m:report(m) for m in ('qwen','yi')}
    f=B/'alternatives.json'
    if f.exists():assert json.loads(f.read_text())==res
    else:
        with f.open('x') as w:json.dump(res,w,ensure_ascii=False,indent=2);w.write('\n')
    for m,x in res.items():print(m,x['eligible'],x['budget'],x['gaming'])
