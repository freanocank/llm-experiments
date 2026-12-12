"""Supplementary exact empirical noun-bootstrap quantiles under the locked filters."""
from exact_destination import summarize, csv, Path, json

def cases(rows,kind):
    for r in rows:
        r=r.copy()
        if kind=='G_untied':
            if any(float(r[a+'_gap'])==0 for a in ('G1','G2','G3')):continue
        elif kind=='G_strong':
            # Only change indicators matter to summarize(). Zero out weak switches.
            for a in ('G1','G2','G3'):
                if float(r[a+'_gap'])<=.25:r[a+'_id']=r['first']
        else:raise KeyError(kind)
        yield r
if __name__=='__main__':
    root=Path(__file__).parent
    with (root/'outcomes.csv').open(newline='',encoding='utf8') as f:
        rows=list(csv.DictReader(f))
    point=json.loads((root/'estimates.json').read_bytes())
    out={}
    for m in point:
        items=[r for r in rows if r['model']==m]
        out[m]={}
        for key in ('G_untied','G_strong'):
            z=summarize(cases(items,key))
            d=point[m][key]['dest']
            assert z['observed_difference']==d['delta']
            assert z['contributing_switches']==d['queries'] and z['contributing_headwords']==d['terms']
            out[m][key]=z
    print(json.dumps(out,indent=2,allow_nan=False))
