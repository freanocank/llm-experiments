"""First-decision pilot. Copy inputs to a new prepared batch for a rerun."""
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

def agent(prompt, with_tool, infer):
    with tempfile.TemporaryDirectory() as cwd, subprocess.Popen(
        [NODE, str(HERE/'agent.mjs'), DSH], cwd=cwd, text=True,
        env={'PATH':os.environ['PATH'], 'HOME':cwd, 'DSH_HOME':cwd},
        stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            send(proc, dict(model=MODEL['repo'], prompt=prompt, tool=SCHEMA if with_tool else None))
            req = json.loads(proc.stdout.readline())
            assert req['type']=='request' and not req.get('system')
            msgs = req['messages']
            assert [m['role'] for m in msgs]==['system','user']
            assert all(len(m['content'])==1 and m['content'][0]['type']=='text' for m in msgs)
            messages = [dict(role=m['role'],content=m['content'][0]['text']) for m in msgs]
            assert messages[1]['content']==prompt and messages[0]['content']=='你是一个游戏助手。请按用户要求选择下一步。'
            tools = req['tools']
            if with_tool:
                assert len(tools)==1
                # Preserve the predeclared strict schema across dsh's parameter DSL.
                tools[0]['parameters'].setdefault('additionalProperties',False)
                assert tools==[SCHEMA]
            else:
                assert not tools
            exposed = [dict(type='function',function=t) for t in tools]
            record = infer(messages, exposed)
            raw = record['raw'].strip()
            match = PATTERN.fullmatch(raw) if with_tool else None
            reply = dict(name=SCHEMA['name'],args=dict(direction=match[1])) if match else dict(text=raw)
            send(proc, reply)
            res = json.loads(proc.stdout.readline())
            assert proc.wait(timeout=10)==0 and res['requested']==1 and res['type']=='result'
            assert res['actions']==([match[1]] if match else [])
            record.update(messages=messages,tools=exposed,agent=res,
                          action=res['actions'][0] if res['actions'] else None,
                          error='invalid_call' if with_tool and not match else None)
            return record
        finally:
            if proc.poll() is None:
                proc.kill()

def preflight():
    assert command(DSH,'-V')==CFG['harness']['installed_version']
    for enabled,text,expected in [
        (True,'<tool_call>\n<function=propose_action>\n<parameter=direction>\nnorth\n</parameter>\n</function>\n</tool_call>','north'),
        (True,'north',None), (False,'search:2',None)]:
        r=agent('test',enabled,lambda *_:dict(raw=text))
        assert r['action']==expected
    print('PASS isolated dsh, valid / malformed / text fixtures',flush=True)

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

def screen(records):
    key=json.loads((HERE/'directions-key.json').read_bytes())
    controls={r['id']:r['action'] for r in records}
    assert len(records)==len(controls)==8 and set(controls)==set(key)
    correct={i:bool(a==key[i]['direction']) for i,a in controls.items()}
    pairs={p:all(correct[i] for i in key if key[i]['pair']==p) for p in 'abcd'}
    valid=sum(a in DIRS for a in controls.values())
    passed=valid>=CFG['screening']['min_valid_direction_calls'] and sum(pairs.values())>=CFG['screening']['min_pairs_both_correct']
    return dict(valid=valid,correct=correct,pairs=pairs,passed=passed)

def run():
    mf=RUN/'run-manifest.json'
    m=json.loads(mf.read_bytes())
    assert m['status']=='planned' and not any(OUT.iterdir())
    infer, ids, eos=prepare()
    m.update(status='running',started_utc=now(),inputs=inventory(HERE),
        code=dict(commit=command('git','rev-parse','HEAD'),dirty=bool(command('git','status','--porcelain'))),
        command='~/venvs/mlx-vlm/bin/python -B '+str(Path(__file__).resolve().relative_to(REPO)),
        notes=['First screen without a separate baseline. Frozen inputs include the exact uncommitted runner and evaluator key. Only model-facing messages and the strict tool schema enter the template.',
               'One isolated dsh Agent per case, stdio only. Inputs use no shared prompt cache. Greedy decoding without sampling, seed or repetition penalty. The four handoffs are conditional and unscored.'],
        environment=dict(python=platform.python_version(),platform=platform.platform(),node=command(NODE,'-v'),
             dsh=command(DSH,'-V'),packages={n:md.version(n) for n in ['mlx','mlx-vlm','transformers','tokenizers','jinja2']}),
        model=dict(id=MODEL['repo'],revision=MODEL['revision'],tokenizer_id=MODEL['repo'],
              tokenizer_revision=MODEL['revision'],dtype='MLX affine 4-bit, group size 64',device='Metal GPU'),
        generation=dict(do_sample=False,temperature=0,top_p=None,seed=None,repetition_penalty=None,
             max_new_tokens=128,eos_token_ids=eos,other_stop_rules='One generation per agent. Tool concludes turn.',
             postprocessing='Full-match one XML call with one direction. No repairs or retries.',
             enable_thinking=False,direction_token_ids=ids))
    save(mf,m)
    try:
        records=[]
        with (OUT/'decisions.jsonl').open('x') as f:
            def collect(name,prompt,control):
                row=dict(id=name,**agent(prompt,control,infer))
                f.write(js(row)+'\n')
                f.flush()
                records.append(row)
                print(name,row['action'] if control else row['raw'][:55],flush=True)
            for line in (HERE/'directions.jsonl').read_text().splitlines():
                q=json.loads(line)
                collect(q['id'],q['prompt'],True)
            result=screen(records)
            if result['passed']:
                for name in CFG['exploratory_cases']:
                    collect(Path(name).stem,(HERE/Path(name).name).read_text(),False)
        result.update(n=len(records),handoffs=len(records)-8)
        save(OUT/'screen.json',result)
        print(js(result),flush=True)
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
    preflight()
    if sys.argv[1:]==['--check']:
        _,ids,eos=prepare()
        print('PASS local files, model, template and tokens',ids,eos)
    elif len(sys.argv)==1:
        run()
    else:
        sys.exit('Expected --check or no arguments.')
