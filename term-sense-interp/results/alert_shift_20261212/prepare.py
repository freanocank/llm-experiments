"""Construct locked feature rows and matched new inputs without loading model weights."""
from pathlib import Path
import collections, datetime, hashlib, json, sys, subprocess
BASE = Path(__file__).resolve().parent
ORIG = BASE.parent / 'paired_senses_20261212'
ROOT = BASE.parents[2]
sys.path.insert(0, str(ORIG))
from design import MODELS, demo, make, read, dump, snapshot, digest

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def obj(p):
    return json.loads(p.read_text())
def info(p):
    return dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=digest(p))
def put(p, x):
    with p.open('x', encoding='utf-8') as f:
        f.write(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def lines(p, seq):
    with p.open('x', encoding='utf-8') as f:
        for x in seq:
            print(dump(x),file=f)
def verify():
    lock = obj(BASE/'lock.json')
    for rec in lock['files']:
        if info(ROOT/rec['path'])!=rec: raise ValueError('Mismatch '+rec['path'])
    return lock
def groups():
    lines=(BASE/'packs.txt').read_text().splitlines()
    assert len(lines)==36 and lines[::9]==['G1','E1','G2','E2']
    res={}
    for offset in range(0,len(lines),9):
        block=[line.split('|') for line in lines[offset+1:offset+9]]
        assert all(t in sentence for sentence,t,_ in block)
        res[lines[offset]]=''.join(demo(*r) for r in block)
    return res
def code(c, text):
    return next((s for s in 'GO' if text.strip().casefold() in {v.casefold() for v in c[s]}),'?')
def prepare(model):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(snapshot(model),local_files_only=True)
    d=ORIG/(model+'_run01')
    assert obj(d/'finished.json')['sha256']==digest(d/'records.jsonl')
    assert obj(d/'settings.json')['model']==list(MODELS[model])
    inputs={(r['id'],r['pack'],r['kind']):r for r in read(ORIG/(model+'_inputs.jsonl')) if r['task']=='word'}
    raw={(r['id'],r['pack'],r['arm']):r for r in read(d/'records.jsonl') if r['task']=='word' and r['condition']=='clean'}
    assert len(inputs)==len(raw)==600
    lead=next(iter(inputs.values()))['prompt'].splitlines(keepends=True)[0]
    docs=groups()
    features=[]; tests=[]
    for c in read(ORIG/'sentences.jsonl'):
        i=c['id']; s=c['sense']; j='GO'.index(s)
        keys=[(i,k,a) for k in (1,2) for a in 'AB']
        r=[raw[k] for k in keys]
        canonical=inputs[keys[0]]['candidates']
        assert all(inputs[k]['candidates']==canonical for k in keys)
        texts=[x['output'] for x in r]
        reason=('same_prefix' if not inputs[keys[0]]['distinct'] else 'unstable' if len(set(texts))>1
                else 'not_intended_list' if code(c,texts[0])!=s else 'eligible')
        entry=dict(model=model,id=i,term=c['term'],sense=s,old=texts,reason=reason)
        if reason=='eligible':
            m=[(1-2*j)*x['margin'] for x in r]
            M,P=(m[0]+m[2])/2,(m[1]+m[3])/2
            entry.update(baseline=-M,updated=-P,erosion=M-P,aligned=all(x['token_ids'][0]==canonical[j][0] for x in r))
        features.append(entry)
        for k in (1,2):
            a,b=[make(tok,c,k,h,lead,docs[h+str(k)],'word') for h in 'GE']
            for key in ['sentence','target','cue','candidates','demos','distinct']:
                assert a[key]==b[key],(key,i)
            assert a['candidates']==canonical and a['ids'][a['sentence'][0]:]==b['ids'][b['sentence'][0]:]
            for z in (a,b):
                z['probe']=False
                z['prediction_position']=len(z['ids'])-1
            tests.extend((a,b))
    assert len(tests)==480 and len(features)==120
    return features,tests
def freeze():
    assert not (BASE/'lock.json').exists()
    for n,h in obj(ORIG/'freeze.json')['files'].items():assert digest(ORIG/n)==h
    paths=[BASE/n for n in ['protocol.md','packs.txt','prepare.py','generate.py']]
    paths += [ORIG/n for n in ['freeze.json','design.py','infer.py','sentences.jsonl','protocol.md']]
    for m in MODELS:
        fs,rows=prepare(m)
        print(m,collections.Counter(f['reason'] for f in fs),{(r['pack'],r['sentence'][0]) for r in rows})
        for tag,data in [('features',fs),('inputs',rows)]:
            p=BASE/(m+'_'+tag+'.jsonl');lines(p,data);paths.append(p)
        paths += [ORIG/(m+'_inputs.jsonl')]+[ORIG/(m+'_run01')/n for n in ['settings.json','finished.json','records.jsonl']]
    put(BASE/'lock.json',dict(locked_utc=now(),files=[info(p) for p in paths],
        git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),dirty=True,
        scope='Local plan and fixed predictions on existing sources, before any new model generation.'))
if __name__=='__main__':freeze()
