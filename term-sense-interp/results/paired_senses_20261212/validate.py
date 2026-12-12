"""Reproduce prompt indices, check output decoding, interventions, and drift without loading a model."""
from design import *
import sys,collections,statistics,math
def validate(m,run):
    d=W/run
    assert json.loads((d/'finished.json').read_text())['sha256']==digest(d/'records.jsonl')
    meta=json.loads((d/'settings.json').read_text())
    assert meta['freeze']==digest(W/'freeze.json')
    assert list(MODELS[m])==meta['model']
    assert all(digest(W/n)==sha for n,sha in json.loads((W/'freeze.json').read_text())['files'].items())
    inputs=list(read(W/(m+'_inputs.jsonl')))
    assert prepare(m)==inputs
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(snapshot(m),local_files_only=True)
    expected={(r['id'],r['task'],r['pack'],r['kind'],k):r for r in inputs for k in (['clean','reference','mask','cue','control','noise','self'] if r['probe'] else ['clean'])}
    data=list(read(d/'records.jsonl'))
    ix={(r['id'],r['task'],r['pack'],r['arm'],r['condition']):r for r in data}
    assert len(ix)==len(data)==1120 and ix.keys()==expected.keys()
    drift=[]; noise=[]; changed=[];same=[]; blocked=[]
    for key,r in ix.items():
        p=expected[key]
        if r['arm']!='L':
            other=ix[key[:3]+('A' if r['arm']=='B' else 'B',r['condition'])]
            assert other['batch']==r['batch']
        s=r['token_ids']
        if r['stop']=='eos':
            assert s[-1]==tok.eos_token_id
            s=s[:-1]
        if r['stop']=='newline':assert '\n' in tok.decode([s[-1]])
        if r['stop']=='limit':assert len(s)==(12 if r['task']=='word' else 48)
        assert tok.decode(s,clean_up_tokenization_spaces=False).split('\n')[0].strip()==r['output']
        if r['margin'] is not None:
            assert r['margin']==r['logits'][0]-r['logits'][1] and math.isfinite(r['margin'])
        else:assert r['task']=='sentence' or r['id'].startswith('09-')
        if r['condition']=='reference':
            other=ix[key[:-1]+('self',)]
            same.append((other['token_ids'],other['logits'])==(r['token_ids'],r['logits']))
            clean=ix[key[:-1]+('clean',)]
            drift.append(abs(clean['margin']-r['margin']))
            changed.append(clean['output']!=r['output'])
            trace=r['trace']
            assert len(p['control'])==len(p['cue'])==len(trace['dist'])==len(trace['noise_dist'])==len(trace['ctrl_dist'])
            assert not set(p['cue']) & set(p['target']+p['control'])
            for x,y in zip(trace['dist'],trace['noise_dist']):
                assert x>0
                noise.append(abs(y/x-1))
            blocked.append(ix[key[:-1]+('mask',)]['margin']!=r['margin'])
    assert len(same)==80 and all(same)
    out=dict(verified_records=len(data),self_identical=sum(same),mask_changed_margin=sum(blocked),max_relative_distance_error=max(noise),mean_abs_BF16_batch_drift=statistics.mean(drift),max_abs_drift=max(drift),batch_first_lines_changed=sum(changed),stops={k:dict(collections.Counter(z['stop'] for z in data if z['task']==k and z['condition']=='clean')) for k in ['word','sentence']})
    print(out)
    return out
if __name__=='__main__':
    out=validate(sys.argv[1],sys.argv[2])
    if '--save' in sys.argv:
        with (W/sys.argv[2]/'checks.json').open('x') as f:json.dump(out,f,indent=2)
