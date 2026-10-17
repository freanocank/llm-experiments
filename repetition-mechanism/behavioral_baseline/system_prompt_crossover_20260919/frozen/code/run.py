"""Execute only 16 frozen main generations and four <=32-token library checks."""
import os
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_PROGRESS_BARS'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
os.environ['PYTORCH_ENABLE_MPS_FALLBACK'] = '0'
os.environ['PYTORCH_MPS_HIGH_WATERMARK_RATIO'] = '0.95'
os.environ['PYTORCH_MPS_LOW_WATERMARK_RATIO'] = '0.75'

import copy
import gc
import json
from pathlib import Path
import time
import traceback
from common import ROOT, sha, text_sha, object_sha, read_rows, write_rows, save, now, compare_ids


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig
    torch.set_num_threads(4)
    torch.manual_seed(0)
    assert torch.backends.mps.is_available()
    plan = json.loads((ROOT / 'frozen/plan.json').read_text())
    freeze = json.loads((ROOT / 'frozen/freeze_manifest.json').read_text())
    for name, record in freeze['files'].items():
        assert sha(ROOT / name) == record['sha256'], name
    for path in (ROOT / 'frozen/code').glob('*.py'):
        assert sha(ROOT / 'code' / path.name) == sha(path)
    assert not (ROOT / 'main_results.jsonl').exists(), 'No overwrite or silent resume.'
    assert plan['settings']['device'] == 'mps' and plan['settings']['dtype'] == 'bfloat16'
    expected_environment = json.loads((ROOT / 'frozen/environment.json').read_text())
    assert torch.__version__ == expected_environment['torch'] and transformers.__version__ == expected_environment['transformers']
    inputs = read_rows(ROOT / 'frozen/inputs.jsonl')
    history = read_rows(ROOT / 'frozen/historical_baselines.jsonl')
    eos = set(plan['settings']['eos_token_ids'])
    started = time.monotonic()
    results, checks = [], []
    (ROOT / 'logs').mkdir(exist_ok=True)
    (ROOT / 'implementation_checks').mkdir(exist_ok=True)

    def status(stage, **extra):
        save(ROOT / 'status.json', {'status': stage, 'pid': os.getpid(), 'updated_utc': now(),
            'main_expected': 16, 'main_recorded': len(results), 'main_success': sum(r['status'] == 'success' for r in results),
            'checks_expected': 4, 'checks_recorded': len(checks), 'elapsed_seconds': round(time.monotonic()-started, 3),
            'completed': [{k:r.get(k) for k in ['record_id','status','generated_token_count','stop_reason']} for r in results], **extra})

    @torch.inference_mode()
    def manual(model, tok, row):
        generated, trace, prefix_logits = [], [], []
        state = None
        result_status, error, stop = 'success', None, 'max_new_tokens'
        check_case = row['record_id'] in plan['library_check_settings']['cases']
        try:
            ids = tok.encode(row['actual_input'], add_special_tokens=False)
            assert ids == row['input_ids']
            assert not model.training
            # Fresh prefill, no incoming cache, no hooks, no layer readouts or substitutions.
            state = model.model(input_ids=torch.tensor([ids], dtype=torch.long, device='mps'),
                                use_cache=True, return_dict=True)
            for step in range(1024):
                assert state.past_key_values.get_seq_length() == len(ids) + step
                logits = model.lm_head(state.last_hidden_state[:, -1, :])[0].float().cpu()
                if not torch.isfinite(logits).all():
                    raise ValueError('Non-finite raw logits; do not repair or mask.')
                token = int(logits.argmax())
                # The second score is diagnostic only; selection used the full unmodified vocabulary.
                top = torch.topk(logits, 2)
                trace.append({'step': step, 'token_id': token, 'raw_logit': float(logits[token]),
                    'top2_ids': top.indices.tolist(), 'top2_raw_logits': top.values.tolist(),
                    'cache_length_before_selection': state.past_key_values.get_seq_length()})
                if check_case and step < 32:
                    prefix_logits.append(logits.clone())
                generated.append(token)
                del logits
                if token in eos:
                    stop = 'eos'
                    break
                if step == 1023:
                    break
                cache = state.past_key_values
                state = None
                state = model.model(input_ids=torch.tensor([[token]], dtype=torch.long, device='mps'),
                                    past_key_values=cache, use_cache=True, return_dict=True)
                del cache
                if (step + 1) % 64 == 0:
                    status('generating', record_id=row['record_id'], generated_so_far=len(generated))
        except Exception as exc:
            result_status, stop = 'failed', 'error'
            error = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
        finally:
            if state is not None:
                del state
        output = tok.decode(generated, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        with_special = tok.decode(generated, skip_special_tokens=False, clean_up_tokenization_spaces=False)
        result = {**row, 'status': result_status, 'generated_token_ids': generated,
            'generated_token_ids_sha256': object_sha(generated), 'output_with_special_tokens': with_special,
            'visible_output': output, 'generated_token_count': len(generated), 'stop_reason': stop,
            'stop_token_id': generated[-1] if stop == 'eos' else None,
            'stop_token_text': tok.convert_ids_to_tokens(generated[-1]) if stop == 'eos' else None,
            'visible_output_empty': output == '', 'error': error, 'raw_logit_trace': trace,
            'generation_settings': plan['settings'], 'model_identity': plan['models'][row['family']],
            'environment_file': 'frozen/environment.json', 'actual_device': 'mps', 'actual_dtype': 'bfloat16',
            'history_comparisons': []}
        if row['condition'] in ['A', 'B']:
            variant = f"qwen7b_{row['family']}_{'plain' if row['condition']=='A' else 'chat'}"
            for ref in history:
                if ref['variant'] == variant and ref['term'] == row['term']:
                    assert ref['prompt'] == row['actual_input'] and ref['prompt_token_ids'] == row['input_ids']
                    result['history_comparisons'].append({'history_set': ref['history_set'],
                        'source_file_sha256': ref['source_file_sha256'], 'same_input_string_and_ids': True,
                        'previous_stop_reason': ref['stop_reason'], **compare_ids(generated, ref['generated_token_ids'])})
        return result, prefix_logits

    def neutral_config():
        values = GenerationConfig._get_default_generation_params()
        values.update(max_new_tokens=32, max_length=20, min_length=0, min_new_tokens=0,
            do_sample=False, num_beams=1, num_return_sequences=1, temperature=1.0, top_k=0, top_p=1.0,
            typical_p=1.0, min_p=None, top_h=None, repetition_penalty=1.0, encoder_repetition_penalty=1.0,
            length_penalty=1.0, no_repeat_ngram_size=0, encoder_no_repeat_ngram_size=0,
            eos_token_id=sorted(eos), pad_token_id=151643, bos_token_id=None,
            use_cache=True, cache_implementation='dynamic', token_healing=False,
            output_hidden_states=False, output_attentions=False, output_scores=True, output_logits=True,
            return_dict_in_generate=True, disable_compile=True, guidance_scale=None, sequence_bias=None,
            watermarking_config=None, forced_bos_token_id=None, forced_eos_token_id=None,
            suppress_tokens=None, begin_suppress_tokens=None, bad_words_ids=None,
            renormalize_logits=False, remove_invalid_values=False, stop_strings=None,
            exponential_decay_length_penalty=None)
        return GenerationConfig(**values)

    @torch.inference_mode()
    def library_check(model, tok, row, primary, manual_logits):
        begin = time.monotonic()
        cfg = neutral_config()
        # Transformers 5.17 fills None fields from model.generation_config even when cfg is supplied.
        # Replace that fallback with a fresh neutral config, never the repository defaults.
        model.generation_config = copy.deepcopy(cfg)
        ids = torch.tensor([row['input_ids']], dtype=torch.long, device='mps')
        mask = torch.ones_like(ids)
        prepared, _ = model._prepare_generation_config(cfg)
        effective_public = prepared.to_dict()
        model._prepare_special_tokens(prepared, kwargs_has_attention_mask=True, device=ids.device)
        processors = model._get_logits_processor(generation_config=prepared, input_ids_seq_length=ids.shape[1],
            encoder_input_ids=ids, device=ids.device, model_kwargs={'attention_mask': mask})
        assert len(processors) == 0, [type(p).__name__ for p in processors]
        result = model.generate(input_ids=ids, attention_mask=mask, generation_config=cfg)
        sequence = result.sequences[0].tolist()
        assert sequence[:len(row['input_ids'])] == row['input_ids'], 'Library modified the input prefix.'
        new_ids = sequence[len(row['input_ids']):]
        assert len(new_ids) <= 32
        assert len(result.logits) == len(result.scores) == len(new_ids)
        expected = primary['generated_token_ids'][:32]
        comparison = compare_ids(new_ids, expected)
        step_scores = []
        raw_vs_processed_equal = True
        first = comparison['first_difference_zero_based']
        common_limit = min(len(manual_logits), len(new_ids), (first + 1) if first is not None else 32)
        for step, token in enumerate(new_ids):
            raw = result.logits[step][0].float().cpu()
            processed = result.scores[step][0].float().cpu()
            same = torch.equal(raw, processed)
            raw_vs_processed_equal &= same
            assert int(raw.argmax()) == token, 'Library selection was not the raw argmax.'
            item = {'step': step, 'library_token_id': token, 'library_selected_raw_logit': float(raw[token]),
                'processed_equals_raw': same, 'processed_vs_raw_max_abs': float((raw-processed).abs().max()),
                'same_prefix_for_score_comparison': step < common_limit}
            if step < common_limit:
                manual_raw = manual_logits[step]
                manual_token = expected[step]
                item.update(manual_token_id=manual_token, manual_selected_raw_logit=float(manual_raw[manual_token]),
                    manual_score_of_library_token=float(manual_raw[token]),
                    library_score_of_manual_token=float(raw[manual_token]),
                    manual_vs_library_logits_max_abs=float((manual_raw-raw).abs().max()))
            step_scores.append(item)
        outcome = {'record_id': row['record_id'], 'kind': 'implementation_check_not_main',
            'status': 'PASS' if comparison['equal'] and raw_vs_processed_equal else 'MISMATCH',
            'maximum_new_tokens': 32, 'generated_token_ids': new_ids,
            'output_with_special_tokens': tok.decode(new_ids, skip_special_tokens=False, clean_up_tokenization_spaces=False),
            'visible_output': tok.decode(new_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False),
            'stop_reason': 'eos' if new_ids and new_ids[-1] in eos else 'max_new_tokens',
            'stop_token_id': new_ids[-1] if new_ids and new_ids[-1] in eos else None,
            'input_prefix_unchanged': True, 'new_cache': True, 'logits_processor_classes': [],
            'raw_scores_equal_processed_at_all_steps': raw_vs_processed_equal,
            'comparison_to_manual_prefix': comparison, 'score_comparisons': step_scores,
            'effective_generation_config': effective_public, 'elapsed_seconds': round(time.monotonic()-begin,3),
            'unexplained_difference': not comparison['equal']}
        del result
        return outcome

    def record_result(result):
        folder = ROOT / 'records' / result['record_id']
        save(folder / 'generated_token_ids.json', result['generated_token_ids'])
        (folder / 'output.with_special_tokens.txt').write_bytes(result['output_with_special_tokens'].encode())
        (folder / 'output.visible.txt').write_bytes(result['visible_output'].encode())
        save(folder / 'metadata.json', result)
        with (ROOT / 'main_results.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps(result, ensure_ascii=False)+'\n')
            f.flush()
            os.fsync(f.fileno())
        results.append(result)
        print(json.dumps({k:result.get(k) for k in ['record_id','status','generated_token_count','stop_reason','elapsed_seconds']},ensure_ascii=False),flush=True)
        status('running')

    status('starting')
    for family in ['base', 'instruct']:
        model, tok, runtime = None, None, None
        selected = [r for r in inputs if r['family'] == family]
        try:
            info = plan['models'][family]
            path = Path(info['local_path'])
            for name, digest in info['config_tokenizer_sha256'].items():
                assert sha(path/name) == digest, (family, name)
            for name, record in info['weights'].items():
                stat = (path/name).stat()
                assert stat.st_size == record['bytes'] and stat.st_mtime_ns == record['mtime_ns']
            status('loading_model', family=family)
            print('LOADING ' + family, flush=True)
            tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
            model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16,
                attn_implementation='sdpa', local_files_only=True, low_cpu_mem_usage=True).to('mps').eval()
            assert {str(p.dtype) for p in model.parameters()} == {'torch.bfloat16'}
            assert {p.device.type for p in model.parameters()} == {'mps'}
            assert not any(module.training for module in model.modules())
            assert model.config._attn_implementation == 'sdpa'
            assert getattr(model.config, 'quantization_config', None) is None
            runtime = {'loaded_utc': now(), 'family': family, 'class': type(model).__name__,
                'model_config': model.config.to_dict(), 'loaded_generation_defaults_not_used_for_main': model.generation_config.to_dict(),
                'parameter_dtype': 'torch.bfloat16', 'device': 'mps', 'eval': True,
                'attention_implementation': model.config._attn_implementation,
                'output_head': type(model.get_output_embeddings()).__name__,
                'get_output_embeddings_is_lm_head': model.get_output_embeddings() is model.lm_head}
            save(ROOT / 'logs' / f'{family}.runtime.json', runtime)
            for row in selected:
                tick = time.monotonic()
                status('generating', record_id=row['record_id'], family=family)
                result, score_prefix = manual(model, tok, row)
                result['elapsed_seconds'] = round(time.monotonic()-tick, 3)
                result['runtime_manifest'] = f'logs/{family}.runtime.json'
                record_result(result)
                if row['record_id'] in plan['library_check_settings']['cases']:
                    status('implementation_check', record_id=row['record_id'])
                    try:
                        check = library_check(model, tok, row, result, score_prefix)
                    except Exception as exc:
                        check = {'record_id': row['record_id'], 'kind': 'implementation_check_not_main',
                            'status': 'ERROR', 'error': type(exc).__name__+': '+str(exc), 'traceback': traceback.format_exc()}
                    checks.append(check)
                    save(ROOT / 'implementation_checks' / (row['record_id']+'.json'), check)
                    write_rows(ROOT / 'implementation_checks/results.jsonl', checks)
                    print(json.dumps({'implementation_check': row['record_id'], 'status': check['status']},ensure_ascii=False),flush=True)
                del score_prefix, result
                gc.collect()
                torch.mps.empty_cache()
        except Exception as exc:
            error = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
            save(ROOT / 'logs' / f'{family}.fatal_error.json', error)
            recorded = {r['record_id'] for r in results}
            for row in selected:
                if row['record_id'] in recorded:
                    continue
                record_result({**row, 'status': 'failed', 'generated_token_ids': [],
                    'output_with_special_tokens': '', 'visible_output': '', 'generated_token_count': 0,
                    'stop_reason': 'model_or_environment_error', 'stop_token_id': None, 'stop_token_text': None,
                    'visible_output_empty': True, 'error': error, 'raw_logit_trace': [],
                    'model_identity': plan['models'][family], 'generation_settings': plan['settings'],
                    'history_comparisons': [], 'elapsed_seconds': None})
            checked = {r['record_id'] for r in checks}
            for row in selected:
                if row['record_id'] in plan['library_check_settings']['cases'] and row['record_id'] not in checked:
                    check = {'record_id':row['record_id'], 'kind':'implementation_check_not_main',
                             'status':'NOT_RUN_MODEL_ERROR', 'error':error}
                    checks.append(check)
                    save(ROOT/'implementation_checks'/(row['record_id']+'.json'),check)
            write_rows(ROOT/'implementation_checks/results.jsonl',checks)
        finally:
            if model is not None:
                del model
            if tok is not None:
                del tok
            gc.collect()
            torch.mps.empty_cache()
    assert len(results) == len({r['record_id'] for r in results}) == 16
    assert len(checks) == 4
    final_status = 'complete' if all(r['status']=='success' for r in results) else 'complete_with_failures'
    status(final_status, main_results_sha256=sha(ROOT/'main_results.jsonl'))
    save(ROOT/'INFERENCE_RELEASED.json', {'released':True, 'released_utc':now(), 'main_records':16,
        'implementation_checks':4, 'status':final_status})
    print('COMPLETE: 16 main records; 4 separate implementation checks; models released.',flush=True)


if __name__ == '__main__':
    main()
