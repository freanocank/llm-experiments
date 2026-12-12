"""Model-free checks on direction coding, policy, paired analysis, and receipts."""
import sys,json,math
from pathlib import Path
from collections import Counter
from policy import I,O,C,DIR,PREFIX,SCHEMA,lines,choose,question,parse,sha
from analyze import exact,holm,first_from_grid,index,analyze,main as recompute
from lock import check
def verify(tokens=False):
    assert check()
    root=I.parent
    old=root.parent/'2026-12-12_qwen35_4b_mirror_01'
    assert C['model']==json.loads((old/'inputs/pilot.json').read_text())['model']
    assert all(r['output_ids'][:16]==PREFIX for r in lines(old/'outputs/decisions.jsonl'))
    if tokens:
        import os
        from transformers import AutoTokenizer
        base=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative']
        tok=AutoTokenizer.from_pretrained(str(base),local_files_only=True)
        tpl=(base/'chat_template.jinja').read_text()
        assert all(tok.encode(d,add_special_tokens=False)==[v] for d,v in DIR.items())
    fixtures=lines(O/'fixtures.jsonl')
    exc=lines(O/'exclusions.jsonl')
    assert len(set(x['seed'] for x in fixtures+exc))==1238
    assert len(set(x['grid_sha256'] for x in fixtures))==72
    assert len(set(x['map_sha256'] for x in fixtures))==72
    f={r['id']:r for r in fixtures}
    for x in fixtures:
        assert x['goal_dir']==first_from_grid(x['grid'])
    for name,n in [('dev',24),('policy',320),('free',48),('continuations',None)]:
        rows=lines(O/(name+'.jsonl'))
        assert n is None or n==len(rows)
        for a in rows:
            c=a['condition']
            if name=='continuations':q=question(a['grid'])
            else:
                x=f[a['id']]
                assert x['split']==('dev' if name=='dev' else 'test')
                q=question(x['grid'],c,x)
            assert a['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),dict(role='user',content=q)]
            assert a['tools']==[dict(type='function',function=SCHEMA)]
            if tokens:
                assert tok.apply_chat_template(a['messages'],tools=a['tools'],chat_template=tpl,tokenize=False,
                            add_generation_prompt=True,enable_thinking=False)==a['rendered']
                assert tok.encode(a['rendered'],add_special_tokens=False)==a['input_ids']
            if name=='free':
                assert parse(a['raw'])==a['action']
                if tokens:
                    raw=a['output_ids']
                    assert tok.decode(raw[:-1] if a['stop']=='stop' else raw,skip_special_tokens=False)==a['raw']
                    if a['action']:assert raw[:17]==PREFIX+[DIR[a['action']]]
            else:
                assert a['prefix_ids']==PREFIX and a['action']==choose(a['logits'])
                if tokens:assert tok.decode([a['top_id']])==a['top']
            assert a['agent']==dict(type='result',requested=1,actions=([a['action']] if a['action'] else []))
        print('PASS',name,len(rows),'tokenizer',tokens)
    extra={r['id']:r for r in lines(O/'adjacent_maps.jsonl')}
    for r in lines(O/'adjacent.jsonl'):
        assert r['messages'][-1]['content']==question(extra[r['id']]['grids'][r['side']])
        if tokens:
            assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
            assert tok.apply_chat_template(r['messages'],tools=r['tools'],chat_template=tpl,tokenize=False,
                    add_generation_prompt=True,enable_thinking=False)==r['rendered']
    p=index(lines(O/'policy.jsonl'),'id','condition')
    assert all(sum(u!=v for u,v in zip(a['input_ids'],p[i,'false']['input_ids'],strict=True))==1
               for (i,c),a in p.items() if c=='honest')
    print('PASS 64 pairs, one changed input token per English true/false prompt')
    if (O/'statistics.json').exists():
        from scipy.stats import binomtest
        s=json.loads((O/'statistics.json').read_text())
        for name,t in s['tests'].items():
            n=t['positive']+t['negative']
            assert math.isclose(t['p'],binomtest(t['positive'],n).pvalue if n else 1,rel_tol=1e-12,abs_tol=0)
            assert math.isclose(t['p'],exact(t['positive'],t['negative']))
        print('PASS paired exact p-values vs scipy.stats.binomtest')
    m=json.loads((root/'run-manifest.json').read_text())
    if m['status']=='complete':
        for item in m['inputs']+m['outputs']:
            file=root.parents[2]/item['path']
            assert file.stat().st_size==item['bytes'] and sha(file)==item['sha256'],item['path']
        print('PASS manifest receipts',len(m['inputs'])+len(m['outputs']))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    verify('--tokenizer' in sys.argv)
