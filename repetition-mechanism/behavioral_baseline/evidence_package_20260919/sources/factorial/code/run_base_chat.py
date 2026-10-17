"""Complete the missing Base/chat cell with shared token-level stopping rules."""
from pathlib import Path
from datetime import datetime, timezone
import gc
import hashlib
import importlib.util
import json
import os
import time

os.environ.setdefault('PYTORCH_MPS_HIGH_WATERMARK_RATIO', '0.95')
os.environ.setdefault('PYTORCH_MPS_LOW_WATERMARK_RATIO', '0.75')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
OUT = Path(__file__).resolve().parents[1]
PLAN = json.loads((OUT / 'plan.json').read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_status(state, **extra):
    data = {'status': state, 'pid': os.getpid(), 'updated_utc': datetime.now(timezone.utc).isoformat(), **extra}
    temporary = OUT / 'status.json.tmp'
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(OUT / 'status.json')


def main():
    # Let the original six-case run release its model before loading another copy.
    save_status('waiting_for_six_case_run')
    prior_status = Path(PLAN['six_long_run']) / 'status.json'
    while True:
        status = json.loads(prior_status.read_text())
        if status['status'] == 'complete':
            break
        if status['status'] == 'failed':
            raise RuntimeError('Six-case run failed; inspect before completing the design.')
        time.sleep(10)

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(4)
    assert sha(PLAN['original_decoder']) == PLAN['original_decoder_sha256']
    frozen = OUT / 'frozen/base_chat.jsonl'
    assert sha(frozen) == PLAN['frozen_sha256']
    destination = OUT / 'base_chat_observations.jsonl'
    if destination.exists():
        raise RuntimeError('Output exists; inspect before rerunning.')
    spec = importlib.util.spec_from_file_location('factorial_original_decoder', PLAN['original_decoder'])
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    model_path = Path(PLAN['model_path'])
    for name, expected in PLAN['source_model_identity']['model_config_tokenizer_sha256'].items():
        assert sha(model_path / name) == expected, name
    for name, (resolved, size, modified) in PLAN['source_model_identity']['weight_file_stats'].items():
        f = model_path / name
        assert str(f.resolve()) == resolved and f.stat().st_size == size and f.stat().st_mtime_ns == modified
    records = [json.loads(line) for line in frozen.read_text().splitlines()]
    selected = {'craft__game_s0_everyday', 'support__game_s0_everyday'}
    records.sort(key=lambda r: (r['record_id'] not in selected, r['record_id']))
    started = time.time()
    completed = 0
    save_status('loading_model', expected=120, completed=0)
    print('Loading Base for the shared chat input', flush=True)
    tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
    assert tok.convert_tokens_to_ids('<|endoftext|>') == 151643
    assert tok.convert_tokens_to_ids('<|im_end|>') == 151645
    model = AutoModelForCausalLM.from_pretrained(model_path, dtype=torch.bfloat16,
        local_files_only=True, low_cpu_mem_usage=True).to('mps').eval()
    decoder = original.Decoder(model, tok, 'mps', 25, 32, profile_layers=False)
    native_eos = sorted(decoder.eos)
    decoder.eos = set(PLAN['common_eos_token_ids'])
    try:
        for reference in records:
            maximum = 1024 if reference['record_id'] in selected else 32
            decoder.max_new = maximum
            tick = time.time()
            save_status('generating', completed=completed, expected=120,
                        record_id=reference['record_id'], max_new_tokens=maximum)
            row, capture = decoder.generate(reference)
            assert row['prompt_token_ids'] == reference['prompt_token_ids'], 'Inputs differ between Base and Instruct.'
            row.update(variant='qwen7b_base_chat', model_path=str(model_path), max_new_tokens=maximum,
                common_eos_token_ids=sorted(decoder.eos), original_native_eos_token_ids=native_eos,
                same_input_tokens_as_instruct_chat=True, elapsed_seconds=round(time.time()-tick, 3))
            with destination.open('a') as stream:
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')
            completed += 1
            print(json.dumps({'completed':completed,'record_id':row['record_id'],
                'tokens':len(row['generated_token_ids']),'stop':row['stop_reason'],
                'first_line':row['gen_first_line'],'seconds':row['elapsed_seconds']},ensure_ascii=False),flush=True)
            del row, capture
            gc.collect()
            torch.mps.empty_cache()
        save_status('complete', completed=completed, expected=120, output_sha256=sha(destination),
                    elapsed_seconds=round(time.time()-started, 3), entrypoint_sha256=sha(__file__))
        print('COMPLETE 120/120',flush=True)
    except Exception as exc:
        save_status('failed', completed=completed, error=type(exc).__name__+': '+str(exc))
        raise


if __name__ == '__main__':
    main()
