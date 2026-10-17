"""Prepare a new, separately frozen extension using already exposed cases."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil

from transformers import AutoTokenizer

from case_alignment import marked_case
from extension_support import load_cases, prepare_manifest, write_json


def sentence_case(tokenizer, original):
    row=copy.deepcopy(original); source=row['source_original']
    instruction='将下面的英文句子完整翻译成简体中文。只输出译文，不要解释。\n英文句子：'
    prompt=tokenizer.apply_chat_template([{'role':'user','content':instruction+source}],tokenize=False,add_generation_prompt=True)
    encoded=tokenizer(prompt,add_special_tokens=False,return_offsets_mapping=True)
    begin=prompt.index(source)+source.rfind(row['lemma']);end=begin+len(row['lemma'])
    positions=[i for i,(a,b) in enumerate(encoded['offset_mapping']) if a<end and b>begin]
    if len(positions)!=1:raise ValueError((row['id'],positions))
    at=positions[0];a,b=encoded['offset_mapping'][at]
    if prompt[a:b].strip()!=row['lemma']:raise ValueError((row['id'],'not one source token'))
    controls=[i for i,(a,b) in enumerate(encoded['offset_mapping']) if prompt.index(source)<=a<begin
              and prompt[a:b].strip().lower() in {'the','a','in','of','to'}]
    if not controls:raise ValueError((row['id'],'no function control'))
    row.update(source=source,profile='whole_sentence_unmarked',prompt=prompt,
               prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),input_ids=encoded['input_ids'],
               offset_mapping=encoded['offset_mapping'],target_char_range=[begin,end],target_position=at,
               readout_position=len(encoded['input_ids'])-1,function_position=controls[-1])
    row['token_table']=[{'position':i,'id':t,'text':tokenizer.decode([t]),'offset':o,'target':i==at}
                        for i,(t,o) in enumerate(zip(encoded['input_ids'],encoded['offset_mapping']))]
    return row


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--kind',choices=['loader','replication','sentence','restoration'],required=True)
    parser.add_argument('--source-run',type=Path,required=True);parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--model',type=Path,required=True);parser.add_argument('--identity',type=Path)
    args=parser.parse_args();run=args.run.resolve();repository=Path.cwd().resolve()
    if run.exists():raise FileExistsError(run)
    cases=load_cases(args.source_run)
    protocol=json.loads((args.source_run/'frozen/protocol.json').read_text())
    decision=json.loads((args.source_run/'frozen/prompt-development-decision.json').read_text())
    tokenizer=AutoTokenizer.from_pretrained(args.model,local_files_only=True,use_fast=True)
    if args.kind=='loader':
        cases=[c for c in cases if c['id'] in {'bank_finance_01','bank_river_01','crane_machine_01'}]
    elif args.kind=='replication':
        cases=[marked_case(tokenizer,c,decision['instruction'],decision['selected_profile']) for c in cases]
    elif args.kind=='sentence': cases=[sentence_case(tokenizer,c) for c in cases]
    selection=json.loads((args.source_run/'selection.json').read_text())
    settings=[{'layer':r['layer'],'alpha':r['alpha']} for r in selection['selected']]
    assert settings==[{'layer':7,'alpha':.5},{'layer':3,'alpha':2.}]
    question={'loader':'Does operation-wise FP32 casting exactly reproduce conventional full-FP32 word inference?',
              'replication':'Do the two frozen 1.5B scaling conditions transfer to the unquantized 7B model?',
              'sentence':'Do the frozen word-level radial conditions affect complete-sentence translation?',
              'restoration':'At fixed downstream nodes, do restoring norm and restoring direction affect predictions differently?'}[args.kind]
    protocol.update(kind=args.kind,run_id=run.name,protocol_version=3,source_run_id=args.source_run.name,
                    model_id='Qwen/Qwen2.5-7B-Instruct' if args.kind=='replication' else 'Qwen/Qwen2.5-1.5B-Instruct',
                    model_path_local='<LOCAL_MODEL_ROOT>/local/'+args.model.name,device='cpu',dtype='float32',
                    storage='original BF16 weights with operation-wise FP32 casts' if args.kind in {'loader','replication'} else 'FP32',
                    max_new_tokens=96 if args.kind=='sentence' else 16,settings=settings,
                    question=question,changes=[question],
                    command='VECLIB_MAXIMUM_THREADS=4 python frozen/code/'+('validate_loader.py' if args.kind=='loader' else 'run_extensions.py')+' --run <THIS_RUN> --model <LOCAL_MODEL>',
                    expected_records={'loader':9,'replication':276,'sentence':276,'restoration':1068}[args.kind],
                    selection='Transfer the two settings selected on the prior 1.5B word exploration; no reselection in this extension.',
                    primary_candidate_scoring='Not used for whole-sentence output' if args.kind=='sentence' else protocol['primary_candidate_scoring'],
                    scope='Reuse all60 exposed cases. Fixed-condition extension, not a fresh independent holdout or a full7B grid search.',
                    taskability_gate={'minimum_exploration_passes':30,'minimum_cjk_characters':4,'require_eos':True}
                        if args.kind=='sentence' else protocol['taskability_gate'],
                    restoration_modes=['none','norm','direction','full'],
                    restoration_sites=['source_after_scaled_block','readout_after_block15'],
                    final_readout_control='Six original exploratory starter cases, both conditions, four modes; architectural positive control.',
                    restoration_geometry={'maximum_norm_relative_error':1e-6,'minimum_cosine':.999999})
    identity_path=args.identity or args.source_run/'frozen/model-identity.json'
    for key in ['smoke_layers','smoke_scales','exploration_layers','exploration_scales']:
        protocol.pop(key,None)
    identity=json.loads(identity_path.read_text())
    if args.identity: protocol['upstream_revision']=identity.get('upstream_revision')
    frozen=run/'frozen';(frozen/'code').mkdir(parents=True)
    write_json(frozen/'protocol.json',protocol)
    (frozen/'cases.jsonl').write_text(''.join(json.dumps(c,ensure_ascii=False)+'\n' for c in cases))
    write_json(frozen/'model-identity.json',identity)
    shutil.copy2(args.source_run/'selection.json',frozen/'source-selection.json')
    shutil.copy2(args.source_run/'frozen/protocol.json',frozen/'source-protocol.json')
    names=['model_ops.py','radial_intervention.py','streaming_cpu.py','restoration.py','extension_support.py',
           'case_alignment.py','prepare_extensions.py','test_extensions.py']
    names+=['validate_loader.py'] if args.kind=='loader' else ['run_extensions.py','audit_extensions.py']
    for name in names:shutil.copy2(Path(__file__).with_name(name),frozen/'code'/name)
    write_json(run/'status.json',{'status':'prepared','model_runs':0,'expected_records':protocol['expected_records']})
    prepare_manifest(run,repository,protocol)
    (run/'README.md').write_text('English | [中文](README_ZH.md)\n\n# '+question+'\n\nThis is a separately frozen '+args.kind+' batch. Read [protocol](frozen/protocol.json), [status](status.json) and [run manifest](run-manifest.json). Previously exposed synthetic cases are reused; no independent human certification or general quality-gain claim. See the owning experiment guide for context.\n')
    (run/'README_ZH.md').write_text('[English](README.md) | 中文\n\n# 残差干预扩展：'+args.kind+'\n\n本批单独冻结。查看[方案](frozen/protocol.json)、[状态](status.json)和[运行清单](run-manifest.json)。沿用已暴露的合成样本，不作为新的独立测试集；未做独立人工语义认证，不预设质量提升。\n')
    print(json.dumps({'prepared':str(run),'kind':args.kind,'cases':len(cases),'expected_records':protocol['expected_records']}))


if __name__=='__main__':main()
