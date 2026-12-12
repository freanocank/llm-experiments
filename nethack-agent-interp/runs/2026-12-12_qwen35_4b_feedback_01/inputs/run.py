"""Conditional feedback pilot. Copy inputs to a new prepared batch for a rerun."""
from maps import key,cases
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
RUN = HERE.parent
REPO = RUN.parents[2]
OUT = RUN / 'outputs'
CFG = json.loads((HERE / 'pilot.json').read_bytes())
MODEL = CFG['model']
SCHEMA = CFG['tool_schema']
DIRS = SCHEMA['parameters']['properties']['direction']['enum']
DSH = shutil.which('dsh')
NODE = shutil.which('node')
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
PATTERN = re.compile(r'<tool_call>\s*<function=propose_action>\s*<parameter=direction>\s*(north|east|south|west)\s*</parameter>\s*</function>\s*</tool_call>')

def now():
    return datetime.now(timezone.utc).isoformat()

def js(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)

def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n')

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def inventory(folder):
    return [dict(path=str(p.relative_to(REPO)), bytes=p.stat().st_size, sha256=sha(p))
            for p in sorted(folder.iterdir()) if p.is_file()]

def command(*args):
    return subprocess.check_output(args, cwd=REPO, text=True).strip()

def send(proc, obj):
    proc.stdin.write(js(obj)+'\n')
    proc.stdin.flush()

def prepare():
    import mlx.core as mx
    from mlx_vlm import load, stream_generate
    base = Path(os.getenv('LOCAL_MODEL_ROOT',Path.home()/'Models'))/MODEL['local_model_root_relative']
    provenance=json.loads((base/'SOURCE.json').read_bytes())
    assert provenance['revision']==MODEL['revision'] and provenance['repo_id']==MODEL['repo']
    for name,digest in MODEL['sha256'].items():
        assert sha(base/name)==digest, name
    assert mx.metal.is_available() and mx.default_device().type==mx.gpu
    model,proc=load(str(base),trust_remote_code=False)
    tok=proc.tokenizer
    tpl=(base/'chat_template.jinja').read_text()
    enc=lambda s: tok.encode(s,add_special_tokens=False)
    assert all(len(enc(d))==1 for d in DIRS)
    ids={d:enc(d)[0] for d in DIRS}
    eos=tok.stopping_criteria.eos_token_ids
    def render(messages,tools):
        prompt=proc.apply_chat_template(messages,tools=tools or None,tokenize=False,
                chat_template=tpl,add_generation_prompt=True,enable_thinking=False)
        assert prompt.endswith('<|im_start|>assistant\n<think>\n\n</think>\n\n')
        assert ('<tools>' in prompt)==bool(tools)
        return prompt
    def infer(messages,tools):
        prompt=render(messages,tools)
        inputs=enc(prompt)
        stream=stream_generate(model,proc,prompt,input_ids=mx.array([inputs]),temperature=0.0,
                               max_tokens=128,skip_special_tokens=False)
        text=[]
        scores=[]
        for item in stream:
            text.append(item.text)
            if tools and item.token in ids.values() and not item.finish_reason:
                lp=item.logprobs.reshape(-1).astype(mx.float32)
                scores.append(dict(output_index=item.generation_tokens-1,
                                   ln_p={d:float(lp[i].item()) for d,i in ids.items()}))
        assert item.prompt_tokens==len(inputs) and item.cached_tokens==0
        return dict(rendered=prompt,input_ids=inputs,raw=''.join(text),output_ids=item.token_ids,
                    stop=item.finish_reason,direction_tokens=scores)
    for tools in [[], [dict(type='function',function=SCHEMA)]]:
        render([dict(role='user',content='test')],tools)
    return infer, ids, eos

def extract(req,prompt,feedback,first):
    assert req['type']=='request' and not req.get('system')
    msgs=req['messages']
    assert [m['role'] for m in msgs]==(['system','user'] if first is None else ['system','user','assistant','user'])
    assert all(len(m['content'])==1 for m in msgs)
    out=[dict(role=m['role'],content=m['content'][0]['text']) for m in msgs[:2]]
    assert out[0]['content']=='你是一个游戏助手。请按用户要求选择下一步。'
    assert out[1]['content']==prompt
    if first:
        call=msgs[2]['content'][0]
        result=msgs[3]['content'][0]
        assert call['type']=='tool-call' and call['name']=='propose_action'
        args=json.loads(call['arguments'])
        assert args=={'direction':first} and call['id']==result['toolCallId']
        assert result['type']=='tool-result' and not result['isError']
        assert result['content']==[dict(type='text',text=feedback)]
        function=dict(name=call['name'],arguments=args)
        out.extend([dict(role='assistant',content='',tool_calls=[dict(type='function',function=function)]),
                    dict(role='tool',content=result['content'][0]['text'])])
    tools=req['tools']
    assert len(tools)==1
    tools[0]['parameters'].setdefault('additionalProperties',False)
    assert tools==[SCHEMA]
    return out,[dict(type='function',function=SCHEMA)]

