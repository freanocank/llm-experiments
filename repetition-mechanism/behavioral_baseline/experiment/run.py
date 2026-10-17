"""Output-only decoder; same cached greedy computation as the original run."""
from pathlib import Path
from datetime import datetime, timezone
import gc
import hashlib
import json
import os
import platform
import time

os.environ.setdefault('PYTORCH_MPS_HIGH_WATERMARK_RATIO', '0.95')
os.environ.setdefault('PYTORCH_MPS_LOW_WATERMARK_RATIO', '0.75')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
OUT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(4)
    torch.manual_seed(0)
    plan = json.loads((OUT / 'plan.json').read_text())
    for name, digest in plan['code_sha256'].items():
        assert sha(OUT / name) == digest, name
    for name, digest in plan['frozen_sha256'].items():
        assert sha(OUT / 'frozen' / name) == digest, name
    rows = [json.loads(x) for x in (OUT / 'frozen/inputs.jsonl').read_text().splitlines()]
    old = [json.loads(x) for x in (OUT / 'frozen/original_8shot.jsonl').read_text().splitlines()]
    baselines = {(r['variant'], r['term']): r for r in old}
    destination = OUT / 'observations.jsonl'
    if destination.exists():
        raise RuntimeError('Output exists; refuse overwrite or silent resume.')
    eos = set(plan['settings']['common_eos_token_ids'])
    started = time.time()
    completed = []
    status = dict(pid=os.getpid(), expected=len(rows), completed=0,
        started_utc=datetime.now(timezone.utc).isoformat(), plan_sha256=sha(OUT / 'plan.json'),
        torch=torch.__version__, transformers=transformers.__version__, platform=platform.platform(),
        entrypoint_sha256=sha(__file__))

    def save(state, **extra):
        status.update(status=state, completed=len(completed), cases=completed,
            updated_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=round(time.time()-started, 3), **extra)
        write_json(OUT / 'status.json', status)

    @torch.inference_mode()
    def generate(model, tok, record):
        ids = tok(record['prompt'], add_special_tokens=False)['input_ids']
        assert ids == record['prompt_token_ids']
        state = model.model(input_ids=torch.tensor([ids], device='mps'), use_cache=True, return_dict=True)
        generated, trace = [], []
        stop = 'max_new_tokens'
        for step in range(plan['settings']['max_new_tokens']):
            logits = model.lm_head(state.last_hidden_state[:, -1, :])[0].float().cpu()
            if not torch.isfinite(logits).all():
                raise ValueError('Non-finite output logits')
            token_id = int(logits.argmax())
            chosen = float(logits[token_id])
            trace.append(dict(step=step, token_id=token_id, token=tok.decode([token_id]),
                raw_logit=chosen, logprob=float(chosen-torch.logsumexp(logits, dim=0))))
            generated.append(token_id)
            del logits
            if token_id in eos:
                stop = 'eos'
                break
            if step + 1 == plan['settings']['max_new_tokens']:
                break
            cache = state.past_key_values
            del state
            state = model.model(input_ids=torch.tensor([[token_id]], device='mps'),
                past_key_values=cache, use_cache=True, return_dict=True)
            del cache
        text = tok.decode(generated, skip_special_tokens=True)
        stripped = text.lstrip()
        del state
        return dict(**record, generated_token_ids=generated, trace=trace, gen=text,
            gen_first_line=stripped.split('\n', 1)[0].strip(), stop_reason=stop,
            has_extra_lines=bool(stripped.split('\n', 1)[1].strip()) if '\n' in stripped else False,
            generated_token_count=len(generated), terminal_token_id=generated[-1] if stop == 'eos' else None,
            max_new_tokens=1024, common_eos_token_ids=sorted(eos))

    try:
        for family in ['base', 'instruct']:
            info = plan['models'][family]
            path = Path(info['model_path'])
            for name, digest in info['source_model_identity']['model_config_tokenizer_sha256'].items():
                assert sha(path / name) == digest, name
            for name, (resolved, size, modified) in info['source_model_identity']['weight_file_stats'].items():
                f = path / name
                assert [str(f.resolve()), f.stat().st_size, f.stat().st_mtime_ns] == [resolved, size, modified], name
            save('loading_model', family=family)
            print('Loading', family, flush=True)
            tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
            assert [tok.convert_tokens_to_ids(t) for t in ['<|endoftext|>', '<|im_end|>']] == sorted(eos)
            model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16,
                local_files_only=True, low_cpu_mem_usage=True).to('mps').eval()
            selected = [r for r in rows if r['family'] == family]
            selected.sort(key=lambda r: (r['shots'] != 8, r['shots'], r['term'], r['prompt_style']))
            for record in selected:
                tick = time.time()
                save('generating', record_id=record['record_id'])
                result = generate(model, tok, record)
                result['elapsed_seconds'] = round(time.time()-tick, 3)
                result['original_8shot_token_match'] = None
                if record['shots'] == 8:
                    reference = baselines[(record['variant'], record['term'])]
                    result['original_8shot_token_match'] = result['generated_token_ids'] == reference['generated_token_ids']
                with destination.open('a') as f:
                    f.write(json.dumps(result, ensure_ascii=False) + '\n')
                    f.flush()
                    os.fsync(f.fileno())
                brief = {k: result[k] for k in ['record_id', 'generated_token_count', 'stop_reason',
                    'gen_first_line', 'original_8shot_token_match', 'elapsed_seconds']}
                completed.append(brief)
                print(json.dumps(brief, ensure_ascii=False), flush=True)
                save('running')
                if result['original_8shot_token_match'] is False:
                    raise RuntimeError('8-shot control differs from previous full token sequence; investigate before continuing.')
                del result
                gc.collect()
                torch.mps.empty_cache()
            del model, tok
            gc.collect()
            torch.mps.empty_cache()
        assert len(completed) == 24
        save('complete', output_sha256=sha(destination))
        write_json(OUT / 'INFERENCE_RELEASED.json', dict(released=True, status='complete',
            completed=24, released_utc=datetime.now(timezone.utc).isoformat()))
        print('COMPLETE 24/24; model memory released', flush=True)
    except Exception as exc:
        save('failed', error=f'{type(exc).__name__}: {exc}')
        raise


if __name__ == '__main__':
    main()
