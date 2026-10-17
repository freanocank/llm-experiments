"""Freeze and execute a bounded four-component joint-patching follow-up."""
import argparse
import gc
import hashlib
import importlib.util
import json
import os
import platform
import sys
import time
import traceback
from datetime import datetime,timezone
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'results/support_mechanism_20261016'
SCAN=ROOT/'results/support_mechanism_scan_20261016'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def freeze():
    frozen=HERE/'frozen'
    frozen.mkdir(exist_ok=False)
    first=json.loads((FIRST/'frozen/design.json').read_text())
    scan=json.loads((SCAN/'analysis/summary.json').read_text())
    assert scan['scan_verification']['status']=='passed'
    observations=[r for r in read(FIRST/'frozen/observations.jsonl') if r['record_id'] in ['factorial_0000','factorial_1111']]
    sites=[dict(block=b,component=c) for b in [23,24] for c in ['attn','mlp']]
    patches=[]
    for bits in range(1,16):
        mask=''.join(str((bits>>i)&1) for i in range(4))
        for kind in ['forward','reverse','self','random']:
            patches.append(dict(record_id=f'joint_{mask}_{kind}',family='joint',mask=mask,kind=kind,
                sites=[s for i,s in enumerate(sites) if (bits>>i)&1],seed=2026103600+bits*10,
                target_record_id='factorial_1111' if kind=='reverse' else 'factorial_0000',
                source_record_id='factorial_0000' if kind=='reverse' else 'factorial_1111'))
    for name,rows in [('observations',observations),('patches',patches)]:
        (frozen/f'{name}.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    bindings={
        str(p.relative_to(ROOT)):sha(p) for p in [FIRST/'code/run.py',FIRST/'frozen/design.json',
            FIRST/'runs/qwen7b_base_plain/records.jsonl',SCAN/'frozen/design.json',SCAN/'analysis/summary.json',
            SCAN/'evidence/independent_verification.json',SCAN/'audit/validate_analyze_v2.py']}
    design=dict(schema='support-mechanism-joint-20261016-v1',frozen_utc=datetime.now(timezone.utc).isoformat(),
        authorization=first['authorization'],model=first['model'],device=first['device'],dtype=first['dtype'],
        max_new_tokens=8,generation_units=62,observation_units=2,patch_units=60,separate_technical_prefills=0,
        rationale='完整81站点中，56个单模块均未正向翻转；24MLP逆向翻转，22–25整残差可双向改变首词。检验23/24层四模块更新量联合替换的全部组合。',
        sites_in_bit_order=sites,primary_outcomes=['首token与首行','logit(辅助)-logit(支持)'],
        intervention='供体为干净输入捕获的模块输出；每选定站点在prefill末尾替换一次；联合站点按自然顺序执行。',
        self_control='每个站点保留当时实际输出，是整条联合干预的恒等对照。',
        random_control='每个站点围绕当时实际输出，沿固定seed随机方向移动；半径匹配同mask正向干预在该站点的实际L2改动。',
        checks=dict(expected_unique_keys=62,baseline_exact_first_batch=True,self_exact=True,
                    each_selected_site_hook_calls=1,random_distance_ratio=[.95,1.05]),
        source_sha256=bindings,data_sha256={p.name:sha(p) for p in frozen.glob('*.jsonl')},
        code_sha256={p.name:sha(p) for p in (HERE/'code').glob('*.py')},
        limitations=['探索性后续，组件与范围依据前两批选择。','同一术语、同一对prompt、同一末尾位置。',
                     '联合供体更新与目标状态混合，可能偏离自然轨迹。','每组合一个随机方向，非完整随机分布。',
                     '本批62项全部报告，无论联合干预是否改变首词。'])
    (frozen/'design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
    print('Frozen: 2 baselines + 15 subsets x 4 conditions = 62')


def run():
    design=json.loads((HERE/'frozen/design.json').read_text())
    for category,folder in [('source',ROOT),('data',HERE/'frozen'),('code',HERE/'code')]:
        for name,digest in design[category+'_sha256'].items():
            assert sha(folder/name)==digest
    spec=importlib.util.spec_from_file_location('first_batch',FIRST/'code/run.py')
    base=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    import torch
    import transformers
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from _run_guard import prepare_run,finish_run,_save
    from _readout import atomic_write_jsonl
    observations=read(HERE/'frozen/observations.jsonl')
    patches=read(HERE/'frozen/patches.jsonl')
    specs=observations+patches
    output=HERE/'runs/qwen7b_base_plain/records.jsonl'
    tensors=output.parent/'tensors'
    tensors.mkdir(parents=True,exist_ok=True)
    settings=dict(design_sha256=sha(HERE/'frozen/design.json'),torch=torch.__version__,
        transformers=transformers.__version__,platform=platform.platform(),dtype=design['dtype'],device=design['device'],
        max_new_tokens=8,raw_greedy=True,final_norm_once=True,add_special_tokens=False,
        helper_sha256={n:sha(ROOT/'scripts'/n) for n in ['_readout.py','_run_guard.py']})
    manifest=prepare_run(output,specs,design['model'],settings,__file__,key_fields=('record_id',))
    rows=read(output) if output.exists() else []
    done={r['record_id'] for r in rows}
    first_rows={r['record_id']:r for r in read(FIRST/'runs/qwen7b_base_plain/records.jsonl')}
    started=time.time()
    def status(stage,**extra):
        _save(HERE/'status.json',dict(status=stage,pid=os.getpid(),completed_units=len(rows),expected_units=62,
            elapsed_seconds=round(time.time()-started,2),updated_utc=datetime.now(timezone.utc).isoformat(),**extra))
    def persist(row,capture,start):
        path=tensors/f"{row['record_id']}.pt"
        torch.save(capture,path)
        row.update(tensor_sha256=sha(path),elapsed_seconds=round(time.time()-start,3))
        rows.append(row)
        done.add(row['record_id'])
        atomic_write_jsonl(output,rows)
        status('running',latest_record_id=row['record_id'])
        print(f"{len(rows):02d}/62 {row['record_id']}: {row['gen_first_line']} {row['first']['margin']:+.4f}",flush=True)
    try:
        torch.set_num_threads(4)
        status('loading_model')
        tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
        model=AutoModelForCausalLM.from_pretrained(design['model'],dtype=torch.bfloat16,
            local_files_only=True,low_cpu_mem_usage=True).to(design['device']).eval()
        for record in observations:
            if record['record_id'] in done:
                continue
            start=time.time()
            row,capture=base.generate(model,tok,record,design,capture_all=True)
            old=first_rows[row['record_id']]
            old_capture=torch.load(FIRST/'runs/qwen7b_base_plain/tensors'/f"{row['record_id']}.pt",weights_only=True)
            assert row['first']==old['first'] and row['generated_token_ids']==old['generated_token_ids']
            assert all(torch.equal(v,old_capture[k]) for k,v in capture.items())
            row['baseline_exact_first_batch']=True
            persist(row,capture,start)
        clean={r['record_id']:torch.load(tensors/f"{r['record_id']}.pt",weights_only=True) for r in observations}
        baselines={r['record_id']:r for r in observations}
        for patch in patches:
            rid=patch['record_id']
            if rid in done:
                continue
            start=time.time()
            captured={}
            counts={}
            handles=[]
            forward_capture=None
            if patch['kind']=='random':
                forward_capture=torch.load(tensors/f"joint_{patch['mask']}_forward.pt",weights_only=True)
            for index,site in enumerate(patch['sites']):
                key=f"b{site['block']:02d}_{site['component']}"
                donor=clean[patch['source_record_id']][key]
                def replace(module,args,output,name=key,source=donor,offset=index):
                    counts[name]=counts.get(name,0)+1
                    original=base.tensor_of(output)
                    vector=original[0,-1].detach().cpu().clone()
                    radius=0.
                    if patch['kind'] in ['forward','reverse']:
                        vector=source.clone()
                    elif patch['kind']=='random':
                        radius=forward_capture[name]['distance']
                        direction=torch.randn(vector.shape,generator=torch.Generator().manual_seed(patch['seed']+offset))
                        vector=(vector.float()+direction/direction.norm()*radius).to(vector.dtype)
                    changed=original.clone()
                    changed[0,-1]=vector.to(device=changed.device,dtype=changed.dtype)
                    saved_original=original[0,-1].detach().cpu().clone()
                    distance=float((vector.float()-saved_original.float()).norm())
                    captured[name]=dict(original=saved_original,used=vector,distance=distance,
                        reference_distance=radius,nonlast_unchanged=torch.equal(original[:,:-1],changed[:,:-1]))
                    if patch['kind']=='random':
                        assert radius>0 and .95<=distance/radius<=1.05
                    return (changed,)+output[1:] if isinstance(output,tuple) else changed
                handles.append(base.module_at(model,site['block'],site['component']).register_forward_hook(replace))
            remover=[]
            def end_prefill(module,args,output):
                for handle in handles:
                    handle.remove()
                remover[0].remove()
            remover.append(model.model.register_forward_hook(end_prefill))
            try:
                record=dict(baselines[patch['target_record_id']],record_id=rid,family='joint')
                row,_=base.generate(model,tok,record,design)
            finally:
                for handle in handles+remover:
                    handle.remove()
            assert len(counts)==len(patch['sites']) and all(x==1 for x in counts.values())
            row.update(patch)
            row['hook_calls']=counts
            row['site_distances']={k:v['distance'] for k,v in captured.items()}
            row['nonlast_unchanged']=all(v['nonlast_unchanged'] for v in captured.values())
            if patch['kind']=='self':
                baseline=next(r for r in rows if r['record_id']==patch['target_record_id'])
                assert row['first']==baseline['first'] and row['generated_token_ids']==baseline['generated_token_ids']
            persist(row,captured,start)
            gc.collect()
        finish_run(manifest,rows)
        status('complete')
        print('COMPLETE 62/62',flush=True)
    except BaseException as exc:
        status('failed',error=repr(exc),traceback=traceback.format_exc())
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['freeze','run'])
    args=parser.parse_args()
    freeze() if args.mode=='freeze' else run()
