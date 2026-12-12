"""Independent checks of the key paired results from saved actions, without inference."""
import json, hashlib, re, zipfile, sys
from collections import Counter,defaultdict
from pathlib import Path
from urllib.parse import unquote

R=Path(__file__).resolve().parents[1]
ROOT=R.parents[2]
O=R/'outputs'
def read(p):return json.loads(p.read_bytes())
def docs(name):return read(O/(name+'.json'))
def rows(name):return [json.loads(x) for x in (O/(name+'.jsonl')).read_text().splitlines()]
def check_inventory():
    m=read(R/'run-manifest.json')
    assert m['run_id']==R.name and m['status']=='complete' and m['validation_status']=='passed'
    paths=set()
    for r in m['inputs']+m['outputs']:
        p=(ROOT/r['path']).resolve()
        assert p not in paths and p.is_relative_to(ROOT) and p.stat().st_size==r['bytes'],p
        paths.add(p)
        with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==r['sha256'],p
    files={p for p in R.rglob('*') if p.is_file() and not p.name.startswith('.') and '__pycache__' not in p.parts and p.name!='run-manifest.json'}
    assert files=={p for p in paths if p.is_relative_to(R)} and len(paths-files)==10
    print('PASS inventory',len(paths),'including 10 upstream files')

def check_primary():
    ts=docs('wild_seeds')['fixtures']
    trials=rows('decisions')
    assert len(ts)==len(trials)==96
    terrain=defaultdict(list)
    ids=set()
    for t,z in zip(ts,trials,strict=True):
        assert t['id']==z['id']
        view=z['answers']['tight']['messages'][1]['content'].splitlines()[5:14]
        assert len(view)==9 and all(len(s.split())==9 for s in view)
        terrain[tuple(row.replace('G','.') for row in view)].append(t['id'])
        for a,r in z['answers'].items():
            ids.add(tuple(r['input_ids']))
            assert r['agent']['actions']==[r['action']]
        for a,ref in t['reference'].items():
            assert ref['positions'][-1]==t['goal']
            assert len(ref['positions'])==len(ref['path'])+2==2+t['distance']+2*int(a!=t['axis'])
            assert ref['positions'][1]==t['start']
    assert len(ids)==496 and len(terrain)==95
    assert [v for v in terrain.values() if len(v)>1]==[['b45','b72']]
    for omit in (None,'b45','b72'):
        c=Counter()
        for t,z in zip(ts,trials,strict=True):
            if t['id']==omit:continue
            a={k:v['action'] for k,v in z['answers'].items()}
            x=t['axis']
            old=lambda mode:a[mode]==x
            assert old('tight')==old('slack')==old('hidden')==old('plain_tight')==old('plain_slack')==(x in ('east','west'))
            c['numeric']+=old('tight') and not old('slack')
            c['oracle']+=old('oracle_tight') and not old('oracle_slack')
            c['changed']+=a['tight']!=a['slack']
        assert (c['numeric'],c['oracle'])==(0,2)
        if omit is None:assert c['changed']==2
    assert all(x['holm']==1 for x in docs('primary')['tests'].values())
    print('PASS first decisions, observed grid deduplication, omit-one checks')

def check_aux():
    for a,start in [('axes_calls',64),('orthogonal_calls',32)]:
        west=Counter()
        for t,d,r in zip(docs('wild_seeds')['fixtures'][start:start+32],rows('decisions')[start:start+32],rows(a),strict=True):
            assert t['id']==d['id']==r['id']
            if t['axis'] not in ('north','south'):continue
            u=d['answers']['tight']
            v=r['answers']['x'] if a=='axes_calls' else r['answer']
            assert u['messages'][1]['content'].replace('向东 x 增加','向西 x 增加')==v['messages'][1]['content']
            assert sum(i!=j for i,j in zip(u['input_ids'],v['input_ids'],strict=True))==1
            west[u['action']=='west',v['action']=='west']+=1
        assert west=={(False,True):16}
    ortho=docs('orthogonal')['arms']['west']
    assert [ortho[k]['after'] for k in ('base_24','edit_24')]==[11,4]
    for stem,n in [('swap',576),('orthogonal',192)]:
        with zipfile.ZipFile(O/(stem+'_vectors.npz')) as source:
            assert len(set(source.namelist()))==n and source.testzip() is None
    for name,beg in [('replica_7b',0),('holdout_7b',32)]:
        r=rows(name)
        choices={(z['id'],z['condition']):z['action'] for z in r}
        assert len(choices)==len(r)==128
        for prefix,expected in [('',0),('oracle_',18)]:
            ans=Counter()
            for t in docs('wild_seeds')['fixtures'][beg:beg+32]:
                x=t['axis']
                ans[x]+=choices[t['id'],prefix+'tight']==x!=choices[t['id'],prefix+'slack']
            assert sum(ans.values())==expected
            if prefix:assert [ans[a] for a in ['north','east','south','west']]==[0,6,4,8]
    f=rows('follow_routes'); b=rows('bridge_routes')
    assert len(f)==256 and len(b)==128
    assert [sum(len(q['actions']) for q in group) for group in [f,b]]==[944,384]
    k=lambda q:(q['id'],q['level'],q['actions'][0])
    assert len(set(map(k,f)))==81 and len(set(map(k,b)) & set(map(k,f)))==41
    assert sum(q['end']=='goal' for q in b)==16
    print('PASS coordinate edits, swaps, 7B replication and native continuations')

def check_docs():
    for p in R.rglob('*.md'):
        for url in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if '://' in url or url.startswith('#'):continue
            q=(p.parent/unquote(url.split('#')[0])).resolve()
            assert q.is_relative_to(ROOT) and q.is_file(),(p,url)
    for mode in ('verify','full'):
        assert (R/'logs'/(mode+'.log')).read_text().strip().endswith('PASS '+mode)
    s=(R/'paper.md').read_text()
    assert s.count('<!-- page -->')==17 and '@@' not in s
    assert (O/'paper.pdf').read_bytes().startswith(b'%PDF')
    print('PASS references, report and verification logs')

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--draft'])
    if len(sys.argv)==1:check_inventory()
    check_primary();check_aux();check_docs()
