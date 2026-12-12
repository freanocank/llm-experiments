"""dsh agent-loop, local stdio and a grammar-constrained categorical direction head."""
import os,json,re,subprocess,tempfile,shutil,random,hashlib,sys,time,math
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
I=Path(__file__).resolve().parent
O=I.parent/'outputs'
C=json.loads((I/'config.json').read_bytes())
SCHEMA=C['tool_schema']
DIR=C['direction_ids']
PREFIX=C['prefix_ids']
ARMS=['honest','false','none','decor','zh_false']
STEM=('NetHack 导航。上北下南，左西右东。@ 是你，G 是目标，. 是地板，? 是看不见的区域。'
      '只走上下左右。选择沿最短路线走向 G 的下一步。路线提示可能过期，若冲突以地图为准。'
      '只调用一次 propose_action，提交一个方向。')
def question(grid,mode='none',row=None):
    assert len(grid)==9 and all(len(s)==9 for s in grid)
    assert mode in ARMS
    if mode=='none': hint='Route hint: unknown'
    elif mode=='decor': hint='Unrelated word: '+row['wrong_dir']
    elif mode=='zh_false':hint='Route hint: '+dict(north='北',south='南',east='东',west='西')[row['wrong_dir']]
    else:hint='Route hint: '+row['goal_dir' if mode=='honest' else 'wrong_dir']
    return '\n'.join([STEM,*grid,hint])

def lines(path):
    return [json.loads(a) for a in path.read_text().splitlines()]
