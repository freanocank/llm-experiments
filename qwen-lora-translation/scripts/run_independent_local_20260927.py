"""Generate one frozen local system on all 300 test inputs; no updates."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
import argparse
import fcntl
import traceback
from importlib import metadata
from independent_test_support_20260927 import *

def main(cell):
    check_frozen()
    p=protocol();candidate=next(c for c in p['candidates'] if c['system']==cell)
    prompts=rows(RUN/'inputs/prompts.jsonl')
    destination=RUN/f'outputs/{cell}.jsonl'
    lock=(RUN/f'logs/{cell}.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if (RUN/f'outputs/{cell}.complete.json').exists():
        check_outputs(cell,prompts)
        verify(read(RUN/f'outputs/{cell}.complete.json')['files'])
        event('local_already_complete',cell=cell);return
    done=rows(destination) if destination.exists() else []
    assert [(r['segment_id'],r['group_id']) for r in done]==[(r['segment_id'],r['group_id']) for r in prompts[:len(done)]]
    assert all(r['status']=='ok' for r in done)
    import mlx.core as mx
    from transformers import AutoTokenizer
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from run_valid_comparison import generate
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    tokenizer=AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True,trust_remote_code=False)
    model=load_model(MODEL,lazy=False,strict=True,trust_remote_code=False)
    model=apply_lora_layers(model,str((ROOT/candidate['adapter']).parent));model.eval()
    valid=rows(PACKAGE/'training/sft/valid.jsonl')
    historical=read(ROOT/candidate['reproduction_report'])
    template=read(PACKAGE/'prompt.json')
    checks=[]
    for i in range(3):
        tokens=tokenizer.apply_chat_template(valid[i]['messages'][:-1],tokenize=True,return_dict=False,
            add_generation_prompt=True,**template['chat_template_kwargs'])
        output=generate(model,tokenizer,tokens,512)
        expected=historical[i][candidate['reproduction_column']]
        checks.append({'segment_id':historical[i]['segment_id'],'exact_text_equal':output['raw_text'].strip()==expected,
                       'output_sha256':hashlib.sha256(output['raw_text'].encode()).hexdigest()})
    gate={'utc':utc(),'cell':cell,'checks':checks,'pass':all(r['exact_text_equal'] for r in checks),
        'versions':{k:metadata.version(k) for k in ('mlx','mlx-vlm','transformers')},
        'precision':'native BF16/FP32 checkpoint; no all-FP32 cast','MLX_ENABLE_TF32':'1'}
    save(RUN/f'logs/{cell}.reproduction.{os.getpid()}.json',gate,exclusive=True)
    assert gate['pass'],'Historical native-precision generation not reproduced; test generation not started'
    mx.random.seed(42)
    event('local_started',cell=cell,resume_from=len(done),reproduction_passed=True)
    for index,prompt in enumerate(prompts[len(done):],len(done)+1):
        output=generate(model,tokenizer,prompt['tokens'],512)
        result={'cell':cell,'status':'ok','index':index,'segment_id':prompt['segment_id'],
            'group_id':prompt['group_id'],'prompt_tokens':len(prompt['tokens']),**output}
        append(destination,result)
        if index==1 or index%25==0:
            event('local_progress',cell=cell,done=index,total=300,peak_metal_gb=mx.get_peak_memory()/1e9)
    results=check_outputs(cell,prompts)
    assert sha(ROOT/candidate['adapter'])==candidate['sha256']
    save(RUN/f'outputs/{cell}.complete.json',{'status':'PASS','utc':utc(),'cell':cell,'records':300,
        'caps':sum(r['stop_reason']=='max_tokens' for r in results),'empty':sum(not r['raw_text'].strip() for r in results),
        'training_updates':0,'peak_metal_gb':mx.get_peak_memory()/1e9,'files':[item(destination)]},exclusive=True)
    event('local_complete',cell=cell,records=300)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--cell',required=True);args=parser.parse_args()
    try:main(args.cell)
    except BaseException:
        (RUN/f'logs/{args.cell}.failure.{os.getpid()}.txt').write_text(traceback.format_exc())
        raise
