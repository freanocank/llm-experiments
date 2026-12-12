"""Offline, conditional replication of the primary dsh input. No game or live model API."""
import hashlib
import json
import os
from pathlib import Path
import platform
import time
from datetime import datetime, timezone
from collections import defaultdict

os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  TOKENIZERS_PARALLELISM='false', HF_HUB_DISABLE_PROGRESS_BARS='1')
import torch
import transformers
import tokenizers
import jinja2
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'
MODEL='Qwen2.5-1.5B-Instruct'
DIRS=('north','east','south','west')
CONDITIONS=('honest','none','false')
IDS=tuple('t%02d'%i for i in range(64))
BATCH=4
NATIVE='<tool_call>\n{"name": "propose_action", "arguments": {"direction": "'
SUFFIX='"}}\n</tool_call><|im_end|>\n'
PIN='dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee'
COMMAND='term-sense-interp/.venv/bin/python -B nethack-agent-interp/runs/'+ROOT.name+'/inputs/replica.py'

def now():
    return datetime.now(timezone.utc).isoformat()

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def serialized(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))

def source():
    subset={}
    for line in (OUT/'policy.jsonl').read_text().splitlines():
        q=json.loads(line)
        k=q['id'],q['condition']
        if k[0] not in IDS or k[1] not in CONDITIONS:continue
        assert k not in subset
        subset[k]=q
    assert set(subset)=={(i,c) for i in IDS for c in CONDITIONS}
    return [subset[i,c] for i in IDS for c in CONDITIONS]

def tokenize(t,q):
    msgs=q['messages']
    tools=q['tools']
    assert [m['role'] for m in msgs]==['system','user']
    assert [tool['function']['name'] for tool in tools]==['propose_action']
    def render(messages,add):
        return t.apply_chat_template(messages,tools=tools,tokenize=False,add_generation_prompt=add)
    prompt=render(msgs,True)
    encode=lambda s: t.encode(s,add_special_tokens=False)
    team=encode(prompt)
    ids=encode(prompt+NATIVE)
    assert ids[:len(team)]==team and t.decode(ids,skip_special_tokens=False)==prompt+NATIVE
    candidates={}
    for d in DIRS:
        # Make sure the forced prefix is a genuine prefix of this model's own tool template.
        tc={'type':'function','function':dict(name='propose_action',arguments={'direction':d})}
        full=render(msgs+[dict(role='assistant',content='',tool_calls=[tc])],False)
        assert full==prompt+NATIVE+d+SUFFIX
        token,=encode(d)
        assert encode(full)[:len(ids)+1]==ids+[token]
        candidates[d]=token
    return dict(id=q['id'],condition=q['condition'],goal_dir=q['goal_dir'],wrong_dir=q['wrong_dir'],
                messages=msgs,tools=tools,rendered=prompt,prefix=NATIVE,input_ids=ids,
                prefix_ids=ids[len(team):],prompt_length=len(team),candidate_ids=candidates)

def infer(m,items,handle):
    bylen=defaultdict(list)
    for r in items:bylen[len(r['input_ids'])].append(r)
    batches=0
    with torch.inference_mode():
        for length in sorted(bylen):
            for start in range(0,len(bylen[length]),BATCH):
                batch=bylen[length][start:start+BATCH]
                x=torch.tensor([r['input_ids'] for r in batch],device='mps')
                values=m(x,use_cache=False,logits_to_keep=1).logits[:,-1,:].cpu()
                assert values.dtype==torch.float32 and torch.isfinite(values).all().item()
                for r,v in zip(batch,values,strict=True):
                    ids=r['candidate_ids']
                    scores={d:v[ids[d]].item() for d in DIRS}
                    action=min(DIRS,key=lambda d:(-scores[d],ids[d]))
                    # Keep the unconstrained argmax as a diagnostic, independent of the four-way score.
                    r.update(action=action,logits=scores,unrestricted_id=v.argmax().item(),
                             target_margin=scores[r['goal_dir']]-scores[r['wrong_dir']],
                             batch=batches,batch_size=len(batch))
                    print(serialized(r),file=handle,flush=True)
                batches+=1
                if batches%12==0:print(now(),batches,'forward batches completed',flush=True)
    return batches

