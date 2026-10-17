"""Validate files/decoding evidence without executing inference or editing frozen/raw records."""
import json
import os
from common import ROOT, construct, object_sha, sha, text_sha, read_rows, save, now, compare_ids

os.environ['HF_HUB_OFFLINE'] = '1'


def main():
    from transformers import AutoTokenizer
    plan = json.loads((ROOT / 'frozen/plan.json').read_text())
    freeze = json.loads((ROOT / 'frozen/freeze_manifest.json').read_text())
    checked = []
    for name, spec in freeze['files'].items():
        assert (ROOT / name).stat().st_size == spec['bytes'] and sha(ROOT / name) == spec['sha256'], name
    checked.append('Pre-generation frozen files are unchanged.')
    for source in (ROOT / 'frozen/code').glob('*.py'):
        assert sha(ROOT / 'code' / source.name) == sha(source)
    for name, digest in plan['source_files_sha256'].items():
        assert sha(name) == digest, name
    checked.append('Historical source files and current runner match pre-generation hashes.')
    inputs = {r['record_id']: r for r in read_rows(ROOT / 'frozen/inputs.jsonl')}
    rows = read_rows(ROOT / 'main_results.jsonl')
    history = read_rows(ROOT / 'frozen/historical_baselines.jsonl')
    assert len(rows) == len(inputs) == len({r['record_id'] for r in rows}) == 16
    assert set(inputs) == {r['record_id'] for r in rows}
    eos = set(plan['settings']['eos_token_ids'])
    tokenizers = {f: AutoTokenizer.from_pretrained(spec['local_path'], local_files_only=True) for f, spec in plan['models'].items()}
    row_checks = []
    for r in rows:
        source = inputs[r['record_id']]
        assert all(r[k] == v for k, v in source.items())
        assert r['actual_input'] == construct(r['task_prompt'])[r['condition']]
        assert r['input_sha256'] == text_sha(r['actual_input'])
        assert r['input_ids_sha256'] == object_sha(r['input_ids'])
        tok = tokenizers[r['family']]
        for other in tokenizers.values():
            assert other.encode(r['actual_input'], add_special_tokens=False) == r['input_ids']
        ids = r['generated_token_ids']
        assert len(ids) == r['generated_token_count'] <= 1024
        if r.get('generated_token_ids_sha256'):
            assert r['generated_token_ids_sha256'] == object_sha(ids)
        assert r['output_with_special_tokens'] == tok.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
        assert r['visible_output'] == tok.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        assert r['visible_output_empty'] == (r['visible_output'] == '')
        if r['status'] == 'success':
            assert r['error'] is None
            assert r['actual_device'] == 'mps' and r['actual_dtype'] == 'bfloat16'
            assert r['generation_settings'] == plan['settings']
            assert len(r['raw_logit_trace']) == len(ids)
            for step, t in enumerate(r['raw_logit_trace']):
                assert t['step'] == step and t['token_id'] == ids[step]
                assert t['cache_length_before_selection'] == len(r['input_ids']) + step
                assert t['raw_logit'] == max(t['top2_raw_logits'])
            assert not any(t in eos for t in ids[:-1])
            if r['stop_reason'] == 'eos':
                assert ids[-1] in eos and r['stop_token_id'] == ids[-1]
                assert r['stop_token_text'] == tok.convert_ids_to_tokens(ids[-1])
            else:
                assert r['stop_reason'] == 'max_new_tokens' and len(ids) == 1024
                assert not any(t in eos for t in ids) and r['stop_token_id'] is None
        else:
            assert r['error'] and r['stop_reason'] in ['error', 'model_or_environment_error']
        folder = ROOT / 'records' / r['record_id']
        assert folder.joinpath('input.txt').read_bytes() == r['actual_input'].encode()
        assert folder.joinpath('task_P.txt').read_bytes() == r['task_prompt'].encode()
        assert json.loads(folder.joinpath('input_ids.json').read_text()) == r['input_ids']
        assert json.loads(folder.joinpath('generated_token_ids.json').read_text()) == ids
        assert json.loads(folder.joinpath('metadata.json').read_text()) == r
        assert folder.joinpath('output.visible.txt').read_bytes() == r['visible_output'].encode()
        assert folder.joinpath('output.with_special_tokens.txt').read_bytes() == r['output_with_special_tokens'].encode()
        if r['condition'] in ['A', 'B']:
            variant = f"qwen7b_{r['family']}_{'plain' if r['condition']=='A' else 'chat'}"
            refs = [h for h in history if h['term'] == r['term'] and h['variant'] == variant]
            assert len(refs) == len(r['history_comparisons']) == 2
            for h in refs:
                assert h['prompt'] == r['actual_input'] and h['prompt_token_ids'] == r['input_ids']
                actual = next(c for c in r['history_comparisons'] if c['history_set'] == h['history_set'])
                assert all(actual[k] == v for k, v in compare_ids(ids, h['generated_token_ids']).items())
        row_checks.append({'record_id': r['record_id'], 'evidence_consistent': True, 'generation_status': r['status']})
    checked.append('Exactly 16 unique planned records; full text, IDs, per-record files, caches, stops, history comparisons checked.')
    for f in tokenizers:
        runtime = json.loads((ROOT / 'logs' / f'{f}.runtime.json').read_text())
        assert runtime['device'] == 'mps' and runtime['parameter_dtype'] == 'torch.bfloat16'
        assert runtime['eval'] and runtime['attention_implementation'] == 'sdpa'
        assert runtime['get_output_embeddings_is_lm_head']
    checks = read_rows(ROOT / 'implementation_checks/results.jsonl')
    assert len(checks) == 4 and {c['record_id'] for c in checks} == set(plan['library_check_settings']['cases'])
    for c in checks:
        assert c == json.loads((ROOT / 'implementation_checks' / (c['record_id']+'.json')).read_text())
        if c['status'] == 'ERROR':
            assert c['error']
            continue
        assert len(c['generated_token_ids']) <= 32
        assert c['logits_processor_classes'] == [] and c['input_prefix_unchanged']
        primary = next(r for r in rows if r['record_id'] == c['record_id'])
        assert c['comparison_to_manual_prefix'] == compare_ids(c['generated_token_ids'], primary['generated_token_ids'][:32])
        cfg = c['effective_generation_config']
        assert cfg['do_sample'] is False and cfg['temperature'] == cfg['top_p'] == 1
        assert cfg['top_k'] == 0 and cfg['repetition_penalty'] == cfg['encoder_repetition_penalty'] == 1
        assert cfg['num_beams'] == 1 and cfg['no_repeat_ngram_size'] == 0
        assert cfg['max_new_tokens'] == 32 and set(cfg['eos_token_id']) == eos
        if c['status'] == 'PASS':
            assert c['comparison_to_manual_prefix']['equal'] and c['raw_scores_equal_processed_at_all_steps']
            assert not c['unexplained_difference']
    checked.append('Four separately counted library checks, effective neutral configuration and comparison records validated.')
    release = json.loads((ROOT / 'INFERENCE_RELEASED.json').read_text())
    assert release
    save(ROOT / 'validation.json', {'validated_utc': now(), 'file_and_protocol_consistency': 'PASS',
         'not_a_semantic_or_mechanistic_certification': True, 'checks': checked,
         'frozen_files_checked': len(freeze['files']), 'records': row_checks,
         'library_implementation_statuses': {c['record_id']: c['status'] for c in checks},
         'unexplained_library_divergences': [c['record_id'] for c in checks if c['status'] != 'PASS']})
    print(json.dumps({'file_and_protocol_consistency': 'PASS', 'main_records': 16,
                      'library_statuses': {c['record_id']:c['status'] for c in checks}}, ensure_ascii=False))


if __name__ == '__main__':
    main()
