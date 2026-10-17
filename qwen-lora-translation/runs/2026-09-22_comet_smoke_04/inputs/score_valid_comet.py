#!/usr/bin/env python3
"""Offline COMET check or scoring of frozen validation A/B/DeepSeek outputs."""
import argparse
import gc
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import time
import traceback
import zipfile

os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'

from sft_support import Recorder, read_jsonl, sha, write_json


def run(args,rec):
    import torch
    import comet
    from comet.models.regression.regression_metric import RegressionMetric
    root=Path(__file__).resolve().parents[1]
    generated=root/'runs/2026-09-22_valid_ab_01'
    deepseek=root/'runs/2026-09-22_valid_deepseek_01'
    receipt_path=root/'resources/comet_download_20260922.local.json'
    receipt=json.loads(receipt_path.read_text())
    for item in receipt['files']:
        if sha(item['path'])!=item['sha256']:raise ValueError('Changed COMET resource: '+item['file'])
    for directory in (generated,deepseek):
        generation_manifest=json.loads((directory/'run-manifest.json').read_text())
        if generation_manifest['status']!='complete':raise ValueError('Generation incomplete')
        for item in generation_manifest['inputs']+generation_manifest['outputs']:
            if sha(root.parent/item['path'])!=item['sha256']:raise ValueError('Generation artifact changed')
    rows=read_jsonl(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')
    outputs={arm:read_jsonl(generated/f'outputs/{arm}.local.jsonl') for arm in ('base','sft')}
    outputs['deepseek']=read_jsonl(deepseek/'outputs/deepseek.local.jsonl')
    ids=[r['segment_id'] for r in rows]
    if len(ids)!=200 or any([o['segment_id'] for o in values]!=ids for values in outputs.values()):raise ValueError('Missing or reordered IDs')
    samples=[]
    for arm in outputs:
        for r,o in zip(rows,outputs[arm]):
            samples.append({'segment_id':r['segment_id'],'group_id':r['leakage_group_id'],'arm':arm,
                'src':r['source'],'ref':r['target'],'mt':o['raw_text'].strip()})
    if args.mode=='smoke':
        # First, longest and a dynamic-text example; chosen without score access.
        positions=list(dict.fromkeys([0,max(range(200),key=lambda i:rows[i]['tokens']['complete']),next(i for i,r in enumerate(rows) if r['annotation']['dynamic_token_count']>0)]))
        samples=[samples[i] for i in positions]
    checkpoint=Path.home()/'Models/metrics/wmt22-comet-da/checkpoints/model.ckpt'
    encoder=Path.home()/'Models/metrics/xlm-roberta-large-tokenizer'
    config={'mode':args.mode,'device':args.device,'records':len(samples),'batch_size':args.batch_size,
        'checkpoint_revision':'2760a223ac957f30acfb18c8aa649b01cf1d75f2','checkpoint_sha256':sha(checkpoint),
        'resource_receipt_sha256':sha(receipt_path),'generation_manifest_sha256':sha(generated/'run-manifest.json'),
        'deepseek_manifest_sha256':sha(deepseek/'run-manifest.json'),
        'smoke_run':str(args.smoke_run) if args.mode=='full' else None,
        'reference_sha256':sha(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl'),
        'dtype':'float32','torch_threads':6,'seed':42,'dropout':False,'embedding_cache':False,
        'postprocessing':'MT strip outer whitespace only; source/reference unchanged','load_pretrained_weights':False,
        'encoder_override':'local pinned config/tokenizer; all encoder weights loaded from the COMET checkpoint',
        'scope':'VALIDATION DEVELOPMENT PREVIEW; not final-test quality evidence'}
    write_json(rec.root/'inputs/config.json',config)
    write_json(rec.root/'inputs/samples.local.json',samples)
    shutil.copyfile(__file__,rec.root/'inputs/score_valid_comet.py');shutil.copyfile(Path(__file__).with_name('sft_support.py'),rec.root/'inputs/sft_support.py')
    shutil.copyfile(receipt_path,rec.root/'inputs/resource_receipt.local.json')
    packages=sorted((d.metadata['Name'],d.version) for d in metadata.distributions() if d.metadata['Name'])
    (rec.root/'inputs/environment.lock.txt').write_text(''.join(f'{n}=={v}\n' for n,v in packages))
    package=Path(comet.__file__).parent
    with zipfile.ZipFile(rec.root/'inputs/comet_source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(package.rglob('*.py')):z.writestr(p.relative_to(package).as_posix(),p.read_bytes())
    rec.manifest['environment'].update(python=platform.python_version(),platform=platform.platform(),dependencies_file=str(rec.root/'inputs/environment.lock.txt'))
    rec.manifest['model'].update(id='Unbabel/wmt22-comet-da',revision=config['checkpoint_revision'],dtype='float32',device=args.device)
    rec.manifest['command']=f'{os.sys.executable} scripts/score_valid_comet.py --run-dir {args.run_dir} --mode {args.mode} --device {args.device} --batch-size {args.batch_size}'
    rec.save();torch.manual_seed(42);torch.set_num_threads(6)
    start=time.monotonic()
    payload=torch.load(checkpoint,map_location='cpu',weights_only=True,mmap=True)
    hparams={**payload['hyper_parameters'],'pretrained_model':str(encoder),
             'load_pretrained_weights':False,'local_files_only':True}
    # The official Lightning loader filters this dispatch metadata from kwargs.
    if hparams.pop('class_identifier')!='regression_metric':raise ValueError('Unexpected COMET model class')
    model=RegressionMetric(**hparams)
    # Older Transformers serialized position_ids; new versions reconstruct it
    # as a nonpersistent buffer. Verify identical values before omitting it.
    state=dict(payload['state_dict']);expected=model.state_dict();buffers=dict(model.named_buffers());reconstructed=[]
    for key in set(state)-set(expected):
        if key not in buffers or not key.endswith('.position_ids') or not torch.equal(state[key],buffers[key]):
            raise ValueError('Unexpected checkpoint entry: '+key)
        reconstructed.append(key);del state[key]
    model.load_state_dict(state,strict=True)
    write_json(rec.root/'inputs/checkpoint_load_audit.json',{'strict_parameter_load':True,'weights_only':True,'reconstructed_buffers_verified_equal':reconstructed,'loaded_state_entries':len(state),'hparams_source':'original checkpoint; local encoder path and offline/no-extra-weights overrides only'})
    del state,payload
    model.eval();model.caching=False;model.mc_dropout=0
    rec.event('model_loaded',seconds=time.monotonic()-start)
    lengths=[]
    for sample in samples:
        lengths.append({k:len(model.encoder.tokenizer.encode(sample[k],add_special_tokens=True)) for k in ('src','mt','ref')})
    write_json(rec.root/'inputs/token_length_audit.json',{'maxima':{k:max(r[k] for r in lengths) for k in ('src','mt','ref')},'over_512':sum(any(v>512 for v in r.values()) for r in lengths),'rows':lengths})
    if any(v>512 for r in lengths for v in r.values()):raise ValueError('Would truncate COMET input; record and revise protocol before scoring')

    def score_batch(batch,device):
        data=[{k:s[k] for k in ('src','mt','ref')} for s in batch]
        inputs=model.prepare_sample(data,stage='predict')
        inputs={k:v.to(device) for k,v in inputs.items()}
        with torch.inference_mode():scores=model.predict_step(inputs,0).scores.detach().cpu()
        if not bool(torch.isfinite(scores).all()):raise ValueError('Nonfinite COMET score')
        return scores.tolist()

    if args.mode=='smoke':
        t=time.monotonic();cpu=score_batch(samples,'cpu');cpu_seconds=time.monotonic()-t
        # Also verify direct predict_step agrees with the documented predict API.
        # COMET 2.2.7 sets a fork context whenever MPS is available, so its
        # public API needs a worker even when the scoring device is CPU.
        official=model.predict([{k:s[k] for k in ('src','mt','ref')} for s in samples],batch_size=len(samples),gpus=0,num_workers=1,progress_bar=False).scores
        official_diff=max(abs(a-b) for a,b in zip(cpu,official))
        if official_diff>1e-6:raise ValueError('Direct scoring differs from official predict API')
        result={'status':'CPU_PASS','cpu_scores':cpu,'cpu_seconds':cpu_seconds,'official_api_max_difference':official_diff,'mps_available':torch.backends.mps.is_available()}
        if result['mps_available']:
            try:
                model.to('mps');t=time.monotonic();mps=score_batch(samples,'mps');seconds=time.monotonic()-t
                diff=max(abs(a-b) for a,b in zip(cpu,mps))
                result.update(mps_scores=mps,mps_seconds=seconds,max_device_difference=diff,mps_pass=diff<=1e-4)
            except Exception as e:result.update(mps_pass=False,mps_error=type(e).__name__+': '+str(e))
        write_json(rec.root/'outputs/smoke.json',result);rec.event('smoke_complete',**result)
    else:
        if args.device=='mps':
            smoke_path=args.smoke_run/'outputs/smoke.json'
            smoke=json.loads(smoke_path.read_text())
            if not smoke.get('mps_pass'):raise ValueError('MPS not verified')
            write_json(rec.root/'inputs/device_gate.json',{'smoke_sha256':sha(smoke_path),'smoke':smoke})
        model.to(args.device);all_scores=[];t=time.monotonic()
        with (rec.root/'outputs/comet_scores.jsonl').open('x') as f:
            for offset in range(0,len(samples),args.batch_size):
                batch=samples[offset:offset+args.batch_size];scores=score_batch(batch,args.device)
                for sample,score in zip(batch,scores):
                    record={k:sample[k] for k in ('segment_id','group_id','arm')};record['comet']=score;all_scores.append(record);f.write(json.dumps(record)+'\n')
                f.flush()
                if len(all_scores)%20==0 or len(all_scores)==len(samples):rec.event('scoring',done=len(all_scores),total=len(samples),seconds=time.monotonic()-t)
        means={arm:sum(x['comet'] for x in all_scores if x['arm']==arm)/len(rows) for arm in outputs}
        write_json(rec.root/'outputs/summary.json',{'status':'COMPLETE','records':len(all_scores),'means':means,'seconds':time.monotonic()-t,'scope':config['scope']})
        rec.event('scoring_complete',means=means,records=len(all_scores))
    del model;gc.collect()
    rec.finish('complete','TECHNICAL_SMOKE_PASS' if args.mode=='smoke' else 'VALIDATION_COMET_SCORED_NOT_FINAL_TEST')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-dir',type=Path,required=True);p.add_argument('--mode',choices=['smoke','full'],required=True);p.add_argument('--device',choices=['cpu','mps'],default='cpu');p.add_argument('--batch-size',type=int,default=4)
    p.add_argument('--smoke-run',type=Path,default=Path('runs/2026-09-22_comet_smoke_04'))
    args=p.parse_args();rec=Recorder(args.run_dir)
    try:run(args,rec)
    except BaseException as e:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc());rec.event('failed',error=type(e).__name__,message=str(e));rec.finish('failed','NOT_PASSED');raise

if __name__=='__main__':main()
