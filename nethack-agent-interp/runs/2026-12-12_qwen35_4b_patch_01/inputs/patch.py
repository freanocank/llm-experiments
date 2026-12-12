"""Replay one emitted direction token with a one-site intervention, without sampling."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib, importlib.metadata as md, json, os, platform, subprocess, sys
from pathlib import Path

os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parents[2]
OLD = RUN.parent / '2026-12-12_qwen35_4b_mirror_01'
MF = RUN / 'run-manifest.json'
LAYERS = (8, 16, 24, 28, 32)
SITES = (10, 16)
FILES = [OLD/p for p in ('run-manifest.json','inputs/pilot.json','inputs/directions-key.json','outputs/decisions.jsonl')]

def now():
    return datetime.now(timezone.utc).isoformat()

def save(path, x):
    path.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def read(path):
    return json.loads(path.read_bytes())

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def info(p):
    return dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=digest(p))

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()

def start():
    m=read(MF)
    assert m['status']=='planned' and not any((RUN/'outputs').iterdir())
    old=read(FILES[0])
    for f in FILES[1:]:
        assert info(f) in old['inputs']+old['outputs']
    m.update(status='running',started_utc=now(),baseline_run_id=OLD.name,
        changes_from_baseline=['Frozen input IDs and teacher-forced 16-token prefixes, one residual-stream patch, next-token readout only.'],
        code=dict(commit=git('rev-parse','HEAD'),dirty=bool(git('status','--porcelain'))),
        environment=dict(platform=platform.platform(),python=platform.python_version(),
          packages={k:md.version(k) for k in ['mlx','mlx-vlm','transformers','tokenizers']}),
        model=old['model'],generation=dict(do_sample=False,temperature=None,top_p=None,
          seed=None,repetition_penalty=None,max_new_tokens=1,eos_token_ids=None,
          direction_token_ids=old['generation']['direction_token_ids'],
          other_stop_rules='Read one next-token distribution after the 16th forced output token.',
          postprocessing='Argmax over the entire vocabulary. All four raw direction logits and model precision log probabilities are retained.'),
        command='~/venvs/mlx-vlm/bin/python -B '+str(Path(__file__).resolve().relative_to(ROOT)),
        inputs=[info(f) for f in FILES+sorted((RUN/'inputs').glob('*')) if f.is_file()],
        notes=['All sites and interventions fixed in inputs/protocol.md. No sampling or free generation, so sampling and EOS settings are inapplicable.',
               'Working tree contains uncommitted files. Exact code and source files identified by hashes. No game or Agent invoked.'])
    save(MF,m)
    return m

def experiment(m):
    import mlx.core as mx
    from mlx_vlm import load
    cfg=read(FILES[1])['model']
    directory=Path(os.getenv('LOCAL_MODEL_ROOT',Path.home()/'Models'))/cfg['local_model_root_relative']
    assert read(directory/'SOURCE.json')['revision']==cfg['revision']==m['model']['revision']
    for f,h in cfg['sha256'].items():
        assert digest(directory/f)==h
    assert mx.metal.is_available() and mx.default_device().type==mx.gpu
    model,processor=load(str(directory),trust_remote_code=False)
    lm=model.language_model
    tok=processor.tokenizer
    keys=read(FILES[2])
    rows={r['id']:r for r in map(json.loads,FILES[3].read_text().splitlines())}
    assert set(keys)==set(rows) and len(rows)==8
    ids=m['generation']['direction_token_ids']
    prefix=rows['s01']['output_ids'][:16]
    assert all(row['output_ids'][:16]==prefix for row in rows.values())
    assert all(tok.decode([prefix[i-1]])=='\n' for i in SITES)
    layers=lm.model.layers
    assert len(layers)==32
    layer_no={id(layer):i for i,layer in enumerate(layers,1)}
    klass=type(layers[0])
    assert all(type(layer) is klass for layer in layers)
    original=klass.__call__
    captures={}
    intervention=None
    current=None
    pos=0
    hits=0
    def name(case,position,depth):
        return f'{case}_o{position}_L{depth}'
    def hook(layer,*args,**kwargs):
        nonlocal hits
        h=original(layer,*args,**kwargs)
        depth=layer_no[id(layer)]
        if pos in SITES and depth in LAYERS:
            assert h.shape[0:2]==(1,1)
            if intervention is None:
                k=name(current,pos,depth)
                assert k not in captures
                captures[k]=h
            elif (pos,depth)==intervention[:2]:
                hits+=1
                donor=captures[name(intervention[2],pos,depth)]
                assert h.shape==donor.shape and h.dtype==donor.dtype
                return donor
        return h

    def prefill(row):
        nonlocal pos
        pos=0
        lm._position_ids=None
        lm._rope_deltas=None
        x=mx.array([row['input_ids']])
        emb=model.get_input_embeddings(x)
        cache=lm.make_cache()
        lm(x,cache=cache,**{k:v for k,v in emb.to_dict().items() if v is not None},
           skip_logits=True,logits_to_keep=1)
        mx.eval([c.state for c in cache])
        return cache

    def replay(cache,start):
        nonlocal pos,hits
        hits=0
        for pos in range(start,17):
            res=lm(mx.array([[prefix[pos-1]]]),cache=cache,skip_logits=(pos!=16),logits_to_keep=1)
            if pos<16:
                mx.eval([c.state for c in cache])
        assert hits==int(intervention is not None)
        logits=res.logits[0,-1]
        lp=logits-mx.logsumexp(logits,axis=-1,keepdims=True)
        top=int(mx.argmax(logits).item())
        return dict(top_id=top,top=tok.decode([top]),hits=hits,
                    logits={d:float(logits[i].item()) for d,i in ids.items()},
                    ln_p={d:float(lp[i].item()) for d,i in ids.items()})

    def emit(f,case,cond,source,site,depth,result):
        obj=dict(case=case,condition=cond,source=source,position=site,layer=depth,**result)
        f.write(json.dumps(obj,ensure_ascii=False,allow_nan=False)+'\n')
        f.flush()

    klass.__call__=hook
    try:
        with (RUN/'outputs/records.jsonl').open('x') as f:
            for current,row in rows.items():
                saved={}
                intervention=None
                result=replay(prefill(row),1)
                emit(f,current,'base',None,None,None,result)
                print('baseline',current,result['top'],result['ln_p'],flush=True)
            assert len(captures)==80
            mx.eval(list(captures.values()))
            mx.save_safetensors(str(RUN/'outputs/vectors.safetensors'),captures)
            save(RUN/'outputs/vector-index.json',{k:dict(shape=list(v.shape),dtype=str(v.dtype),
                norm=float(mx.linalg.norm(v.astype(mx.float32)).item())) for k,v in captures.items()})
            for current,row in rows.items():
                saved={}
                # Reconstruct the recipient's original caches up to O9 and O15.
                intervention=(0,0,current)
                cache=prefill(row)
                for pos in range(1,16):
                    lm(mx.array([[prefix[pos-1]]]),cache=cache,skip_logits=True,logits_to_keep=1)
                    if pos in (9,15):
                        mx.eval([c.state for c in cache])
                        saved[pos+1]=deepcopy(cache)
                mirror,=[i for i in keys if i!=current and keys[i]['pair']==keys[current]['pair']]
                same,=[i for i in keys if i!=current and keys[i]['direction']==keys[current]['direction']]
                for depth in LAYERS:
                    for cond,site,src in [('self',16,current),('mirror',16,mirror),('earlier',10,mirror),('same',16,same)]:
                        intervention=(site,depth,src)
                        result=replay(deepcopy(saved[site]),site)
                        emit(f,current,cond,src,site,depth,result)
                print('patched',current,flush=True)
    finally:
        klass.__call__=original

if __name__=='__main__':
    if not __debug__:sys.exit('Assertions required')
    m=start()
    try:
        experiment(m)
        m['status']='complete'
    except BaseException as exc:
        m.update(status='failed',failure=type(exc).__name__+': '+str(exc).replace(str(Path.home()),'$HOME')[:260])
        raise
    finally:
        m.update(ended_utc=now(),outputs=[info(p) for p in sorted((RUN/'outputs').glob('*'))])
        save(MF,m)
