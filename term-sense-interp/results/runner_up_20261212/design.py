"""Deterministic prompts for the fresh study. Old data are used solely for overlap checks."""
from pathlib import Path
import json,random,re,os,collections,hashlib,datetime
B=Path(__file__).resolve().parent
ROOT=B.parents[2]
MODELS={'qwen':('Qwen/Qwen2.5-7B','d149729398750b98c0af14eb82c78cfe92750796'),
        'yi':('01-ai/Yi-1.5-9B','80d5471b1eae28beae33e06eadbd4b48e74d4ce1')}
def snapshot(m):
    name,rev=MODELS[m]
    return Path(os.getenv('LOCAL_MODEL_ROOT',str(Path.home()/'Models')))/'huggingface/hub'/('models--'+name.replace('/','--'))/'snapshots'/rev
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sig(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def obj(p):return json.loads(p.read_bytes())
def read(p):
    with p.open() as f:yield from map(json.loads,f)
def put(p,value):
    with p.open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def emit(f,r):print(json.dumps(r,ensure_ascii=False,separators=(',',':'),allow_nan=False),file=f)
def lock(paths):return dict(utc=now(),files={str(p.relative_to(B)):sig(p) for p in paths})
def verify(*names):
    for name in names:
        for k,h in obj(B/name)['files'].items():assert sig(B/k)==h,k
def sources():
    cases=[]
    for family in ('games','tech','general'):
        for i,line in enumerate((B/(family+'.txt')).read_text().splitlines(),1):
            t,*ss=line.split('|')
            assert len(ss)==4 and t.isalpha() and t.islower()
            for j,s in enumerate(ss,1):
                assert len(re.findall(r'\b'+t+r'\b',s,re.I))==1 and t in s,(t,s)
                cases.append(dict(id=f'{family[:2]}{i:02}-{j}',family=family,term=t,source=s))
    assert len({r['source'] for r in cases})==len(cases)==384 and len({r['term'] for r in cases})==96
    return cases
def overlap(cs):
    prior=[B.parents[1]/'data/processed/dataset.jsonl',B.parent/'paired_senses_20261212/sentences.jsonl',B.parent/'alert_transfer_20261212/sentences.jsonl']
    rep=[]
    for p in prior:
        terms={v['term'].lower() for v in read(p)}
        common=terms&{c['term'] for c in cs}
        assert not common,common
        rep.append(dict(source=str(p.relative_to(ROOT)),sha256=sig(p),previous=len(terms),headword_overlap=sorted(common)))
    return rep
def demo(line):
    s,t,w=line.split('|')
    return s+'\n'+t+'\n翻译成中文是：'+w+'\n'
def tokenizers():
    from transformers import AutoTokenizer
    return {m:AutoTokenizer.from_pretrained(snapshot(m),local_files_only=True) for m in MODELS}
lead='把最后给出的那个词翻译成中文，只输出译文，不要解释。\n'
def select(cs,toks):
    words={c['term'] for c in cs}
    pools={};lens={};rng=random.Random(120096)
    for l in (B/'examples.txt').read_text().splitlines():
        if l.startswith('['):k=l[1:-1];pools[k]=[];continue
        s,t,w=l.split('|')
        if words.intersection(re.findall(r'\b[a-z]+\b',s.lower())):continue
        assert re.search(r'\b'+t+r'\b',s)
        pools[k].append(l)
        lens[l]=[len(tok.encode(lead+demo(l),add_special_tokens=False)) for tok in toks.values()]
    days=pools['daily'];games=pools['game']
    def take(n):
        seen={}
        for _ in range(60000):
            a=rng.sample(days,n);b=rng.sample(games,n)
            def size(v):return tuple(map(sum,zip(*(lens[i] for i in v))))
            seen[size(a)]=a
            if size(b) in seen:
                a=seen[size(b)]
                for t in a:days.remove(t)
                for t in b:games.remove(t)
                return a,b
        raise ValueError([len(days),len(games)])
    packs={}
    for j in '12':
        a,b=take(2)
        fixed=rng.sample(days,4)
        for t in fixed:days.remove(t)
        pos=1 if j=='1' else 3
        packs['A'+j]=fixed[:pos]+a+fixed[pos:]
        packs['B'+j]=fixed[:pos]+b+fixed[pos:]
    for j in '123':packs['E'+j],packs['G'+j]=take(6)
    assert len(set(sum(packs.values(),[])))==52
    return packs
def build():
    cs=sources();toks=tokenizers();packs=select(cs,toks);out={}
    for m,tok in toks.items():
        rec={}
        for k,lines in packs.items():
            head=lead+''.join(map(demo,lines))
            base=tok.encode(head,add_special_tokens=False)
            items={}
            for c in cs:
                t,s=c['term'],c['source']
                tail=s+'\n'+t+'\n翻译成中文是：'
                res=tok(head+tail,add_special_tokens=False,return_offsets_mapping=True)
                ids=res.input_ids
                assert ids[:len(base)]==base
                a=len(head)+re.search(r'\b'+t+r'\b',s).start()
                target=[i for i,(u,v) in enumerate(res.offset_mapping) if v>a and u<a+len(t)]
                assert target and min(target)>=len(base)
                items[c['id']]=dict(suffix=ids[len(base):],target=target,last=len(ids)-1)
            rec[k]=dict(prefix=base,items=items)
        for a,b in [('A1','B1'),('A2','B2'),('E1','G1'),('E2','G2'),('E3','G3')]:
            assert len(rec[a]['prefix'])==len(rec[b]['prefix']) and rec[a]['items']==rec[b]['items']
        for c in cs:assert len({tuple(z['items'][c['id']]['suffix']) for z in rec.values()})==1
        out[m]=rec
    return cs,packs,out
if __name__=='__main__':
    cs=sources();print(overlap(cs))
    cs,packs,out=build()
    for k,ls in packs.items():print(k,[v.split('|')[1] for v in ls],[len(out[m][k]['prefix']) for m in MODELS])
