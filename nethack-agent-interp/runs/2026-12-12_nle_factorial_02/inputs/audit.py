"""Validate the experiment from raw tool requests through observed trajectories."""
import argparse,csv,sys,json,math,hashlib
from pathlib import Path
from itertools import product
from lock import check,extra,digest,R
from policy import O,I,C,PREFIX,DIR,choose,parse,SCHEMA,sha
from study import trials,tokenize,D,OPP,commands,maps,fit,stepgrid
from stats import index,read,IDS,GOALS,ARMS,sign,holm

def receipt():
    r=json.loads((R/'run-manifest.json').read_text())
    if r['status']!='complete':return
    for d in r['inputs']+r['outputs']:
        p=R.parents[2]/d['path']
        assert p.stat().st_size==d['bytes'] and digest(p)==d['sha256'],p
    print('PASS manifest,',len(r['inputs'])+len(r['outputs']),'file receipts')
def prompt_check(stage,token=None,template=None):
    rows=read(stage)
    expected=trials(stage)
    assert len(expected)==len(rows) and len({tuple(m.values()) for m,q in expected})==len(rows)
    for (meta,q),row in zip(expected,rows,strict=True):
        assert all(row[k]==v for k,v in meta.items())
        assert row['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),dict(role='user',content=q)]
        assert row['rendered'].split('<|im_start|>user\n')[1].split('<|im_end|>')[0]==q
        assert row['tools']==[dict(type='function',function=SCHEMA)]
        if token:
            assert token.apply_chat_template(row['messages'],tools=row['tools'],tokenize=False,chat_template=template,
                                            add_generation_prompt=True,enable_thinking=False)==row['rendered']
            assert token.encode(row['rendered'],add_special_tokens=False)==row['input_ids']
        a=row['action']
        if stage=='free':
            assert parse(row['raw'])==a
            if token:
                stop=row['stop']=='stop'
                assert token.decode(row['output_ids'][:-1] if stop else row['output_ids'],skip_special_tokens=False)==row['raw']
        else:
            assert row['prefix_ids']==PREFIX and set(row['logits'])==set(DIR)
            assert a==choose(row['logits'])
            if token:assert token.decode([row['top_id']])==row['top']
        assert row['agent']==dict(type='result',requested=1,actions=[a] if a else [])
    print('PASS',stage,len(rows),'agent calls. Local tokenizer',bool(token))
def token_checks():
    n=index(read('neutral'))
    h=index(read('factorial'),('id','goal','hint'))
    dual=index(read('binding'),('id','goal','mark'))
    def changed(x,y):return sum(a!=b for a,b in zip(x['input_ids'],y['input_ids'],strict=True))
    for i,g in GOALS:
        for d in D:
            assert changed(n[i,g],n[i,d])==2*int(g!=d)
            assert changed(n[i,g],h[i,g,d])==1
            for h2 in D:assert changed(h[i,g,d],h[i,h2,d])==2*int(g!=h2)
        x=dual[i,g,'G']
        y=dual[i,OPP[g],'X']
        assert changed(x,y)==1 and x['messages'][-1]['content'].splitlines()[1:]==y['messages'][-1]['content'].splitlines()[1:]
    for f in read('free'):assert f['input_ids']==n[f['id'],f['goal']]['input_ids']
    print('PASS fixed length within each crossed cell. One hint/label token, two marker tokens.')
def movement():
    assert read('commands')==list(commands())
    episodes=index(read('executions'),('id','goal','arm'))
    allpaths={(x['id'],x['goal'],*x['actions']):x for x in read('feasibility')}
    assert len(allpaths)==3072
    allmaps={r['id']:r for r in maps('test')}
    calls=index(read('steps'),('id','goal','first'))
    for i,g,d,e in product(IDS,D,D,D):
        row=allpaths[i,g,d,e]
        assert row['success']==row['clean']==(d==e==g)
    for cmd in commands():
        i,g,k=cmd['id'],cmd['goal'],cmd['arm']
        ep=episodes[i,g,k]
        d,e=cmd['actions']
        assert cmd['actions']==ep['actions']
        assert ep['hash']==allpaths[i,g,d,e]['hash']
        assert ep['steps'][0]['grid']==stepgrid(allmaps[i],g,d)
        assert calls[i,g,d]['messages'][-1]['content'].splitlines()[1:10]==[' '.join(line) for line in ep['steps'][0]['grid']]
        assert ep['success']==(ep['target']==ep['position'])==(d==e==g)
    print('PASS all 3072 action pairs, 768 executed branches, second observations and dsh prompts')
def independent():
    from scipy.stats import binomtest
    from collections import Counter
    import numpy as np
    summary=json.loads((O/'statistics.json').read_text())
    tests=summary['primary']
    assert set(tests)=={'position','transfer','arrival','binding'}
    # Independent sign-test code path and recomputation of Holm order.
    ordered=sorted(tests.values(),key=lambda t:t['p'])
    last=0
    for j,t in enumerate(ordered):
        total=t['positive']+t['negative']
        assert total+t['zero']==48
        p=binomtest(t['positive'],total).pvalue if total else 1
        last=max(last,min(1,(4-j)*p))
        assert math.isclose(t['p'],p,rel_tol=1e-11) and math.isclose(t['holm'],last,rel_tol=1e-11)
    with (O/'per_map.csv').open() as f: rows=list(csv.DictReader(f))
    assert [q['id'] for q in rows]==IDS
    with (O/'per_goal.csv').open() as f: goals=list(csv.DictReader(f))
    assert [(q['id'],q['goal']) for q in goals]==GOALS
    for key in tests:
        vals=np.array([float(q[key]) for q in goals]).reshape(48,4).mean(axis=1)
        assert np.allclose([float(q[key]) for q in rows],vals)
        assert math.isclose(tests[key]['mean'],float(vals.mean()),abs_tol=1e-13)
    print('PASS independent paired tests, Holm family, map denominators and per-goal tables')
def main():
    if not __debug__:raise SystemExit('Assertions required')
    ap=argparse.ArgumentParser()
    ap.add_argument('--tokenizer',action='store_true')
    ap.add_argument('--only',nargs='+')
    opt=ap.parse_args()
    assert check()
    for stage in ['execute','probe','transfer']:extra(stage,False)
    trainer=tpl=None
    if opt.tokenizer:
        import os
        trainer=tokenize()
        tpl=(Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative']/'chat_template.jinja').read_text()
        assert all(trainer.encode(k,add_special_tokens=False)==[v] for k,v in DIR.items())
    assert fit(read('dev'))==json.loads((O/'calibration.json').read_text())
    for stage in opt.only or ['dev','neutral','steps','factorial','binding','compact','free']:
        prompt_check(stage,trainer,tpl)
    if opt.only:return
    token_checks()
    movement()
    independent()
    receipt()
if __name__=='__main__':main()
