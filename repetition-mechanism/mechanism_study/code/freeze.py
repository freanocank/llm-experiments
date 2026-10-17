"""Freeze the completed behavioral run after the explicit MPS release gate."""
import argparse
import json
import os
import shutil
from pathlib import Path
from common import (ROOT, SOURCE, EOS, audit_rows, digest, load_jsonl, now,
                    require_release, save_json, save_jsonl)

os.environ.setdefault('HF_HUB_OFFLINE','1')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=SOURCE)
    args = parser.parse_args()
    source = args.source.resolve()
    release = require_release(source)
    status = json.loads((source/'status.json').read_text())
    assert status['status']=='complete' and status['completed']==24
    rows = load_jsonl(source/'observations.jsonl')
    inputs = {r['record_id']:r for r in load_jsonl(source/'frozen/inputs.jsonl')}
    assert len(rows)==24 and len(inputs)==24
    assert len({r['record_id'] for r in rows})==24
    assert {(r['family'],r['prompt_style'],r['term'],r['shots']) for r in rows} == {
        (f,s,t,n) for f in ['base','instruct'] for s in ['plain','chat']
        for t in ['craft','support'] for n in [0,1,8]}
    for row in rows:
        assert row['prompt_token_ids']==inputs[row['record_id']]['prompt_token_ids']
        assert row['generated_token_ids']==[t['token_id'] for t in row['trace']]
        ids=row['generated_token_ids']
        assert not any(i in EOS for i in ids[:-1])
        assert (ids[-1] in EOS)==(row['stop_reason']=='eos')
    assert all(r['original_8shot_token_match'] for r in rows if r['shots']==8)
    files={'observations.jsonl':'behavior_observations.jsonl', 'plan.json':'behavior_plan.json',
           'status.json':'behavior_status.json','frozen/inputs.jsonl':'behavior_inputs.jsonl',
           'INFERENCE_RELEASED.json':'behavior_INFERENCE_RELEASED.json'}
    manifest={'created_utc':now(),'source_dir':str(source),'release':release,'files':{},
              'checks':{'n':24,'complete_factorial':True,'trace_ids_match':True,
                        'stop_consistency':True,'eight_shot_exact_replication':True}}
    for name,dest in files.items():
        src=source/name; dst=ROOT/'frozen'/dest
        if dst.exists():
            assert digest(src)==digest(dst),f'Frozen source drift: {name}'
        else:
            shutil.copyfile(src,dst)
        manifest['files'][dest]={'source':str(src),'sha256':digest(dst)}

    from transformers import AutoTokenizer
    model_plan=json.loads((ROOT/'frozen/source_model_plan.json').read_text())
    tokenizer_path=model_plan['variants']['qwen7b_instruct_plain']['model_path']
    tok=AutoTokenizer.from_pretrained(tokenizer_path,local_files_only=True)
    probes=[]
    for row in rows:
        prompt=row['prompt_token_ids']
        assert tok.encode(row['prompt'],add_special_tokens=False)==prompt
        fixed='制作' if row['term']=='craft' else '支持'
        suffix=tok.encode(fixed,add_special_tokens=False)
        assert tok.encode(row['prompt']+fixed,add_special_tokens=False)==prompt+suffix
        base={k:row[k] for k in ['record_id','variant','family','prompt_style','term','shots']}
        probes.append(dict(base,kind='prompt_end',suffix_token_ids=[],
            expected_natural_next_id=row['generated_token_ids'][0]))
        probes.append(dict(base,kind='fixed_answer',suffix_token_ids=suffix,fixed_answer=fixed,
            naturally_generated_this_prefix=row['generated_token_ids'][:len(suffix)]==suffix))
        firstline=row['gen_first_line']
        boundary=None
        for n in range(1,min(129,len(row['generated_token_ids'])+1)):
            prefix=row['generated_token_ids'][:n]
            if prefix[-1] in EOS:
                break
            text=tok.decode(prefix,skip_special_tokens=False)
            if text.strip()==firstline and '\n' not in text:
                boundary=n
                break
            if '\n' in text:
                break
        if boundary is not None:
            probes.append(dict(base,kind='natural_firstline',suffix_token_ids=row['generated_token_ids'][:boundary],
                natural_first_line=firstline,expected_natural_next_id=row['generated_token_ids'][boundary]
                if boundary<len(row['generated_token_ids']) else None))
        else:
            probes.append(dict(base,kind='natural_firstline',skip='No exact pre-newline token boundary within 128 tokens',
                natural_first_line=firstline))
    audit=audit_rows(rows)
    for a in audit:
        if a['exact_cycle']:
            a['exact_cycle']['unit_text']=tok.decode(a['exact_cycle']['unit_token_ids'])
    save_jsonl(ROOT/'frozen/probes.jsonl',probes)
    save_jsonl(ROOT/'behavior_audit.jsonl',audit)
    manifest['probes_sha256']=digest(ROOT/'frozen/probes.jsonl')
    manifest['plan_sha256']=digest(ROOT/'PLAN.md')
    save_json(ROOT/'source_manifest.json',manifest)
    print(json.dumps({'frozen_rows':len(rows),'probe_specs':len(probes),
        'skipped':[p for p in probes if 'skip' in p],
        'loop_cases':[a['source_id'] for a in audit if a['loop_probe_eligible']]},ensure_ascii=False))

if __name__=='__main__':
    main()
