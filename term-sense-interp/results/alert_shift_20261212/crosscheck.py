"""Recompute eligibility, labels and primary pair credit directly from raw strings (standard library)."""
import collections, csv, itertools, hashlib, json, pathlib
w=pathlib.Path(__file__).resolve().parent
o=w.parent/'paired_senses_20261212'
def items(p):
    return [json.loads(line) for line in p.read_text().splitlines()]
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    return json.loads(p.read_text())
def check(m):
    conditions=items(w/f'{m}_run01'/'records.jsonl')
    by={(r['id'],r['arm'],r['pack']):r for r in conditions}
    assert len(by)==len(conditions)==480
    source={r['id']:r for r in items(o/'sentences.jsonl')}
    cases=collections.defaultdict(list)
    for r in items(o/f'{m}_run01'/'records.jsonl'):
        if r['condition']=='clean' and r['arm'] in ('A','B') and r['task']=='word':
            cases[r['id']].append(r)
    with (w/'outcomes.csv').open() as f: ledger={r['id']:r for r in csv.DictReader(f) if r['model']==m}
    rec=[]
    for i,c in source.items():
        orig=cases[i]
        assert len(orig)==4
        own,other=(0,1) if i.endswith('G') else (1,0)
        correct={s.casefold() for s in c['GO'[own]]}
        opposite={s.casefold() for s in c['GO'[other]]}
        assert correct.isdisjoint(opposite)
        text=orig[0]['output']
        if c['term']=='hand' or not all(x['output']==text for x in orig) or text.casefold() not in correct:
            assert i not in ledger
            continue
        a,b=[sum(x['logits'][other]-x['logits'][own] for x in orig if x['arm']==arm)/2 for arm in 'AB']
        assert [float(ledger[i][k]) for k in ['baseline','updated','erosion']]==[a,b,b-a]
        vals=[]
        for arm in 'GE':
            for k in [1,2]:
                p=arm+str(k)
                ans=by[i,arm,k]['output']
                assert ledger[i][p]==ans
                out=ans.casefold()
                v=int(out in opposite)
                assert int(ledger[i][p+'_opposite'])==v
                assert int(ledger[i][p+'_loss'])==int(out not in correct)
                assert int(ledger[i][p+'_unlisted'])==int(out not in correct|opposite)
                assert int(ledger[i][p+'_change'])==int(text!=ans)
                if arm=='G':vals.append(v)
        rec.append((c['term'],i[-1],sum(vals),(a,b,b-a)))
    assert len(rec)==len(ledger)
    expected=read(w/'estimates.json')[m]['gaming']
    assert expected['events']==sum(x[2] for x in rec)
    assert sorted(set(x[0] for x in rec if x[2]))==expected['affected_nouns']
    def score(cases):
        n=0;credits=[0.0]*3
        for x,y in itertools.combinations(cases,2):
            if x[0]==y[0] or x[1]!=y[1] or x[2]==y[2]:continue
            n+=1
            for i in range(3):
                prod=(x[2]-y[2])*(x[3][i]-y[3][i])
                credits[i]+=1 if prod>0 else .5 if prod==0 else 0
        return n, [v/n if n else None for v in credits]
    pairs,s=score(rec)
    assert pairs==expected['pairs'] and s==[expected['C'][v] for v in ['baseline','updated','erosion']]
    for noun,expected_diff in expected.get('drop_one_noun',{}).items():
        _,r=score([x for x in rec if x[0]!=noun])
        assert (r[0] is None and expected_diff is None) or abs((r[1]-r[0])-expected_diff)<1e-12
    return dict(eligible=len(rec),records=len(by),opposite=expected['events'],pairs=pairs,C=s)
if __name__=='__main__':
    for f in read(w/'lock.json')['files']:
        p=w.parents[2]/f['path']
        assert digest(p)==f['sha256'] and p.stat().st_size==f['bytes']
    for key in ['qwen','yi']:
        print(key,check(key))