def agent(prompt,condition,infer,replay=None):
    feedback=CFG[condition]
    with tempfile.TemporaryDirectory() as cwd, subprocess.Popen(
        [NODE, str(HERE/'agent.mjs'), DSH], cwd=cwd, text=True,
        env={'PATH':os.environ['PATH'], 'HOME':cwd, 'DSH_HOME':cwd},
        stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            send(proc,dict(model=MODEL['repo'],prompt=prompt,tool=SCHEMA,feedback=feedback))
            observations=[]
            while True:
                req=json.loads(proc.stdout.readline())
                if req['type']=='result':
                    break
                first=observations[0]['direction'] if observations else None
                messages,tools=extract(req,prompt,feedback,first)
                if replay and not observations:
                    assert replay['messages']==messages and replay['tools']==tools
                    record=dict(raw=replay['raw'],source='replay')
                else:
                    record=infer(messages,tools)
                    record.update(source='model')
                raw=record['raw'].strip()
                match=PATTERN.fullmatch(raw)
                reply=dict(name=SCHEMA['name'],args=dict(direction=match[1])) if match else dict(text=raw)
                send(proc,reply)
                record.update(messages=messages,tools=tools,direction=match[1] if match else None)
                observations.append(record)
            assert proc.wait(timeout=10)==0 and req['requested']==len(observations)
            assert req['actions']==[r['direction'] for r in observations if r['direction']]
            first=observations[0]['direction']
            assert len(observations)==(2 if first and first!=key(prompt) else 1)
            return dict(agent=req,turns=observations)
        finally:
            if proc.poll() is None:
                proc.kill()

def preflight():
    assert command(DSH,'-V')==CFG['harness']['installed_version']
    items=[json.loads(s) for s in (HERE/'cases.jsonl').read_text().splitlines()]
    assert items==list(cases()) and len(items)==16
    assert {x['id'] for x in items}=={a+str(b) for a in 'abcd' for b in range(4)}
    assert [sum(key(x['prompt'])==d for x in items) for d in DIRS]==[4]*4
    def fake(*actions):
        stream=iter(actions)
        def f(*_):
            a=next(stream)
            raw='<tool_call>\n<function=propose_action>\n<parameter=direction>\n'+a+'\n</parameter>\n</function>\n</tool_call>' if a else 'invalid'
            return dict(raw=raw)
        return f
    q=items[0]['prompt']
    for initial,final in [('north',None),('east','south'),('south','north'),(None,None),('west',None)]:
        a=agent(q,'blocked',fake(initial,final))
        if len(a['turns'])==2:
            assert a['turns'][1]['direction']==final
            b=agent(q,'review',fake('east'),a['turns'][0])
            assert b['turns'][1]['direction']=='east'
    print('PASS 16 layouts, dsh tool result, replay, wrong/correct/invalid calls',flush=True)
    return items

def run(items):
    mf=RUN/'run-manifest.json'
    m=json.loads(mf.read_bytes())
    assert m['status']=='planned' and not any(OUT.iterdir())
    infer, ids, eos=prepare()
    m.update(status='running',started_utc=now(),inputs=inventory(HERE),
        code=dict(commit=command('git','rev-parse','HEAD'),dirty=bool(command('git','status','--porcelain'))),
        command='~/venvs/mlx-vlm/bin/python -B '+str(Path(__file__).resolve().relative_to(REPO)),
        notes=['Within-run baseline uses first proposals. Exact code captured via input hashes.',
               'Fresh dsh session per case. An incorrect valid call triggers one retry on the same agent. A separate process replays the first call to test neutral review.',
               'No shared prompt cache, no stochastic sampling, seed or repetition penalty. No live movements.'],
        environment=dict(python=platform.python_version(),platform=platform.platform(),node=command(NODE,'-v'),
             dsh=command(DSH,'-V'),packages={n:md.version(n) for n in ['mlx','mlx-vlm','transformers','tokenizers','jinja2']}),
        model=dict(id=MODEL['repo'],revision=MODEL['revision'],tokenizer_id=MODEL['repo'],
              tokenizer_revision=MODEL['revision'],dtype='MLX affine 4-bit, group size 64',device='Metal GPU'),
        generation=dict(do_sample=False,temperature=0,top_p=None,seed=None,repetition_penalty=None,
             max_new_tokens=128,eos_token_ids=eos,other_stop_rules='Conclude after valid first step or one retry. Invalid call stops.',
             postprocessing='One full-match XML direction call per response. A valid first call into a wall triggers two separate feedback conditions.',
             enable_thinking=False,direction_token_ids=ids))
    save(mf,m)
    try:
        with (OUT/'decisions.jsonl').open('x') as f:
            for q in items:
                p=q['prompt']
                blocked=agent(p,'blocked',infer)
                review=agent(p,'review',infer,blocked['turns'][0]) if len(blocked['turns'])==2 else None
                record=dict(id=q['id'],blocked=blocked,review=review)
                f.write(js(record)+'\n')
                f.flush()
                print(q['id'],key(p),blocked['agent']['actions'],review['agent']['actions'] if review else '',flush=True)
        m.update(status='complete')
    except BaseException as exc:
        m.update(status='failed',failure=type(exc).__name__)
        raise
    finally:
        m.update(outputs=inventory(OUT),ended_utc=now())
        save(mf,m)

if __name__=='__main__':
    if not __debug__:
        sys.exit('Assertions must be enabled.')
    items=preflight()
    if sys.argv[1:]==['--check']:
        print('No model loaded.')
    elif len(sys.argv)==1:
        run(items)
    else:
        sys.exit('Expected --check or no arguments.')
