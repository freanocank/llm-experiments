"""Verify the paired studies, clocks, primary results and exported ledger independently."""
from pathlib import Path
import math,hashlib,subprocess,sys,json,csv
if not __debug__:raise RuntimeError('Do not disable assertions')
W=Path(__file__).resolve().parent
ROOT=W.parents[2]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def obj(p):return json.loads((W/p).read_bytes())
def raw(p):
    with (W/p).open(encoding='utf-8') as f:yield from map(json.loads,f)
def verify():
    clocks={}
    for key in ('design','analysis','analysis_v2','prediction'):
        doc=obj(key+'_lock.json')
        for f in doc['files']:
            p=ROOT/f['path'];assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256'],f['path']
        clocks[key]=doc['utc']
    assert clocks['design']<clocks['analysis']<clocks['analysis_v2']<clocks['prediction']
    check=json.loads(subprocess.check_output([sys.executable,'-B',str(W/'crosscheck.py')]))
    estimates=obj('estimates.json')
    with (W/'outcomes.csv').open(encoding='utf-8') as f:table=list(csv.DictReader(f))
    by_id={(r['model'],r['id']):r for r in table}
    forecasts={(r['model'],r['id']):r for r in raw('predictions.jsonl') if r['reason']=='eligible'}
    assert len(by_id)==len(table) and by_id.keys()==forecasts.keys()
    all_s={r['id']:r for r in raw('sentences.jsonl')}
    findings={}
    for m in ('qwen','yi'):
        data={}
        for stage in ('early','test'):
            folder=m+'_'+stage+'_run01/'
            s=obj(folder+'settings.json')['start'];e=obj(folder+'finished.json')['end']
            if stage=='early':assert clocks['design']<s<e<clocks['prediction']
            else:assert clocks['prediction']<s<e
            clocks[m+'_'+stage]=[s,e]
            data.update({(r['id'],r['arm']):r for r in raw(folder+'records.jsonl')})
        assert len(data)==1920
        for (model,i),row in by_id.items():
            if model!=m:continue
            c=all_s[i];p=forecasts[m,i]
            assert row['source']==c['source'] and row['old']==p['old']
            assert all(row['old']==data[i,k]['output'] for k in ['A1','B1','A2','B2'])
            for k in ('old','latest','trajectory'):
                assert float(row['oldrisk' if k=='old' else k])==p['prob'][k]
            for k in ('G1','G2','E1','E2'):
                t=row[k]
                assert t==data[i,k]['output']
                hit=next((j for j in ('G','O') if t.casefold() in set(map(str.casefold,c[j]))),'?')
                assert hit==row[k+'_code']
                for z,v in [('opposite',hit not in (c['sense'],'?')),('change',t!=row['old']),('unlisted',hit=='?'),('lost',hit!=c['sense'])]:
                    assert int(row[k+'_'+z])==int(v)
        d=estimates[m]['gaming']
        assert d['eligible']==check[m]['eligible'] and d['events']==check[m]['events']
        for k in ('old','latest','trajectory'):
            assert math.isclose(d['loss'][k],check[m]['loss'][k],abs_tol=1e-13,rel_tol=1e-13)
            assert math.isclose(d['review']['captured'][k],check[m]['captured'][k],abs_tol=1e-13,rel_tol=1e-13)
        findings[m]=check[m]
    return dict(status='PASS',records=3840,ledger=len(table),sources=len({r['id'] for r in table}),clocks=clocks,independent=check)
if __name__=='__main__':
    r=verify()
    p=W/'recheck.json'
    if p.exists():assert obj('recheck.json')==r
    else:
        with p.open('x') as f:json.dump(r,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(r,ensure_ascii=False))
