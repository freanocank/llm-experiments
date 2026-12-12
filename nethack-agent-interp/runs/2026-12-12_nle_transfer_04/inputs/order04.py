"""Enumerate all 24 tool argument orders on eight matched center trials.
Exploratory. Uses families 08-11, disjoint from the initial reverse/free subsample.
"""
from policy import C,DIR,I,O,lines,write,SCHEMA,Harness,Local
from free04 import Native,TAGS
from transfer import sha
from maps import question
import datetime,sys,json,random,itertools,time,collections,copy
import replica04 as rep
def lock(create=False):
    files={p.name:sha(p) for p in [I/'order04.py',I/'free04.py',I/'policy.py',I/'dsh.mjs',I/'config.json',I/'replica04.py',I.parent/'free-lock.json',O/'interface.json',O/'layouts.jsonl']}
    p=I.parent/'order-lock.json'
    if create:
        with p.open('x') as f:json.dump(dict(files=files,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
           plan='8 center maps c08-c11 variants 0 and 2, disjoint from free generation. Full 24 enum permutations at fixed prompt and forced tool prefix. Count invariant maps, change vs default, success by order and paired route response, position of chosen enum. Repeats never treated as independent maps.'),f,indent=2)
    assert json.loads(p.read_bytes())['files']==files
def tasks():
    return {r['id']:r for r in lines(O/'layouts.jsonl') if 8<=int(r['family'][1:])<12 and r['condition']=='center' and r['variant'] in (0,2)}
def plan():
    a=list(itertools.product(tasks(),itertools.permutations(DIR)))
    random.Random(181244).shuffle(a)
    assert len(a)==192
    return a
def path(tag):return O/('order_'+tag.replace('.','p').lower()+'.jsonl')
def run(tag):
    start=time.monotonic()
    model=Local() if tag=='4B' else Native(tag)
    enum=SCHEMA['parameters']['properties']['direction']['enum']
    assert enum==list(DIR)
    maps=tasks()
    with Harness() as agent,path(tag).open('x') as f:
        for j,(i,order) in enumerate(plan(),1):
            enum[:]=order
            try:r=agent.proposal(question(maps[i]['grid']),model)
            finally:enum[:]=DIR
            write(f,dict(id=i,order=order,**r))
            if j%16==0:print(tag,j,round(time.monotonic()-start,2),flush=True)
def summarize(tag):
    orig={r['id']:r for r in lines(O/'transfer.jsonl' if tag=='4B' else rep.paths(tag)[0])}
    maps=tasks()
    tokens=DIR if tag=='4B' else rep.TOKENS
    bymap={i:{} for i in maps}
    hist=collections.Counter()
    ties=collections.Counter()
    lengths=set()
    for (i,order),row in zip(plan(),lines(path(tag)),strict=True):
        assert i==row['id'] and list(order)==row['order'] and row['messages']==orig[i]['messages']
        tools=copy.deepcopy(orig[i]['tools'])
        tools[0]['function']['parameters']['properties']['direction']['enum']=list(order)
        assert tools==row['tools'] and question(maps[i]['grid'])==row['messages'][1]['content']
        d=row['action']; z=row['logits']
        assert row['agent']==dict(type='result',requested=1,actions=[d])
        assert d==min(tokens,key=lambda a:(-z[a],tokens[a]))
        bymap[i][order]=d
        hist[order.index(d)+1]+=1
        ties[(list(z.values()).count(z[d])>1)]+=1
        lengths.add(len(row['input_ids']))
    byorder={}
    for order in itertools.permutations(DIR):
        actions={i:t[order] for i,t in bymap.items()}
        hit=lambda i:actions[i]==maps[i]['optimal']
        byorder[''.join(d[0] for d in order)]=dict(hits=sum(map(hit,maps)),
            both=sum(hit(i) and hit(i[:-1]+'2') for i in maps if i.endswith('0')),
            changes=sum(d!=orig[i]['action'] for i,d in actions.items()),actions=actions)
    changed=sum(v['changes'] for v in byorder.values())
    return dict(default_disagreements=byorder['nesw']['changes'],changed=changed,
        invariant=sum(len(set(t.values()))==1 for t in bymap.values()),ties=ties[True],
        hits=sum(x['hits'] for x in byorder.values()),both=sum(x['both'] for x in byorder.values()),
        range=[f(x['hits'] for x in byorder.values()) for f in (min,max)],
        position=[hist[i] for i in range(1,5)],lengths=sorted(lengths),orders=byorder)
if __name__=='__main__':
    mode=sys.argv[1];lock(mode=='freeze')
    if mode in TAGS:run(mode)
    elif mode!='freeze':
        assert mode in ('create','verify')
        data={k:summarize(k) for k in TAGS}
        p=O/'order.json'
        if mode=='create':rep.write(p,data)
        assert data==json.loads(p.read_bytes())
        for tag,d in data.items():print(tag,{k:v for k,v in d.items() if k!='orders'})
