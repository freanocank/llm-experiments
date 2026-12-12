"""Re-render every Qwen3.5 template and check its tokens and the pinned model files. No inference."""
from decision import *
def main():
    from transformers import AutoTokenizer
    cfg=C['model']
    root=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/cfg['local_model_root_relative']
    assert json.loads((root/'SOURCE.json').read_bytes())['revision']==cfg['revision']
    assert all(sha(root/k)==v for k,v in cfg['sha256'].items())
    tok=AutoTokenizer.from_pretrained(root,local_files_only=True)
    template=(root/'chat_template.jinja').read_text()
    cache={}
    n=0
    for name in ('decisions','axes_calls','extra_calls','follow_calls','bridge_calls','orthogonal_calls'):
        for r in lines(O/(name+'.jsonl')):
            for z in (r['answers'].values() if 'answers' in r else [r['answer']]):
                q=z['messages'][-1]['content']
                validate(q,z)
                rendered=tok.apply_chat_template(z['messages'],tools=z['tools'],tokenize=False,chat_template=template,add_generation_prompt=True,enable_thinking=False)
                assert rendered==z['rendered'] and tok.encode(rendered,add_special_tokens=False)==z['input_ids']
                assert cache.setdefault(q,z)==z
                n+=1
    print('PASS rendered, tokenized, pinned MLX files',n,len(cache))
if __name__=='__main__':
    assert __debug__
    main()
