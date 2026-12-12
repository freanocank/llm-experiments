"""Construct paired prompts. No weights or predictions are used here."""
from pathlib import Path
import json, os, re, hashlib
W=Path(__file__).resolve().parent
HUB=Path(os.getenv('LOCAL_MODEL_ROOT',str(Path.home()/'Models')))/'huggingface/hub'
MODELS={'qwen':('Qwen/Qwen2.5-7B','d149729398750b98c0af14eb82c78cfe92750796',10),
        'yi':('01-ai/Yi-1.5-9B','80d5471b1eae28beae33e06eadbd4b48e74d4ce1',17)}
def snapshot(name):
    mid,rev,_=MODELS[name]
    return HUB/('models--'+mid.replace('/','--'))/'snapshots'/rev
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read(p):
    with p.open() as f:
        yield from map(json.loads,f)
def cases():
    old={r['term'].lower() for r in read(W.parents[1]/'data/processed/dataset.jsonl')}
    seen=set()
    for num,line in enumerate((W/'pairs.txt').read_text().splitlines(),1):
        t,g,o,*sentences=line.split('|')
        assert t not in old|seen and len(sentences)==4 and set(g.split(',')).isdisjoint(o.split(',')),t
        seen.add(t)
        for j,s in enumerate(sentences):
            cue=re.findall(r'\[(.+?)\]',s)
            assert len(cue)==1
            sent=s.replace('[','').replace(']','')
            assert len(re.findall(r'\b'+t+r'\b',sent,re.I))==1,(t,sent)
            yield dict(id=f'{num:02d}-{j//2+1}{"GO"[j%2]}',term=t,G=g.split(','),O=o.split(','),
                       source=sent,sense='GO'[j%2],cue=cue[0],offset=s.index('['),probe=num%3==1,translation=num%3==1 and j<2)
    assert len(seen)==30
def demo(s,t,a):
    return s+'\n'+t+'\n翻译成中文是：'+a+'\n'
def packs():
    record=next(r for r in read(W.parent/'support_input_paths_20261016/runs/qwen7b_base_plain/records.jsonl') if r['record_id']=='A__neutral')
    lead,*lines=record['prompt'].split(record['sentence'])[0].splitlines(keepends=True)
    daily=[''.join(lines[j:j+3]) for j in range(0,24,3)]
    assert ''.join(daily)==''.join(lines)
    for k,idx,pair in [(1,list(range(8)),[demo('A priest can heal a wounded ally.','heal','治疗'),demo('This spell costs ten mana.','mana','法力值')]),
                         (2,[5,6,0,3,7,1,4,2],[demo('The knight wore heavy armor.','armor','护甲'),demo('The wizard cast a spell on the giant.','spell','法术')])]:
        a=[daily[j] for j in idx]
        b=a[:]
        at=4 if k==1 else 1
        b[at:at+2]=pair
        yield k,lead,{'A':''.join(a),'B':''.join(b)}
def index_span(off,left,right):
    return [i for i,(a,b) in enumerate(off) if a<right and b>left]
def make(tok,c,k,kind,lead,examples,task):
    sentence=c['source']
    t=c['term']
    assert not re.search(r'\b'+t+r'\b',examples,re.I) and not any(a in examples for a in c['G']+c['O']),(t,k)
    if kind=='L':
        lead='文本领域：电子游戏。\n'+lead
    end='\n'+t+'\n翻译成中文是：'
    if task=='sentence':
        lead='参考以下词语示例，把最后的英文整句翻译成中文，只输出完整译文。\n'
        examples+='请翻译整句。\nThe door closed behind us.\n整句译文：门在我们身后关上了。\n'
        end='\n整句译文：'
    pre=lead+examples
    prompt=pre+sentence+end
    result=tok(prompt,return_offsets_mapping=True,add_special_tokens=False)
    ids,off=result.input_ids,result.offset_mapping
    span=index_span(off,len(pre),len(pre)+len(sentence)+1)
    ex=index_span(off,len(lead),len(pre))
    assert max(ex)<min(span)
    a=len(pre)+c['offset']
    cue=index_span(off,a,a+len(c['cue']))
    target=re.search(r'\b'+t+r'\b',sentence,re.I)
    target=index_span(off,len(pre)+target.start(),len(pre)+target.end())
    pool=[i for i in span if i not in cue+target and re.search(r'[a-zA-Z]',prompt[slice(*off[i])])]
    ctrl=sorted(sorted(pool,key=lambda p:(min(abs(p-j) for j in cue),p))[:len(cue)])
    if c['probe']:
        assert len(ctrl)==len(cue)>0 and not set(cue)&set(target),(t,c['cue'],cue,ctrl)
    candidates=[]
    for key in 'GO':
        ext=tok.encode(prompt+c[key][0],add_special_tokens=False)
        candidates.append(ext[len(ids):] if ext[:len(ids)]==ids else [])
    return dict(id=c['id'],pack=k,task=task,kind=kind,prompt=prompt,ids=ids,demos=[min(ex),max(ex)+1],sentence=[min(span),max(span)+1],
                target=target,cue=cue,control=ctrl,candidates=candidates,
                distinct=bool(all(candidates) and candidates[0][0]!=candidates[1][0]),probe=c['probe'] and k==1 and kind!='L' and task=='word')
def prepare(model):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(snapshot(model),local_files_only=True)
    prompts=[]
    for task in ('word','sentence'):
        for k,lead,ab in packs():
            if task=='sentence' and k==2: continue
            for c in cases():
                if task=='sentence' and not c['translation']:continue
                a,b=[make(tok,c,k,h,lead,ab[h],task) for h in 'AB']
                assert all(a[key]==b[key] for key in ['demos','sentence','target','cue','control','candidates'])
                assert a['ids'][a['sentence'][0]:]==b['ids'][b['sentence'][0]:]
                prompts.extend([a,b])
                if task=='word' and k==1:
                    prompts.append(make(tok,c,k,'L',lead,ab['A'],task))
    assert len(prompts)==640
    print(model,len(prompts),'word lengths',sorted(set(len(r['ids']) for r in prompts if r['task']=='word')),'by arm',[(r['kind'],r['sentence'],r['candidates']) for r in prompts[:3]],'non-distinct',sorted(set(r['id'][:2] for r in prompts if not r['distinct'] and r['task']=='word')))
    return prompts
if __name__=='__main__':
    import sys
    sets={m:prepare(m) for m in MODELS}
    if '--save' in sys.argv:
        for m,prompts in sets.items():
            with (W/(m+'_inputs.jsonl')).open('x') as f:
                for a in prompts:print(dump(a),file=f)
        with (W/'sentences.jsonl').open('x') as f:
            for a in cases():print(dump(a),file=f)
