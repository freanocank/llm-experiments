"""Use actual serialized prompts and token sequences for the full order sweep.

In the acquisition log, 'tools' refers to the mutable schema which was reset before
serialization. Keep the original receipts. Verify the unique enum substitution in
both the rendered prompt and token ids relative to the original model input.
"""
import collections,itertools,json,sys
from order04 import DIR,O,TAGS,lines,lock,tasks,plan,path,rep,question
from policy import PREFIX
def audit(tag):
    orig={r['id']:r for r in lines(O/'transfer.jsonl' if tag=='4B' else rep.paths(tag)[0])}
    maps=tasks()
    tokens=DIR if tag=='4B' else rep.TOKENS
    bymap={i:{} for i in maps}
    hist=collections.Counter()
    ties=0
    slices={}
    for (i,order),row in zip(plan(),lines(path(tag)),strict=True):
        old=orig[i]
        assert i==row['id'] and list(order)==row['order'] and row['messages']==old['messages']
        import copy
        requested=copy.deepcopy(old['tools'])
        requested[0]['function']['parameters']['properties']['direction']['enum']=list(order)
        assert row['tools'] in (old['tools'],requested) and question(maps[i]['grid'])==row['messages'][1]['content']
        before='"enum": '+json.dumps(list(DIR))
        after='"enum": '+json.dumps(order)
        assert old['rendered'].count(before)==1 and row['rendered']==old['rendered'].replace(before,after)
        expected=list(old['input_ids'])
        if tag!='4B':
            assert expected[-17:]==rep.PREFIX
            expected=expected[:-17]
        else:assert old['prefix_ids']==row['prefix_ids']==PREFIX
        idx=[j for j,t in enumerate(expected) if t in tokens.values()]
        assert [expected[j] for j in idx]==[tokens[d] for d in DIR]
        for j,d in zip(idx,order,strict=True):expected[j]=tokens[d]
        assert expected==row['input_ids']
        slices[i]=idx
        d=row['action'];z=row['logits']
        assert row['agent']==dict(type='result',requested=1,actions=[d])
        assert d==min(tokens,key=lambda a:(-z[a],tokens[a]))
        bymap[i][order]=d
        hist[order.index(d)+1]+=1
        ties+=list(z.values()).count(z[d])>1
    byorder={}
    for order in itertools.permutations(DIR):
        actions={i:t[order] for i,t in bymap.items()}
        hit=lambda i:actions[i]==maps[i]['optimal']
        byorder[''.join(d[0] for d in order)]=dict(hits=sum(map(hit,maps)),
            both=sum(hit(i) and hit(i[:-1]+'2') for i in maps if i.endswith('0')),
            changes=sum(d!=orig[i]['action'] for i,d in actions.items()),actions=actions)
    changed=sum(v['changes'] for v in byorder.values())
    return dict(default_disagreements=byorder['nesw']['changes'],changed=changed,
        invariant=sum(len(set(t.values()))==1 for t in bymap.values()),ties=ties,
        hits=sum(x['hits'] for x in byorder.values()),both=sum(x['both'] for x in byorder.values()),
        range=[f(x['hits'] for x in byorder.values()) for f in (min,max)],
        position=[hist[i] for i in range(1,5)],token_slots=slices,orders=byorder)
def acquire(tag):
    # For new replications, commit the receipt before restoring the enum.
    from order04 import Local,Native,Harness,SCHEMA,write
    model=Local() if tag=='4B' else Native(tag)
    enum=SCHEMA['parameters']['properties']['direction']['enum']
    assert enum==list(DIR)
    maps=tasks()
    with Harness() as agent,path(tag).open('x') as f:
        for i,order in plan():
            enum[:]=order
            try:
                r=agent.proposal(question(maps[i]['grid']),model)
                write(f,dict(id=i,order=order,**r))
            finally:enum[:]=DIR
if __name__=='__main__':
    if sys.argv[1] in TAGS:
        lock()
        acquire(sys.argv[1])
        sys.exit(0)
    assert sys.argv[1:] in (['create'],['verify'])
    lock()
    data={k:audit(k) for k in TAGS}
    p=O/'order.json'
    if sys.argv[1]=='create':rep.write(p,data)
    assert data==json.loads(p.read_bytes())
    for tag,d in data.items():print(tag,{k:v for k,v in d.items() if k not in ('orders','token_slots')})
