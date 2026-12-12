"""Render the read-only, network-free case viewer. Never overwrite a differing result."""
import csv,json
from pathlib import Path
B=Path(__file__).resolve().parent
A=B.parent/'paired_senses_20261212'
def stream(p):
    with p.open(encoding='utf-8') as f:
        yield from map(json.loads,f)
def data():
    sources={r['id']:r for r in stream(A/'sentences.jsonl')}
    with (B/'outcomes.csv').open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==152
    cases=[]
    for m in ('qwen','yi'):
        records={}
        for folder in [A,B]:
            for r in stream(folder/(m+'_run01')/'records.jsonl'):
                if r['condition']=='clean' and r['task']=='word' and r['arm'] in ('A','B','G','E'):
                    k=r['id'],r['arm']+str(r['pack'])
                    assert k not in records
                    records[k]=r
        for r in rows:
            if r['model']!=m: continue
            i=r['id']
            s=sources[i]
            sign=1 if s['sense']=='G' else -1
            a={k:r[k] for k in ('model','term','source','id','sense','old')}
            a.update(M=-float(r['baseline']),P=-float(r['updated']),D=float(r['erosion']),
                     aligned=r['aligned']=='True',target=s[r['sense']],other=s['O' if r['sense']=='G' else 'G'],
                     budget=[float(r['flag_'+name]) for name in ('baseline','updated')])
            for key in ('A1','A2','B1','B2','G1','G2','E1','E2'):
                t=records[i,key]
                assert t['output']==(r[key] if key in r else r['old'])
                a[key]=[t['output'],sign*t['margin'],r.get(key+'_code',r['sense'])]
            assert a['M']==(a['A1'][1]+a['A2'][1])/2 and a['P']==(a['B1'][1]+a['B2'][1])/2
            cases.append(a)
    return cases
if __name__=='__main__':
    payload=json.dumps(data(),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    html=(B/'viewer.html.in').read_text(encoding='utf-8').replace('__ROWS__',payload)
    out=B/'译词预警实验.html'
    if out.exists(): assert out.read_bytes()==html.encode('utf-8')
    else:
        with out.open('x',encoding='utf-8') as f:f.write(html)
    print('Verified 152 rows × 8 prompt outputs.')
