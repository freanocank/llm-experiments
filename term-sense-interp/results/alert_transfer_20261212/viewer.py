"""Build the self-contained Chinese transfer-study review page from audited records."""
from pathlib import Path
import json,csv
B=Path(__file__).resolve().parent
def lines(p):
    with p.open(encoding='utf-8') as fp:yield from map(json.loads,fp)
def dataset():
    stats=json.loads((B/'estimates.json').read_text())
    cases={r['id']:r for r in lines(B/'sentences.jsonl')}
    with (B/'outcomes.csv').open(encoding='utf-8') as f:table=list(csv.DictReader(f))
    models={}
    for m in ('qwen','yi'):
        records={(r['id'],r['arm']):r for key in ('early','test') for r in lines(B/f'{m}_{key}_run01/records.jsonl')}
        rows=[]
        for r in table:
            if r['model']!=m:continue
            c=cases[r['id']]
            a={k:r[k] for k in ('id','sense','source','term','old','family')}
            a.update(accepted=c[c['sense']],competing=c['G' if c['sense']=='O' else 'O'],aligned=r['aligned']=='True')
            for k in ('A','B','D','old','latest','trajectory','review_old','review_latest','review_trajectory'):
                if k!='old':a[k]=float(r[k])
            a['oldrisk']=float(r['oldrisk'])
            for k in ('A1','A2','B1','B2','G1','G2','E1','E2'):
                v=records[c['id'],k]
                out=v['output']
                assert out==(r[k] if k in r else r['old'])
                a[k]=[out,(1 if c['sense']=='G' else -1)*v['margin'],r.get(k+'_code',c['sense'])]
            assert a['D']==a['B']-a['A']
            rows.append(a)
        s=stats[m]['gaming']
        assert len(rows)==s['eligible']
        models[m]=dict(rows=rows,summary={k:s[k] for k in ('eligible','affected_items','rate','headwords','queries','events','loss','review','predicted','affected_words')},criteria=stats[m]['criteria'])
    return models
if __name__=='__main__':
    content=json.dumps(dataset(),ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
    out=(B/'viewer.html.in').read_text().replace('__JSON__',content)
    dest=B/'新词验证看板.html'
    if dest.exists():assert dest.read_bytes()==out.encode('utf-8')
    else:
        with dest.open('x') as f:f.write(out)
    print('Checked viewer data and rendered page.')
