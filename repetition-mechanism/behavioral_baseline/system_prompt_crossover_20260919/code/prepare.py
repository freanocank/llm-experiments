"""Freeze historical task strings and validate the sixteen exact inputs; no model inference."""
import importlib.metadata
import os
import platform
import shutil
from pathlib import Path
import json
from common import ROOT, REPO, S, CONDITIONS, TERMS, construct, sha, text_sha, object_sha, read_rows, write_rows, save, now

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'


def main():
    import torch
    import transformers
    import psutil
    from transformers import AutoTokenizer
    assert not (ROOT / 'frozen/plan.json').exists(), 'Do not overwrite a frozen batch.'
    assert torch.backends.mps.is_available(), 'MPS is required; do not fall back.'
    assert torch.ones(1, device='mps', dtype=torch.bfloat16).dtype == torch.bfloat16
    torch.mps.empty_cache()
    frozen = ROOT / 'frozen'
    frozen.mkdir(parents=True, exist_ok=True)
    old_root = ROOT.parent / 'experiment'
    frozen_source = old_root / 'frozen/original_8shot.jsonl'
    sources = {
        'original_four_groups': frozen_source,
        'original_publication_source': REPO / 'term-sense-interp/results/article_factorial_20260918/long_examples.jsonl',
        'later_unified_replication': old_root / 'observations.jsonl',
        'original_inputs': old_root / 'frozen/inputs.jsonl',
        'previous_plan': old_root / 'plan.json',
    }
    assert sha(sources['original_publication_source']) == sha(frozen_source)
    history = read_rows(frozen_source)
    later = [r for r in read_rows(sources['later_unified_replication']) if r['shots'] == 8]
    assert len(history) == len(later) == 8
    previous_plan = json.loads(sources['previous_plan'].read_text())
    aliases = json.loads((Path.home() / 'Models/model_paths.json').read_text())['aliases']
    paths = {family: Path(aliases['Qwen2.5-7B' + ('-Instruct' if family == 'instruct' else '')])
             for family in ['base', 'instruct']}
    tokenizers = {k: AutoTokenizer.from_pretrained(v, local_files_only=True) for k, v in paths.items()}
    assert tokenizers['base'].get_vocab() == tokenizers['instruct'].get_vocab()
    eos = [151643, 151645]
    for tok in tokenizers.values():
        for token, expected in [('<|endoftext|>', eos[0]), ('<|im_end|>', eos[1]), ('<|im_start|>', 151644)]:
            assert tok.convert_tokens_to_ids(token) == expected
            assert tok.encode(token, add_special_tokens=False) == [expected]

    history_out = []
    retained = ['record_id', 'variant', 'term', 'sentence', 'task_prompt', 'prompt', 'prompt_token_ids',
                'generated_token_ids', 'gen', 'stop_reason', 'max_new_tokens', 'native_eos_token_ids',
                'common_eos_token_ids', 'common_stop_equivalence_verified']
    for name, rows in [('original_four_groups', history), ('later_unified_replication', later)]:
        for row in rows:
            history_out.append({'history_set': name, 'source_path': str(sources[name]),
                'source_file_sha256': sha(sources[name]), 'source_record_sha256': object_sha(row),
                **{key: row[key] for key in retained if key in row}})
    write_rows(frozen / 'historical_baselines.jsonl', history_out)
    rows, checks = [], []
    for term, sentence in TERMS.items():
        old = [r for r in history if r['term'] == term]
        assert len(old) == 4
        p = old[0]['task_prompt']
        assert all(r['task_prompt'] == p and r['sentence'] == sentence for r in old)
        assert p.endswith(sentence + '\n' + term + '\n翻译成中文是：')
        lines = p.splitlines()
        assert len(lines) == 28 and lines[0] == '把最后给出的那个词翻译成中文，只输出译文，不要解释。'
        assert lines[2:-3:3] == ['kettle', 'plants', 'bus', 'umbrella', 'kitchen', 'library', 'battery', 'sunset']
        (frozen / f'{term}.P.txt').write_bytes(p.encode('utf-8'))
        inputs = construct(p)
        assert inputs['B'].replace(S, '', 1) == inputs['B_empty_system']
        assert inputs['B'].count(S) == 1 and S not in p
        for condition, actual in inputs.items():
            assert actual.count(p) == 1
            expected_starts = 3 if condition.startswith('B') else 0
            expected_ends = 2 if condition.startswith('B') else 0
            assert actual.count('<|im_start|>') == expected_starts
            assert actual.count('<|im_end|>') == expected_ends
            if condition.startswith('B'):
                assert actual.endswith('<|im_end|>\n<|im_start|>assistant\n')
            encoded = {family: tok.encode(actual, add_special_tokens=False) for family, tok in tokenizers.items()}
            assert encoded['base'] == encoded['instruct']
            for family, tok in tokenizers.items():
                assert tok.decode(encoded[family], skip_special_tokens=False, clean_up_tokenization_spaces=False) == actual
                assert encoded[family].count(151644) == expected_starts
                assert encoded[family].count(151645) == expected_ends
                if condition in ['A', 'B']:
                    variant = f"qwen7b_{family}_{'plain' if condition == 'A' else 'chat'}"
                    ref = next(r for r in old if r['variant'] == variant)
                    assert actual == ref['prompt'] and encoded[family] == ref['prompt_token_ids']
                    later_ref = next(r for r in later if r['variant'] == variant and r['term'] == term)
                    assert later_ref['prompt'] == actual and later_ref['prompt_token_ids'] == encoded[family]
                rows.append({'record_id': f'{family}__{term}__{condition}', 'family': family, 'term': term,
                    'sentence': sentence, 'condition': condition, 'main_four_group': condition in ['A', 'B'],
                    'task_prompt': p, 'task_prompt_sha256': text_sha(p), 'actual_input': actual,
                    'input_sha256': text_sha(actual), 'input_ids': encoded[family],
                    'input_ids_sha256': object_sha(encoded[family]), 'input_token_count': len(encoded[family]),
                    'P_character_offset': actual.index(p), 'answer_prefill': None})
            checks.append({'term': term, 'condition': condition, 'input_tokens': len(encoded['base']),
                'same_string_and_ids_across_models': True, 'P_unchanged': True,
                'exact_decode_roundtrip': True, 'message_boundary_counts': [expected_starts, expected_ends],
                'matches_history_when_A_or_B': True if condition in ['A', 'B'] else None})
        tok = tokenizers['instruct']
        for condition, body in [('B', S), ('B_empty_system', '')]:
            messages = [{'role': 'system', 'content': body}, {'role': 'user', 'content': p}]
            rendered = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            assert rendered == inputs[condition], (term, condition)
    rows.sort(key=lambda r: (['base', 'instruct'].index(r['family']), list(TERMS).index(r['term']), CONDITIONS.index(r['condition'])))
    assert len(rows) == len({r['record_id'] for r in rows}) == 16
    write_rows(frozen / 'inputs.jsonl', rows)
    for row in rows:
        folder = ROOT / 'records' / row['record_id']
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'input.txt').write_bytes(row['actual_input'].encode('utf-8'))
        (folder / 'task_P.txt').write_bytes(row['task_prompt'].encode('utf-8'))
        save(folder / 'input_ids.json', row['input_ids'])
        save(folder / 'metadata.json', {**row, 'status': 'planned'})
    save(ROOT / 'input_validation.json', {'status': 'PASS', 'checked_utc': now(), 'records': len(rows),
        'checks': checks, 'eos_token_ids_verified_locally': eos, 'shared_vocab_exactly_equal': True,
        'empty_system_explicitly_rendered_and_verified': True,
        'construction': 'Literal concatenation; chat template used only as an independent equality check.',
        'B_minus_S_equals_B_empty_system': True, 'no_target_answer_prefill': True})

    env = {'recorded_utc': now(), 'python': platform.python_version(), 'platform': platform.platform(),
        'torch': torch.__version__, 'transformers': transformers.__version__, 'device': 'mps', 'dtype': 'bfloat16',
        'memory_total_bytes': psutil.virtual_memory().total, 'memory_available_bytes': psutil.virtual_memory().available,
        'packages': {d.metadata['Name']: d.version for d in importlib.metadata.distributions() if d.metadata.get('Name')},
        'mps_fallback': False, 'threads': 4}
    save(frozen / 'environment.json', env)
    models = {}
    for family, path in paths.items():
        expected = previous_plan['models'][family]['source_model_identity']
        info = {'requested_model': 'Qwen/Qwen2.5-7B' + ('-Instruct' if family == 'instruct' else ''),
            'local_path': str(path), 'resolved_path': str(path.resolve()),
            'revision': path.name if family == 'base' else None,
            'revision_note': 'Base snapshot directory identifies revision; Instruct local copy has no recorded immutable upstream revision.',
            'config_tokenizer_sha256': {}, 'weights': {}, 'historical_identity_checks': {}}
        folder = frozen / 'models' / family
        folder.mkdir(parents=True, exist_ok=True)
        for name, expected_sha in expected['model_config_tokenizer_sha256'].items():
            actual = sha(path / name)
            assert actual == expected_sha, (family, name, 'Identity drift')
            info['config_tokenizer_sha256'][name] = actual
            if name in ['config.json', 'generation_config.json', 'tokenizer_config.json', 'model.safetensors.index.json']:
                shutil.copy2(path / name, folder / name)
        for name, historical in expected['weight_file_stats'].items():
            weight = path / name
            stat = weight.stat()
            assert [stat.st_size, stat.st_mtime_ns] == historical[1:], (family, name, 'Historical weight stats changed')
            print(json.dumps({'event': 'hashing_weight', 'family': family, 'file': name}, ensure_ascii=False), flush=True)
            info['weights'][name] = {'bytes': stat.st_size, 'mtime_ns': stat.st_mtime_ns, 'sha256': sha(weight)}
        info['historical_identity_checks'] = {'config_and_tokenizer_hashes_equal': True,
            'weight_sizes_and_mtimes_equal': True, 'old_weight_sha256_available': False,
            'weight_sha256_computed_for_this_batch': True, 'relocated_paths_expected': True}
        save(folder / 'identity.json', info)
        models[family] = info
    old_scripts = {
        'behavior_prepare.py': old_root / 'prepare.py', 'behavior_run.py': old_root / 'run.py',
        'replication_decoder.py': REPO / 'term-sense-interp/results/replication_20260918/code/run.py',
        'longgen.py': REPO / 'term-sense-interp/results/article_longgen_20260918/code/run_longgen.py',
        'base_chat.py': REPO / 'term-sense-interp/results/article_factorial_20260918/code/run_base_chat.py',
    }
    (frozen / 'old_code').mkdir(exist_ok=True)
    for name, source in old_scripts.items():
        shutil.copy2(source, frozen / 'old_code' / name)
    library_files = {
        'qwen2_modeling.py': Path(transformers.__file__).parent / 'models/qwen2/modeling_qwen2.py',
        'generation_utils.py': Path(transformers.__file__).parent / 'generation/utils.py',
        'generation_configuration.py': Path(transformers.__file__).parent / 'generation/configuration_utils.py'}
    (frozen / 'library_code').mkdir(exist_ok=True)
    for name, source in library_files.items():
        shutil.copy2(source, frozen / 'library_code' / name)
    plan = {'run_id': ROOT.name, 'frozen_utc': now(), 'expected_main_records': 16,
        'expected_library_checks': 4, 'conditions': CONDITIONS, 'tasks': TERMS, 'S': S,
        'P_source': str(frozen_source), 'source_files_sha256': {str(v): sha(v) for v in sources.values()},
        'models': models, 'settings': {'device': 'mps', 'dtype': 'bfloat16', 'attn_implementation': 'sdpa',
            'threads': 4, 'eval': True, 'max_new_tokens': 1024, 'eos_token_ids': eos,
            'add_special_tokens': False, 'clean_up_tokenization_spaces': False, 'fresh_cache_per_record': True,
            'decoding': 'argmax of unmodified full-vocabulary logits; no sampling, filtering, penalty, template application, newline or repetition stop'},
        'library_check_settings': {'cases': ['base__craft__A', 'base__craft__B', 'instruct__craft__A', 'instruct__craft__B'],
            'max_new_tokens': 32, 'fresh_neutral_model_generation_config': True,
            'empty_logits_processor_list_required': True, 'scores_equal_raw_logits_required': True,
            'keep_first_divergence_and_scores': True},
        'analysis': {'original_four_groups_first': True,
            'within_model_task_pairs': [['A','A_plus_S'], ['B_empty_system','B'], ['A','B_empty_system'], ['A_plus_S','B']],
            'semantic_judge': 'Agent non-independent initial review; uncertain is permitted',
            'repeat_evidence': 'Exact adjacent token units, periods 1..256, at least 3 copies; also inspect full visible text.',
            'main_denominator_includes_failures': 16, 'maximum_article_candidate_sets': 2},
        'boundaries': ['Two fixed tasks; no population inference.', 'S is this exact body, not the existence or usefulness of a system role.',
            'Message structure is manipulated as a bundle, not one marker.', 'Behavioral comparisons are not internal mechanism proofs.',
            'Shorter output is not automatically better.', 'No article edits or automatic experiment expansion.',
            'Do not discard discrepancies or stop merely because historical reproduction fails.']}
    save(frozen / 'plan.json', plan)
    (frozen / 'code').mkdir(exist_ok=True)
    for path in sorted((ROOT / 'code').glob('*.py')):
        shutil.copy2(path, frozen / 'code' / path.name)
    save(frozen / 'freeze_manifest.json', {'frozen_utc': now(), 'files': {
        p.relative_to(ROOT).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(frozen.rglob('*')) if p.is_file() and p.name != 'freeze_manifest.json'}})
    save(ROOT / 'status.json', {'status': 'prepared', 'main_expected': 16, 'main_recorded': 0, 'checks_expected': 4,
        'input_validation': 'PASS', 'prepared_utc': now()})
    print('PREPARED 16 exact inputs; no model inference yet.', flush=True)


if __name__ == '__main__':
    main()
