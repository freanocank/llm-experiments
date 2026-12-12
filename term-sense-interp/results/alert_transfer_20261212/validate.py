"""Integrity and decoding audit. Rebuild inputs and scores without calling any model."""
from forecast import *
def audit(m,stage,rows,tok):
    d=B/f'{m}_{stage}_run01'
    cfg=obj(d/'settings.json');end=obj(d/'finished.json')
    assert cfg['model']==list(MODELS[m][:2]) and cfg['stage']==stage
    assert cfg['eos']==tok.eos_token_id and cfg['design_sha256']==digest(B/'design_lock.json')
    assert obj(B/'design_lock.json')['utc']<cfg['start']<end['end']
    if stage=='test':
        assert cfg['prediction_sha256']==digest(B/'prediction_lock.json')
        assert obj(B/'prediction_lock.json')['utc']<cfg['start']
    elif (B/'prediction_lock.json').exists():assert end['end']<obj(B/'prediction_lock.json')['utc']
    assert end['sha256']==digest(d/'records.jsonl')
    arms='AB' if stage=='early' else 'GE'
    inputs={(r['id'],r['kind']+str(r['pack'])):r for r in rows if r['kind'] in arms}
    raw=list(read(d/'records.jsonl'))
    observed={(r['id'],r['arm']):r for r in raw}
    assert inputs.keys()==observed.keys() and len(inputs)==len(raw)==end['records']==960
    counts=collections.Counter(r['batch'] for r in raw)
    assert set(counts)==set(range(len(counts)))
    ties=0;checked=0
    for (i,k),r in observed.items():
        p=inputs[i,k]
        assert r['batch_size']==counts[r['batch']]<=16
        paired=observed[i,arms[1-arms.index(k[0])]+k[1]]
        assert r['batch']==paired['batch']
        assert p['prediction_position']==len(p['ids'])-1
        ids=r['token_ids']
        assert 1<=len(ids)<=12 and all(t!=tok.eos_token_id and '\n' not in tok.decode([t]) for t in ids[:-1])
        stop='eos' if ids[-1]==tok.eos_token_id else 'newline' if '\n' in tok.decode([ids[-1]]) else 'limit'
        assert r['stop']==stop and (stop!='limit' or len(ids)==12)
        assert tok.decode(ids[:-1] if stop=='eos' else ids,clean_up_tokenization_spaces=False).split('\n')[0].strip()==r['output']
        u,v=r['top_logits']
        assert len(set(r['top_ids']))==2 and all(math.isfinite(x) for x in [u,v]+r['logits'])
        assert u>=v and u>=max(r['logits'])
        if u==v:ties+=1
        else:assert r['top_ids'][0]==ids[0]
        assert r['logits'][0]-r['logits'][1]==r['margin']
        for c,val in zip(p['candidates'],r['logits']):
            if c[0] in r['top_ids']:assert r['top_logits'][r['top_ids'].index(c[0])]==val
            else:assert val<=v
        if stage=='early':
            pair=r['candidate_logprobs']
            assert len(pair)==2 and all(len(q)==len(c) and all(math.isfinite(x) and x<=0 for x in q) for q,c in zip(pair,p['candidates']))
            assert abs(pair[0][0]-pair[1][0]-r['margin'])<1e-4
            checked+=sum(map(len,pair))
        else:assert r['candidate_logprobs'] is None
    return dict(model=m,stage=stage,records=len(raw),batches=len(counts),ties=ties,candidate_tokens=checked,
                stop=collections.Counter(r['stop'] for r in raw),records_sha256=end['sha256'])
def validate():
    verify(obj(B/'design_lock.json'));verify(obj(B/'prediction_lock.json'))
    cases,packs,inputs=get_design()
    assert cases==list(read(B/'sentences.jsonl')) and packs==obj(B/'packs.json')
    toks=tokenizers()
    fits=fit()
    assert fits==obj(B/'coefficients.json')
    predictions=[r for m in MODELS for r in predict(m,fits)]
    assert predictions==list(read(B/'predictions.jsonl')) and len(predictions)==480
    result={}
    for m,rows in inputs.items():
        assert rows==list(read(B/(m+'_inputs.jsonl')))
        for stage in ('early','test'):
            rec=audit(m,stage,rows,toks[m])
            print(dump(rec))
            result[m+'_'+stage]=rec
    path=B/'checks.json'
    if path.exists():assert obj(path)==result
    else:put(path,result)
if __name__=='__main__':validate()
