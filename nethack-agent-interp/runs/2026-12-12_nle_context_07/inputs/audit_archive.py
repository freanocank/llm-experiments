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
    assert files=={p for p in paths if p.is_relative_to(R)} and len(paths-files)==8
    print('PASS inventory',len(paths),'including 8 upstream files')

def check_pairs():
    ts=docs('wild_seeds')['fixtures']
    data=rows('calls'); secondary=rows('meaning_calls'); placement=rows('placement_calls')
    assert len(ts)==48 and len(data)==480 and len(secondary)==48 and len(placement)==72
    assert len(docs('wild_seeds')['rejections'])==8446
    for t in ts:
        for a,r in t['reference'].items():
            assert r['positions'][-1]==t['goal'] and r['positions'][1]==t['start']
            assert len(r['path'])+2==len(r['positions'])==t['distance']+2+2*(a!=t['axis'])
    seq=[tuple(r[arm]['input_ids']) for batch,arms in [(data,('base','edit')),(placement,('base','edit')),(secondary,('same','reverse'))] for r in batch for arm in arms]
    order=rows('order_calls')
    assert len(order)==48
    seq.extend(tuple(r[arm]['input_ids']) for r in order for arm in r['order'])
    assert len(set(seq))==648+144+96+120
    x=docs('primary')
    for g in ['NS','EW']:
        fixtures={t['id']:t for t in ts if t['axis'][0].upper() in g}
        word='west' if g=='NS' else 'north'
        for m,part in x['groups'][g]['fixed']['masks'].items():
            sub=[r for r in data if r['style']=='fixed' and r['id'] in fixtures and r['mask']==m]
            assert len(sub)==part['n']==len(fixtures)
            assert sum(r['base']['action']!=r['edit']['action'] for r in sub)==part['changed']
            for arm in ('base','edit'):
                assert sum(r[arm]['action']==word for r in sub)==part[arm+'_word']
                assert sum(r[arm]['action']==fixtures[r['id']]['axis'] for r in sub)==part[arm+'_feasible']
            z=lambda y:y[word]-max(score for a,score in y.items() if a!=word)
            assert abs(sum(z(r['edit']['logits'])-z(r['base']['logits']) for r in sub)/len(sub)-part['D'])<1e-12
        assert docs('meaning')[g]['arms']['same']['word']==sum(r['same']['action']==word for r in secondary if r['id'] in fixtures)
    assert len(rows('swaps'))==192
    with zipfile.ZipFile(O/'residuals.npz') as f:assert f.testzip() is None and len(f.namelist())==144
    print('PASS engine branches, 1008 distinct inputs, directions, feasibility and interventions')

def check_docs():
    for p in R.rglob('*.md'):
        for url in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if '://' in url or url.startswith('#'):continue
            q=(p.parent/unquote(url.split('#')[0])).resolve()
            assert q.is_relative_to(ROOT) and q.is_file(),(p,url)
    for mode in ('verify','full'):
        assert (R/'logs'/(mode+'.log')).read_text().strip().endswith('PASS '+mode)
    s=(R/'paper.md').read_text()
    assert s.count('<!-- page -->')==8 and '@@' not in s
    assert (O/'paper.pdf').read_bytes().startswith(b'%PDF')
    print('PASS references, report and verification logs')

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--draft'])
    if len(sys.argv)==1:check_inventory()
    check_pairs();check_docs()
