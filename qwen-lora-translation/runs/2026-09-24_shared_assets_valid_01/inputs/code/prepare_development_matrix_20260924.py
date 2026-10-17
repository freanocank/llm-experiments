#!/usr/bin/env python3
"""Freeze paired 0/1 inputs on the existing 200-row development set only."""
import json
import os
from pathlib import Path
import shutil
import sys

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
from transformers import AutoTokenizer
from final_eval_support import (ROOT, event, file_item, make_prompts, read_jsonl,
    review_assignment, sha, source_words, timestamp, verify_file_list, write_json, write_jsonl)


def prepare():
    run = ROOT/'runs/2026-09-24_shared_assets_valid_01'
    protocol_path = ROOT/'configs/matrix_completion_20260924.json'
    protocol = json.loads(protocol_path.read_text())
    assert protocol['splits'] == {'valid': 200}
    run.mkdir(exist_ok=False)
    for part in ('inputs', 'outputs', 'logs'):
        (run/part).mkdir()
    model_dir = Path.home()/'Models/mlx/Qwen3.5-4B-MLX-4bit'
    if sha(model_dir/'model.safetensors') != protocol['base_sha256']:
        raise ValueError('Base model changed')
    systems, training, sources = {'A': {'adapter': None}}, {}, []
    for arm, folder in protocol['training_runs'].items():
        path = ROOT/folder
        manifest = json.loads((path/'run-manifest.json').read_text())
        assert manifest['status'] == 'complete'
        verify_file_list(ROOT.parent, manifest['inputs']+manifest['outputs'])
        result = json.loads((path/'outputs/result.json').read_text())
        assert result['status'] == 'PASS'
        chosen = (min(result['checkpoints'], key=lambda c: (c['loss'], c['step'])) if arm == 'B'
                  else min(result['checkpoints'], key=lambda c: (c['valid_MetricX'], c['step'])))
        assert (chosen['step'], chosen['path']) == (result['selected_step'], result['selected_adapter'])
        adapter = ROOT/result['selected_adapter']
        assert sha(adapter/'adapters.safetensors') == chosen['sha256']
        if arm == 'B':
            assert chosen['sha256'] == 'bf36514a222eae84c577200b33cf654290eb7d696a74e7c259d719ce1d68f694'
        systems[arm] = {'adapter': str(adapter), 'selected_step': chosen['step'],
            'selection_metric': 'validation_loss' if arm == 'B' else 'MetricX_QE_lower_is_better',
            'files': [file_item(adapter/n, ROOT) for n in ('adapters.safetensors', 'adapter_config.json')]}
        training[arm] = {'run': folder, 'manifest_sha256': sha(path/'run-manifest.json')}
        sources.extend([file_item(path/n, ROOT) for n in ('run-manifest.json', 'outputs/result.json')])
    systems['E'] = {'api': protocol['api']}
    package = ROOT/protocol['dataset']
    assert sha(package/'manifest.json') == protocol['dataset_manifest_sha256']
    # Never enumerate/read the package's final test or challenge references here.
    names = ('canonical/valid.jsonl', 'training/sft/valid.jsonl', 'prompt.json')
    listed = {f['path']: f for f in json.loads((package/'manifest.json').read_text())['files']}
    verify_file_list(package, [listed[n] for n in names])
    sources.extend(file_item(package/n, ROOT) for n in names)
    sources.append(file_item(package/'manifest.json', ROOT))
    for field in ('shared_prompt', 'shared_asset_manifest'):
        assert sha(ROOT/protocol[field]) == protocol[field+'_sha256']
        sources.append(file_item(ROOT/protocol[field], ROOT))
    asset = ROOT/protocol['shared_asset_manifest']
    asset_info = json.loads(asset.read_text())
    verify_file_list(asset.parent, asset_info['files'])
    sources.extend(file_item(asset.parent/f['path'], ROOT) for f in asset_info['files'])
    canonical = read_jsonl(package/'canonical/valid.jsonl')
    exported = read_jsonl(package/'training/sft/valid.jsonl')
    original_prompts = read_jsonl(ROOT/'runs/2026-09-22_valid_ab_01/inputs/prompts.local.jsonl')
    assert len(canonical) == len(exported) == len(original_prompts) == 200
    rows = []
    for row, item, old in zip(canonical, exported, original_prompts):
        assert row['segment_id'] == old['segment_id'] and row['split'] == 'valid'
        messages = item['messages'][:-1]
        assert messages == old['messages']
        rows.append({k: row[k] for k in ('segment_id', 'leakage_group_id', 'source', 'module', 'context')}
                    | {'split': 'valid', 'source_words': source_words(row['source']), 'messages': messages})
    base = json.loads((ROOT/protocol['base_prompt']).read_text())
    shared = json.loads((ROOT/protocol['shared_prompt']).read_text())
    tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True, trust_remote_code=False)
    prompts = make_prompts(rows, base, shared, tokenizer)
    assert [r['tokens'] for r in prompts if r['condition'] == 0] == [r['tokens'] for r in original_prompts]
    assert len({r['group_id'] for r in prompts}) == 21
    write_jsonl(run/'inputs/prompts.local.jsonl', prompts)
    write_json(run/'inputs/review_assignment.local.json', review_assignment(rows, {'valid': 100}))
    write_json(run/'inputs/selected_systems.json', {'frozen_utc': timestamp(), 'systems': systems,
        'training': training, 'model_dir': str(model_dir),
        'model_files': [file_item(p, model_dir) for p in sorted(model_dir.iterdir()) if p.is_file()],
        'scope': protocol['scope'], 'final_test_challenge_read': False})
    shutil.copyfile(protocol_path, run/'inputs/final_protocol.json')
    sources.append(file_item(protocol_path, ROOT))
    code = run/'inputs/code'
    code.mkdir()
    for name in ('prepare_development_matrix_20260924.py', 'run_development_local_20260924.py',
                 'run_final_local.py', 'run_final_deepseek.py', 'run_valid_comparison.py',
                 'run_deepseek_valid.py', 'final_eval_support.py', 'sft_support.py',
                 'analyze_development_matrix_20260924.py', 'analyze_sft_ablation.py',
                 'corpus_rules.py', 'grpo_reward_worker.py'):
        path = ROOT/'scripts'/name
        shutil.copyfile(path, code/name)
        sources.append(file_item(path, ROOT))
    sources = list({f['path']: f for f in sources}.values())
    write_json(run/'inputs/freeze.json', {'utc': timestamp(), 'source_files': sources,
        'prepared_files': [file_item(p, run) for p in sorted((run/'inputs').rglob('*')) if p.is_file()],
        'rows': 200, 'prompts': len(prompts), 'max_prompt_tokens': max(len(p['tokens']) for p in prompts),
        'scope': protocol['scope'], 'condition0_exactly_matches_original_tokens': True,
        'final_test_challenge_read': False, 'references_sent_to_models': False})
    write_json(run/'run-manifest.json', {'run_id': run.name, 'status': 'prepared',
        'scope': protocol['scope'], 'created_utc': timestamp(), 'inputs_sha256': sha(run/'inputs/freeze.json')})
    event(run, 'development_matrix_prepared', rows=200, cells=12, final_test_challenge='NOT_USED')


if __name__ == '__main__':
    prepare()
