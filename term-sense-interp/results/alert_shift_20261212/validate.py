"""Check every prompt, feature, model record and original decoder boundary. No model inference."""
from prepare import *
import math

def validate(m):
    from transformers import AutoTokenizer
    lock=verify()
    folder=BASE/(m+'_run01')
    src=folder/'records.jsonl'
    receipt=obj(folder/'finished.json')
    cfg=obj(folder/'settings.json')
    assert cfg['model']==list(MODELS[m][:2]) and receipt['sha256']==digest(src)
    assert cfg['lock_sha256']==digest(BASE/'lock.json')
    assert lock['locked_utc'] < cfg['start'] < receipt['end']
    features, rows=prepare(m)
    assert rows==list(read(BASE/(m+'_inputs.jsonl')))
    assert features==list(read(BASE/(m+'_features.jsonl')))
    tok=AutoTokenizer.from_pretrained(snapshot(m),local_files_only=True)
    prompts={(x['id'],x['kind'],x['pack']):x for x in rows}
    records=list(read(src))
    results={(x['id'],x['arm'],x['pack']):x for x in records}
    assert len(results)==len(records)==len(prompts)==receipt['records']==480 and results.keys()==prompts.keys()
    for (i,a,k),r in results.items():
        p=prompts[i,a,k]
        assert r['task']=='word' and r['condition']=='clean' and r['trace'] is None
        assert r['batch']==results[i,('E' if a=='G' else 'G'),k]['batch']
        ids=r['token_ids']
        assert 0<len(ids)<=12
        assert not any(t==tok.eos_token_id or '\n' in tok.decode([t]) for t in ids[:-1])
        stop='eos' if ids[-1]==tok.eos_token_id else 'newline' if '\n' in tok.decode(ids[-1:]) else 'limit'
        assert stop==r['stop'] and (stop!='limit' or len(ids)==12)
        decoded=tok.decode(ids[:-1] if stop=='eos' else ids,clean_up_tokenization_spaces=False)
        assert r['output']==decoded.split('\n')[0].strip()
        assert p['prediction_position']==len(p['ids'])-1 and p['sentence'][0]==p['demos'][1]
        if p['distinct']:
            x,y=r['logits']
            assert math.isfinite(r['margin']) and r['margin']==x-y
        else: assert r['logits'] is None and r['margin'] is None
    return dict(model=m,verified=len(records),distinct=sum(x['distinct'] for x in rows),
                stop_counts=collections.Counter(r['stop'] for r in records),eligible=sum(x['reason']=='eligible' for x in features),
                sha256=receipt['sha256'],lock_sha256=cfg['lock_sha256'],generation_seconds=receipt['seconds'])

if __name__=='__main__':
    for m in sys.argv[1:] or MODELS:
        check=validate(m)
        p=BASE/(m+'_run01')/'checks.json'
        if p.exists(): assert obj(p)==check
        else: put(p,check)
        print(dump(check))
