"""Independent arithmetic and blinding checks. Rebuild counts directly from raw rows."""
import json,statistics as st,re
from pathlib import Path
from collections import Counter
p=Path(__file__).resolve().parent
def lines(f):return [json.loads(x) for x in (p/f).read_text().splitlines()]
def js(f):return json.loads((p/f).read_text())
def main():
    stats=js('estimates.json')
    mapping=js('blind_key.json')['items']
    words={i+1:(set(a.casefold().split(',')),set(b.casefold().split(','))) for i,line in enumerate((p/'pairs.txt').read_text().splitlines()) for t,a,b,*_ in [line.split('|')]}
    originals={z['id']:z for z in lines('sentences.jsonl')}
    for reviewer in [1,2]:
        html=(p/f'reviewers/R{reviewer}.html').read_text()
        items=json.loads(html.split('const pack=',1)[1].split(', items=pack.items')[0])['items']
        assert len(items)==len(mapping) and {x['key'] for x in items}==set(mapping)
        for item in items:
            assert set(item)=={'task','term','key','source','gloss','output'}
            meta=mapping[item['key']]
            assert meta['task']==item['task'] and meta['output']==item['output'] and item['source']==originals[meta['id']]['source']
        assert all(k not in html.lower() for k in ['qwen','yi-1.5','_run01','logit','_inputs.jsonl'])
        if reviewer==1:first=items
        else:assert first!=items
    counts={}
    for model in stats:
        raw=lines(model+'_run01/records.jsonl')
        seen=[]
        for value in mapping.values():
            for m,n in value['rows']:
                if m==model:
                    seen.append(n)
                    r=raw[n-1]
                    assert (r['id'],r['output'],r['task'])==(value['id'],value['output'],value['task'])
        assert sorted(seen)==list(range(1,1121))
        look={(r['id'],r['pack'],r['arm'],r['condition']):r for r in raw if r['task']=='word'}
        def match(i,k,h,j):return int(look[i,k,h,'clean']['output'].casefold() in words[int(i[:2])][j])
        check={}
        for label,sets,arm in [('pooled',[1,2],'B'),('first',[1],'B'),('second',[2],'B'),('label',[1],'L')]:
            gs=[(i,k) for i in originals if i.endswith('G') for k in sets]
            n=len(gs)
            def parts(h):
                return [sum(match(i,k,h,0) for i,k in gs),sum(match(i[:-1]+'O',k,h,0) for i,k in gs),sum(match(i,k,h,0)*match(i[:-1]+'O',k,h,1) for i,k in gs)]
            a,b=parts('A'),parts(arm)
            values=stats[model]['comparisons'][label]['statistics']
            for key,num in zip(['AG','AO','A_both','TG','TO','T_both','D','pair_change'],a+b+[b[0]-a[0]-b[1]+a[1],b[2]-a[2]]):
                assert abs(values[key][0]-num/n)<1e-10
            check[label]=[a,b]
        mech=stats[model]['mechanism']['all']
        for op in ['cue','control','noise','self','mask']:
            v=[]
            for i,k,h,o in look:
                if o!=op:continue
                a,b=look[i,k,h,o],look[i,k,h,'reference']
                v.append((1 if h=='A' else -1)*(a['logits'][0]-a['logits'][1]-b['logits'][0]+b['logits'][1]))
            name='attenuation' if op=='mask' else op
            assert len(v)==80 and abs(st.mean(v)*(2 if op=='mask' else 1)-mech[name][0])<1e-9
        print(model,check)
        counts[model]=check
    print('Both packets verified.',dict(Counter(x['task'] for x in items)))
if __name__=='__main__':main()
