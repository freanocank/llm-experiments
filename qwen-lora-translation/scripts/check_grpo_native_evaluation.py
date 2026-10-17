#!/usr/bin/env python3
"""Verify native evaluation against all 200 historical SFT validation outputs."""
import os
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import traceback
from transformers import AutoTokenizer
from sft_support import Recorder, read_jsonl, serialize_data, sha, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    rec = Recorder(args.run_dir)
    try:
        model_dir = Path.home()/'Models/mlx/Qwen3.5-4B-MLX-4bit'
        adapter = root/'adapters/2026-09-22_sft_01/step-1006'
        historical_path = root/'runs/2026-09-22_valid_ab_01/outputs/sft.local.jsonl'
        historical = read_jsonl(historical_path)
        rec.manifest['command'] = f'{os.sys.executable} scripts/check_grpo_native_evaluation.py --run-dir {args.run_dir}'
        rec.manifest['model'].update(id='mlx-community/Qwen3.5-4B-MLX-4bit',dtype='native BF16/FP32 and packed 4-bit',device='Apple Metal GPU')
        rec.save()
        rec.freeze_code_and_environment({'scope':'Validation only; no update, test text or API',
            'historical_sha256':sha(historical_path), 'MLX_ENABLE_TF32':'1', 'records':200})
        for name in ('check_grpo_native_evaluation.py','grpo_native_eval.py','run_valid_comparison.py'):
            shutil.copyfile(root/'scripts'/name,rec.root/'inputs'/name)
        tokenizer = AutoTokenizer.from_pretrained(str(model_dir),local_files_only=True,trust_remote_code=False)
        valid = serialize_data(root/'data/prepared/ek2-real-v0.1',tokenizer,'valid')
        rows = [{**r,'prompt_tokens':r['tokens'][:r['prefix']]} for r in valid]
        request, output = rec.root/'inputs/request.local.json', rec.root/'outputs/native.local.json'
        write_json(request,{'model_dir':str(model_dir),'adapter':str(adapter),
            'adapter_sha256':sha(adapter/'adapters.safetensors'),
            'base_sha256':'5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db',
            'rows':rows,'probe':rows[0]})
        with (rec.root/'logs/native.log').open('w') as log:
            subprocess.run([os.sys.executable,str(root/'scripts/grpo_native_eval.py'),'--request',str(request),'--output',str(output)],
                env={**os.environ,'MLX_ENABLE_TF32':'1'},stdout=log,stderr=subprocess.STDOUT,check=True)
        result = json.loads(output.read_text())
        actual = result['rows']
        keys = ('segment_id','group_id','generated_token_ids','raw_text','stop_reason','stop_token_id')
        mismatches = [i+1 for i,(old,new) in enumerate(zip(historical,actual)) if any(old[k]!=new[k] for k in keys)]
        passed = len(historical)==len(actual)==200 and not mismatches
        write_json(rec.root/'outputs/result.json',{'status':'PASS' if passed else 'FAIL','records':len(actual),
            'all_historical_tokens_texts_stop_reproduced':passed,'mismatched_rows':mismatches,
            'fresh_native_reload':result['probe']['reload_greedy_tokens_equal'],
            'base_hash_unchanged':result['base_hash_unchanged'],'training_updates':0,'test_generated':False})
        if not passed:
            raise ValueError('Native evaluation differs from historical SFT outputs')
        rec.event('complete',records=200,exact_token_match=True)
        rec.finish('complete','ALL_200_HISTORICAL_SFT_OUTPUTS_EXACTLY_REPRODUCED')
    except BaseException as error:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc())
        rec.event('failed',error=type(error).__name__,message=str(error))
        rec.finish('failed','NOT_PASSED')
        raise


if __name__ == '__main__':
    main()
