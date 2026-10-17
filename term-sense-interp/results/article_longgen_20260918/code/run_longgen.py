"""Extend six saved examples using the unchanged, verified experiment decoder."""
from pathlib import Path
import gc
import hashlib
import importlib.util
import json
import os
import sys
import time
from datetime import datetime, timezone

os.environ.setdefault('PYTORCH_MPS_HIGH_WATERMARK_RATIO', '0.95')
os.environ.setdefault('PYTORCH_MPS_LOW_WATERMARK_RATIO', '0.75')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')

OUT = Path(__file__).resolve().parents[1]
PLAN = json.loads((OUT / 'plan.json').read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(4)
    assert digest(PLAN['decoder_source']) == PLAN['decoder_source_sha256']
    root = Path(PLAN['decoder_source']).parents[3]
    for name, expected in PLAN['helpers_sha256'].items():
        assert digest(root / 'scripts' / name) == expected, name
    spec = importlib.util.spec_from_file_location('article_original_decoder', PLAN['decoder_source'])
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    destination = OUT / 'observations.jsonl'
    if destination.exists():
        raise RuntimeError('Output exists; inspect it rather than overwriting or silently resuming.')
    started = time.time()
    completed = []
    status = {'status': 'preflight', 'pid': os.getpid(), 'completed': 0, 'expected': 6,
              'max_new_tokens': PLAN['max_new_tokens'], 'torch': torch.__version__,
              'transformers': transformers.__version__, 'entrypoint_sha256': digest(__file__),
              'plan_sha256': digest(OUT / 'plan.json'), 'started_utc': datetime.now(timezone.utc).isoformat()}

    def save_status(state, **extra):
        status.update(status=state, completed=len(completed), elapsed_seconds=round(time.time()-started, 2),
                      updated_utc=datetime.now(timezone.utc).isoformat(), **extra)
        write_json(OUT / 'status.json', status)

    try:
        for family, variants in [('base', ['qwen7b_base_plain']),
                                 ('instruct', ['qwen7b_instruct_plain', 'qwen7b_instruct_chat'])]:
            info = PLAN['variants'][variants[0]]
            model_path = Path(info['model_path'])
            for name, expected in info['source_model_identity']['model_config_tokenizer_sha256'].items():
                assert digest(model_path / name) == expected, name
            for name, (resolved, size, modified) in info['source_model_identity']['weight_file_stats'].items():
                f = model_path / name
                assert str(f.resolve()) == resolved and f.stat().st_size == size and f.stat().st_mtime_ns == modified, name
            save_status('loading_model', model_family=family)
            print('Loading', family, str(model_path), flush=True)
            tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
            model = AutoModelForCausalLM.from_pretrained(model_path, dtype=torch.bfloat16,
                local_files_only=True, low_cpu_mem_usage=True).to('mps').eval()
            decoder = original.Decoder(model, tok, 'mps', 25, PLAN['max_new_tokens'], profile_layers=False)

            for variant in variants:
                source = PLAN['variants'][variant]
                assert source['model_path'] == str(model_path)
                assert digest(source['frozen_path']) == source['frozen_sha256']
                records = [json.loads(line) for line in Path(source['frozen_path']).read_text().splitlines()]
                for saved in records:
                    case_started = time.time()
                    save_status('generating', variant=variant, record_id=saved['record_id'])
                    print('Generating', variant, saved['record_id'], flush=True)
                    audits = []
                    steps_seen = [0]

                    def audit_head(module, inputs, output):
                        step = steps_seen[0]
                        steps_seen[0] += 1
                        if step >= 8:
                            return
                        logits = output[0].detach().float().cpu()
                        logprobs = logits.log_softmax(dim=-1)
                        values, indices = logits.topk(5)
                        watch = sorted(decoder.eos | {198})
                        audits.append({'step': step,
                            'top5': [{'token_id': int(i), 'token': tok.decode([int(i)]),
                                      'probability': float(logprobs[i].exp())} for i in indices],
                            'watched': [{'token_id': i, 'token': tok.decode([i]),
                                         'probability': float(logprobs[i].exp()),
                                         'rank': int((logits > logits[i]).sum())+1} for i in watch]})

                    handle = model.lm_head.register_forward_hook(audit_head)
                    try:
                        result, capture = decoder.generate(saved)
                    finally:
                        handle.remove()
                    assert result['prompt_token_ids'] == saved['prompt_token_ids']
                    n = len(saved['generated_token_ids'])
                    prefix_equal = result['generated_token_ids'][:n] == saved['generated_token_ids']
                    result.update(variant=variant, max_new_tokens=PLAN['max_new_tokens'],
                        original_max_new_tokens=32, original_stop_reason=saved['stop_reason'],
                        original_output_token_count=n, original_prefix_equal=prefix_equal,
                        native_eos_token_ids=sorted(decoder.eos), early_next_token_audits=audits,
                        model_path=str(model_path), source_sha256=source['source_sha256'],
                        elapsed_seconds=round(time.time()-case_started, 3))
                    with destination.open('a') as stream:
                        stream.write(json.dumps(result, ensure_ascii=False)+'\n')
                    completed.append({'variant': variant, 'record_id': saved['record_id'],
                        'token_count': len(result['generated_token_ids']), 'stop_reason': result['stop_reason'],
                        'prefix_equal': prefix_equal, 'seconds': result['elapsed_seconds']})
                    print(json.dumps(completed[-1], ensure_ascii=False), flush=True)
                    save_status('running', cases=completed)
                    if not prefix_equal:
                        raise RuntimeError('Output no longer exactly extends the saved run; inspect before using.')
                    del capture, result, audits
                    gc.collect()
                    torch.mps.empty_cache()
            del decoder, model, tok
            gc.collect()
            torch.mps.empty_cache()
        save_status('complete', cases=completed, output_sha256=digest(destination))
        print('COMPLETE 6/6', flush=True)
    except Exception as exc:
        save_status('failed', error=type(exc).__name__+': '+str(exc), cases=completed)
        raise


if __name__ == '__main__':
    main()
