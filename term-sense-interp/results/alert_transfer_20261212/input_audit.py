"""Check overlap, distinguishing prefixes, lengths and candidate list sizes without weights."""
from materials import *
def inspect():
    verify(obj(B/'design_lock.json'))
    cases=list(read(B/'sentences.jsonl'))
    old=list(read(FIRST/'sentences.jsonl'))
    selected=obj(B/'packs.json')
    demos={l for group in selected.values() for l in group}
    english={r['term'] for r in cases}
    chinese={t for c in cases for t in c['G']+c['O']}
    def within(t,s):return re.search(r'\b'+re.escape(t)+r'\b',s,re.I)!=None
    assert len(english)==60 and len(cases)==len({r['source'] for r in cases})==240
    assert not (english & ({v['term'].lower() for v in old}|{v['term'].lower() for v in read(OLD)}))
    assert not {c['source'] for c in cases}&{c['source'] for c in old}
    assert len({s.split('|')[0] for s in demos})==len(demos)==52
    seen={s.split('|')[0] for s in (PILOT/'packs.txt').read_text().splitlines() if '|' in s}
    for v in read(FIRST/'qwen_inputs.jsonl'):
        if v['task']=='word' and v['kind'] in 'AB':seen.update(v['prompt'].splitlines()[1:25:3])
    for line in demos:
        s,t,a=line.split('|')
        assert s not in seen and not any(within(term,s) for term in english)
        assert not any(z in a for z in chinese)
    def cue_overlap(c):
        return [k for k,lines in selected.items() if any(within(c['cue'],l.split('|')[0]) for l in lines)]
    report=dict(targets=len(english),sources=len(cases),unique_demos=len(demos),old_exact_target_overlap=0,
        target_as_old_context=sorted(t for t in english if any(within(t,c['source']) for c in old)),
        target_as_other_context=sorted(t for t in english if any(c['term']!=t and within(t,c['source']) for c in cases)),
        list_slots={s:sum(len(c[s]) for c in cases if c['id'].endswith('1G')) for s in 'GO'},
        cue_overlaps={c['id']:{'cue':c['cue'],'packs':cue_overlap(c)} for c in cases if cue_overlap(c)},models={})
    for m in MODELS:
        raw=list(read(B/(m+'_inputs.jsonl')))
        units={r['id'].split('-')[0]:r['candidates'] for r in raw}
        assert len(raw)==1920 and len(units)==60 and all(r['distinct'] for r in raw)
        assert all(v['prediction_position']==len(v['ids'])-1 for v in raw)
        positions={}
        for v in raw:
            k=v['kind']+str(v['pack'])
            assert v['sentence'][0]==positions.setdefault(k,v['sentence'][0])
        report['models'][m]=dict(unequal_canonical_lengths=sum(len(g)!=len(o) for g,o in units.values()),sentence_start=positions)
    return report
if __name__=='__main__':
    x=inspect()
    p=B/'input_audit.json'
    if p.exists():assert obj(p)==x
    else:put(p,x)
    print(dump(x))
