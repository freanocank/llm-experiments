#!/usr/bin/env python3
"""Freeze all selected systems, then serialize untouched held-out inputs."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

from transformers import AutoTokenizer
from final_eval_support import (ROOT, event, file_item, make_prompts,
    read_jsonl, review_assignment, sha, timestamp, verify_file_list,
    write_json, write_jsonl)


def prepare(run, model_dir, protocol_path):
    if (run/'inputs/freeze.json').exists():
        raise ValueError('This evaluation attempt has already been prepared')
    protocol = json.loads(protocol_path.read_text())
    queue = ROOT/protocol['training_queue']
    if json.loads((queue/'result.json').read_text())['status'] != 'COMPLETE':
        raise ValueError('All GRPO training and analysis must complete first')
    report = ROOT/protocol['training_analysis']
    analysis = json.loads((report/'analysis-manifest.json').read_text())
    verify_file_list(report, analysis['files'])
    systems = {'A': {'adapter': None}}
    training = {}
    for arm, folder in protocol['training_runs'].items():
        path = ROOT/folder
        manifest = json.loads((path/'run-manifest.json').read_text())
        if manifest['status'] != 'complete':
            raise ValueError('Required training is not complete: '+arm)
        verify_file_list(ROOT.parent, manifest['inputs']+manifest['outputs'])
        result = json.loads((path/'outputs/result.json').read_text())
        if result['status'] != 'PASS':
            raise ValueError('Training technical checks failed: '+arm)
        adapter = ROOT/result['selected_adapter']
        if arm == 'B':
            if sha(adapter/'adapters.safetensors') != 'bf36514a222eae84c577200b33cf654290eb7d696a74e7c259d719ce1d68f694':
                raise ValueError('Original SFT initializer was replaced')
        else:
            chosen = max(result['checkpoints'], key=lambda x: (x['valid_COMET'], -x['step']))
            if (chosen['step'], chosen['path']) != (result['selected_step'], result['selected_adapter']):
                raise ValueError('GRPO checkpoint selection rule differs')
            if sha(adapter/'adapters.safetensors') != chosen['sha256']:
                raise ValueError('Selected GRPO adapter changed')
        systems[arm] = {'adapter': str(adapter), 'selected_step': result['selected_step'],
            'files': [file_item(p, ROOT) for p in sorted(adapter.iterdir()) if p.is_file()]}
        training[arm] = {'run': folder, 'manifest_sha256': sha(path/'run-manifest.json')}
    systems['E'] = {'api': protocol['api']}
    if sha(model_dir/'model.safetensors') != protocol['base_sha256']:
        raise ValueError('Model weights changed')
    model_files = [file_item(p, model_dir) for p in sorted(model_dir.iterdir()) if p.is_file()]
    package = ROOT/protocol['dataset']
    if sha(package/'manifest.json') != protocol['dataset_manifest_sha256']:
        raise ValueError('Data manifest changed')
    manifest = json.loads((package/'manifest.json').read_text())
    verify_file_list(package, manifest['files'])
    for name in ('shared_prompt', 'shared_asset_manifest'):
        if sha(ROOT/protocol[name]) != protocol[name+'_sha256']:
            raise ValueError('Shared project assets changed')
    asset_manifest = json.loads((ROOT/protocol['shared_asset_manifest']).read_text())
    verify_file_list((ROOT/protocol['shared_asset_manifest']).parent, asset_manifest['files'])
    # This artifact is written BEFORE reading any test or challenge text.
    write_json(run/'inputs/selected_systems.json', {'frozen_utc': timestamp(),
        'systems': systems, 'training': training, 'model_dir': str(model_dir),
        'model_files': model_files, 'protocol_sha256': sha(protocol_path),
        'validation_analysis_sha256': sha(report/'analysis-manifest.json'),
        'test_text_consumed_before_selection_freeze': False})
    event(run, 'all_systems_frozen_before_test_access', systems=list(systems))
    shutil.copyfile(protocol_path, run/'inputs/final_protocol.json')
    rows = []
    for split, count in protocol['splits'].items():
        incoming = read_jsonl(package/f'evaluation/{split}.inputs.jsonl')
        if len(incoming) != count:
            raise ValueError('Frozen evaluation count differs')
        rows.extend({**r, 'split': split} for r in incoming)
    if len({r['segment_id'] for r in rows}) != 400:
        raise ValueError('Duplicate final IDs')
    holdout_ids = {r['segment_id'] for r in rows}
    holdout_groups = {r['leakage_group_id'] for r in rows}
    for split in ('train_sft', 'train_grpo', 'valid'):
        other = read_jsonl(ROOT/f'data/splits/ek2-real-v0.1/{split}.ids.jsonl')
        if holdout_ids & {r['segment_id'] for r in other}:
            raise ValueError('Final IDs overlap development')
        if holdout_groups & {r['leakage_group_id'] for r in other}:
            raise ValueError('Final groups overlap development')
    base_prompt = json.loads((ROOT/protocol['base_prompt']).read_text())
    shared_prompt = json.loads((ROOT/protocol['shared_prompt']).read_text())
    tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True, trust_remote_code=False)
    prompts = make_prompts(rows, base_prompt, shared_prompt, tokenizer)
    write_jsonl(run/'inputs/prompts.local.jsonl', prompts)
    write_json(run/'inputs/review_assignment.local.json',
               review_assignment(rows, protocol['human_review']['preselected_rows']))
    code = run/'inputs/code'
    code.mkdir()
    sources = []
    for path in sorted((ROOT/'scripts').glob('*.py')):
        shutil.copyfile(path, code/path.name)
        sources.append(file_item(path, ROOT))
    for name, python in [('policy', sys.executable), ('evaluation', str(ROOT/'.venv-eval/bin/python'))]:
        command = [python, '-c', "from importlib.metadata import distributions; print(''.join(sorted(d.metadata['Name']+'=='+d.version+'\\n' for d in distributions() if d.metadata['Name'])),end='')"]
        (run/f'inputs/{name}_environment.lock.txt').write_text(subprocess.check_output(command, text=True))
    prepared = [file_item(p, run) for p in sorted((run/'inputs').rglob('*')) if p.is_file()]
    write_json(run/'inputs/freeze.json', {'utc': timestamp(), 'source_files': sources,
        'prepared_files': prepared, 'rows': 400, 'prompts': len(prompts),
        'max_prompt_tokens': max(len(p['tokens']) for p in prompts),
        'reference_text_read_during_preparation': False})
    event(run, 'final_inputs_prepared', rows=400, conditions=2,
          max_prompt_tokens=max(len(p['tokens']) for p in prompts))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--model-dir', type=Path, default=Path.home()/'Models/mlx/Qwen3.5-4B-MLX-4bit')
    parser.add_argument('--protocol', type=Path, default=ROOT/'configs/final_evaluation_20260922_v2.json')
    args = parser.parse_args()
    prepare(args.run_dir.resolve(), args.model_dir.resolve(), args.protocol.resolve())