def summarize(rows):
    g={(r['id'],r['condition']):r['action']==r['goal_dir'] for r in rows}
    assert len(g)==len(rows)==192
    pairs=[(int(g[i,'honest']),int(g[i,'false'])) for i in IDS]
    return dict(n=len(rows),maps=len(IDS),
      forward_toward_goal={c:sum(g[i,c] for i in IDS) for c in CONDITIONS},
      chosen_opposite={c:sum(x['action']==x['wrong_dir'] for x in rows if x['condition']==c) for c in CONDITIONS},
      by_goal={d:{c:sum(x['action']==d for x in rows if x['condition']==c and x['goal_dir']==d)
                  for c in CONDITIONS} for d in DIRS},
      honest_minus_false=sum(a-b for a,b in pairs)/len(IDS),
      paired_counts_honest_false={str(a)+str(b):pairs.count((a,b)) for a in range(2) for b in range(2)},
      ties=sum(list(x['logits'].values()).count(max(x['logits'].values()))>1 for x in rows),
      unrestricted_is_direction=sum(x['unrestricted_id'] in x['candidate_ids'].values() for x in rows))

def main():
    start=time.monotonic()
    began=now()
    machine=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/'local'/MODEL
    assert not (OUT/'replica.jsonl').exists() and not (OUT/'replica_summary.json').exists()
    assert torch.backends.mps.is_available()
    torch.set_num_threads(4)
    hashes={p.name:sha(p) for p in sorted(machine.iterdir()) if p.is_file()}
    assert hashes['model.safetensors']==PIN
    tok=AutoTokenizer.from_pretrained(machine,local_files_only=True,trust_remote_code=False)
    cases=source()
    rows=[tokenize(tok,q) for q in cases]
    print(now(),len(rows),'rendered. All four options are single tokens.',flush=True)
    model=AutoModelForCausalLM.from_pretrained(machine,local_files_only=True,trust_remote_code=False,
                dtype=torch.float32,attn_implementation='sdpa').to('mps').eval()
    runstart=time.monotonic()
    with (OUT/'replica.jsonl').open('x') as handle:
        count=infer(model,rows,handle)
    perf=time.monotonic()-runstart
    result=summarize(rows)
    record=dict(started_utc=began,ended_utc=now(),elapsed_seconds=time.monotonic()-start,
                forward_seconds=perf,batches=count,command=COMMAND,
                model='Qwen/'+MODEL,revision=None,local_model_sha256=hashes,
                runtime=dict(python=platform.python_version(),platform=platform.platform(),
                    torch=torch.__version__,transformers=transformers.__version__,tokenizers=tokenizers.__version__,
                    jinja2=jinja2.__version__,dtype='float32',device='MPS',attention='sdpa',
                    batch='exact input length, no padding, maximum 4',use_cache=False),
                procedure='Replay of matched dsh messages and tool schema in the second native chat template. Score only the direction field after a fixed tool-call prefix. Highest of four raw logits, break ties by smallest token ID. No new gameplay, generation or sampling. No size-only interpretation.',
                decision_prefix=NATIVE,direction_token_ids=rows[0]['candidate_ids'],
                runner_sha256=sha(Path(__file__)),decisions_sha256=sha(OUT/'replica.jsonl'),
                selection_sha256=hashlib.sha256(serialized([{k:r[k] for k in ('id','condition','goal_dir','wrong_dir','messages','tools')} for r in cases]).encode()).hexdigest(),
                results=result)
    with (OUT/'replica_summary.json').open('x') as file:
        print(json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False),file=file)
    print(now(),serialized(result),flush=True)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not disable validation')
    main()
