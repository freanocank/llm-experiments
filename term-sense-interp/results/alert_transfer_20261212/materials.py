"""Assemble 60 new headwords and select length-matched packs without generation."""
import re,json,sys,itertools,hashlib,datetime,subprocess,collections
from pathlib import Path
B=Path(__file__).resolve().parent
ROOT=B.parents[2]
FIRST=B.parent/'paired_senses_20261212'
PILOT=B.parent/'alert_shift_20261212'
OLD=ROOT/'term-sense-interp/data/processed/dataset.jsonl'
sys.path.insert(0,str(FIRST))
from design import make,MODELS,demo,snapshot,dump,read,digest
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def put(p,x):
    with p.open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def lines(p,rs):
    with p.open('x',encoding='utf-8') as f:
        for r in rs:print(dump(r),file=f)
def obj(p):return json.loads(p.read_text())
def info(p):return dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=digest(p))
def verify(lock):
    for x in lock['files']:assert x==info(ROOT/x['path']),x['path']
    return lock
def corpus():
    old={r['term'].lower() for r in read(OLD)}|{r['term'] for r in read(FIRST/'sentences.jsonl')}
    seen=set();res=[]
    for family in ['rpg','play','ui']:
        ls=(B/(family+'.txt')).read_text().splitlines()
        assert len(ls)==20
        for num,l in enumerate(ls,1):
            t,g,o,*ss=l.split('|')
            assert t not in seen|old and len(ss)==4,t
            seen.add(t)
            assert set(g.split(',')).isdisjoint(o.split(',')) and not any(x.strip()!=x or not x for x in (g+','+o).split(',')),t
            for j,s in enumerate(ss):
                cue,=re.findall(r'\[([^]]+)\]',s)
                raw=s.replace('[','').replace(']','')
                assert len(re.findall(r'\b'+t+r'\b',raw,re.I))==1 and not re.search(r'\b'+t+r'\b',cue,re.I),s
                res.append(dict(id=f'{family}{num:02}-{j//2+1}{"GO"[j%2]}',term=t,family=family,sense='GO'[j%2],source=raw,G=g.split(','),O=o.split(','),cue=cue,offset=s.index('['),probe=False))
    assert len({r['source'] for r in res})==240
    return res
def tokenizers():
    from transformers import AutoTokenizer
    return {m:AutoTokenizer.from_pretrained(snapshot(m),local_files_only=True) for m in MODELS}
def select(cases,toks):
    en={x['term'] for x in cases}
    zh={s for r in cases for s in r['G']+r['O']}
    pool={};lengths={}
    for line in (B/'example_pool.txt').read_text().splitlines():
        if line.startswith('['):section=line[1:-1];pool[section]=[];continue
        text,t,a=line.split('|')
        assert re.search(r'\b'+t+r'\b',text)
        if en.intersection(re.findall(r'\b[a-z]+\b',text.lower())) or any(x in a for x in zh):continue
        pool[section].append(line)
        lengths[line]=tuple(len(tok.encode(demo(text,t,a),add_special_tokens=False)) for tok in toks.values())
    def sums(pack):
        return tuple(map(sum,zip(*(lengths[l] for l in pack))))
    def pairing(one,two,n):
        groups={}
        for c in itertools.combinations(two,n):groups.setdefault(sums(c),c)
        for c in itertools.combinations(one,n):
            if sums(c) in groups:return c,groups[sums(c)]
        raise ValueError((len(one),len(two),n))
    packs={}
    for k in ('1','2'):
        daily=pool['base'+k]
        left,right=pairing(daily,pool['probe'+k],2)
        fixed=[line for line in daily if line not in left][:6]
        pos=4 if k=='1' else 1
        for arm,repl in [('A',left),('B',right)]:packs[arm+k]=fixed[:pos]+list(repl)+fixed[pos:]
        g,e=pairing(pool['game'+k],pool['daily'+k],8)
        packs['G'+k]=list(g);packs['E'+k]=list(e)
    assert all(len(p)==8 for p in packs.values())
    assert len({line for pack in packs.values() for line in pack})==52
    return packs
def build(cases,toks,packs):
    lead=next(read(FIRST/'qwen_inputs.jsonl'))['prompt'].splitlines(keepends=True)[0]
    blocks={k:''.join(demo(*s.split('|')) for s in block) for k,block in packs.items()}
    outputs={}
    for m,tok in toks.items():
        rows=[]
        for c in cases:
            suffix=None
            for k in (1,2):
                for arms in ['AB','GE']:
                    a,b=[make(tok,c,k,h,lead,blocks[h+str(k)],'word') for h in arms]
                    for key in ('sentence','target','cue','candidates','demos','distinct'):assert a[key]==b[key],(key,m,k,c['id'])
                    for r in (a,b):
                        ends=r['ids'][r['sentence'][0]:]
                        if suffix is None:suffix=ends
                        assert suffix==ends and all(r['candidates'])
                        assert not set(r['target'])&set(r['cue']) and r['target'] and r['cue']
                        r['prediction_position']=len(r['ids'])-1
                        rows.append(r)
        outputs[m]=rows
    return outputs
def get_design():
    cases=corpus();toks=tokenizers();packs=select(cases,toks)
    out=build(cases,toks,packs)
    return cases,packs,out
if __name__=='__main__':
    cases,packs,out=get_design()
    for m,rs in out.items():
        print(m,len(rs),{r['kind']+str(r['pack']):r['sentence'][0] for r in rs},sorted({r['id'][:-3] for r in rs if not r['distinct']}))
    for k,v in packs.items():print(k,[s.split('|')[1] for s in v])