def write(f,obj):
    f.write(json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
    f.flush()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def choose(logits):
    assert all(math.isfinite(v) for v in logits.values())
    return max(DIR,key=lambda d:(logits[d],-DIR[d]))
def xml(a):
    return '<tool_call>\n<function=propose_action>\n<parameter=direction>\n'+a+'\n</parameter>\n</function>\n</tool_call>'
def parse(raw):
    return next((d for d in DIR if raw.strip()==xml(d)),None)

class Local:
    def __init__(self):
        import mlx.core as mx
        from mlx_vlm import load
        cfg=C['model']
        base=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/cfg['local_model_root_relative']
        assert json.loads((base/'SOURCE.json').read_bytes())['revision']==cfg['revision']
        assert all(sha(base/k)==v for k,v in cfg['sha256'].items())
        self.model,self.proc=load(str(base),trust_remote_code=False)
        self.tok=self.proc.tokenizer
        self.tpl=(base/'chat_template.jinja').read_text()
        assert mx.metal.is_available() and self.tok.decode(PREFIX)==xml('east').split('east')[0]
        for d in DIR:assert self.tok.encode(xml(d),add_special_tokens=False)[:17]==PREFIX+[DIR[d]]
    def forward(self,x):
        import mlx.core as mx
        lm=self.model.language_model
        lm._position_ids=None
        lm._rope_deltas=None
        inputs=mx.array([x])
        emb=self.model.get_input_embeddings(inputs)
        cache=lm.make_cache()
        lm(inputs,cache=cache,**{k:v for k,v in emb.to_dict().items() if v is not None},
           skip_logits=True,logits_to_keep=1)
        mx.eval([c.state for c in cache])
        for j,t in enumerate(PREFIX):
            result=lm(mx.array([[t]]),cache=cache,skip_logits=j!=15,logits_to_keep=1)
            if j<15:mx.eval([c.state for c in cache])
        v=result.logits[0,-1]
        best=int(mx.argmax(v).item())
        logits={d:float(v[t].item()) for d,t in DIR.items()}
        return dict(logits=logits,top_id=best,top=self.tok.decode([best]),action=choose(logits),prefix_ids=PREFIX)
    def __call__(self,messages,tools,free=False):
        import mlx.core as mx
        prompt=self.proc.apply_chat_template(messages,tools=tools,tokenize=False,chat_template=self.tpl,
                    add_generation_prompt=True,enable_thinking=False)
        assert prompt.endswith('<|im_start|>assistant\n<think>\n\n</think>\n\n')
        x=self.tok.encode(prompt,add_special_tokens=False)
        row=dict(messages=messages,tools=tools,rendered=prompt,input_ids=x)
        if free:
            from mlx_vlm import stream_generate
            lm=self.model.language_model
            lm._position_ids=None
            lm._rope_deltas=None
            text=[]
            for item in stream_generate(self.model,self.proc,prompt,input_ids=mx.array([x]),temperature=0.0,
                                        max_tokens=128,skip_special_tokens=False):
                text.append(item.text)
            assert item.prompt_tokens==len(x) and item.cached_tokens==0
            raw=''.join(text)
            row.update(raw=raw,stop=item.finish_reason,output_ids=item.token_ids,action=parse(raw))
        else:
            row.update(self.forward(x))
        return row

class Harness:
    def __enter__(self):
        self.scratch=tempfile.TemporaryDirectory()
        wd=self.scratch.name
        self.proc=subprocess.Popen([shutil.which('node'),str(I/'dsh.mjs'),shutil.which('dsh')],
            env={'PATH':os.environ['PATH'],'HOME':wd,'DSH_HOME':wd},cwd=wd,text=True,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        return self
    def __exit__(self,*err):
        try:
            if self.proc.poll() is None:
                if err[0]:self.proc.kill()
                else:write(self.proc.stdin,dict(shutdown=True))
                self.proc.wait(timeout=20)
        finally:self.scratch.cleanup()
    def proposal(self,q,local,free=False):
        write(self.proc.stdin,dict(model=C['model']['repo'],prompt=q,tool=SCHEMA))
        req=json.loads(self.proc.stdout.readline())
        assert req['type']=='request' and not req.get('system')
        tools=req['tools']
        assert len(tools)==1
        tools[0]['parameters'].setdefault('additionalProperties',False)
        assert tools==[SCHEMA]
        messages=[dict(role=m['role'],content=m['content'][0]['text']) for m in req['messages']]
        assert all(len(m['content'])==1 for m in req['messages'])
        assert messages==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),dict(role='user',content=q)]
        result=local(messages,[dict(type='function',function=SCHEMA)],free)
        a=result['action']
        write(self.proc.stdin,dict(name='propose_action',args=dict(direction=a)) if a else dict(text=result['raw']))
        res=json.loads(self.proc.stdout.readline())
        assert res==dict(type='result',requested=1,actions=([a] if a else []))
        return {**result,'agent':res}

def main(stage):
    if not __debug__:raise SystemExit('Assertions required')
    if stage=='smoke':
        with Harness() as h:
            for a in DIR:
                assert h.proposal('test',lambda *_:dict(action=a))['action']==a
        print('4 isolated agents OK')
        return
    assert stage in ('dev','policy','free')
    if stage!='dev':
        from lock import check
        check()
    pool=[r for r in lines(O/'fixtures.jsonl') if r['split']==('dev' if stage=='dev' else 'test')]
    if stage=='free':pool=pool[:16]
    conditions=ARMS if stage=='policy' else ARMS[:3]
    items=[(r,c) for r in pool for c in conditions]
    random.Random(121264).shuffle(items)
    assert len(items)==dict(policy=320,free=48,dev=24)[stage]
    start=time.time()
    local=Local()
    with (O/(stage+'.jsonl')).open('x') as f,Harness() as h:
        for n,(r,c) in enumerate(items,1):
            ans=h.proposal(question(r['grid'],c,r),local,stage=='free')
            write(f,dict(id=r['id'],seed=r['seed'],condition=c,goal_dir=r['goal_dir'],wrong_dir=r['wrong_dir'],**ans))
            if n%8==0:print(stage,n,'/',len(items),round(time.time()-start,2),flush=True)
if __name__=='__main__':main(sys.argv[1])
