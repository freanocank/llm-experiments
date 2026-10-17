from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault('PYTORCH_MPS_HIGH_WATERMARK_RATIO', '0.6')
os.environ.setdefault('PYTORCH_MPS_LOW_WATERMARK_RATIO', '0.4')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer
from _readout import atomic_write_jsonl, continuation_ids, resolve_model_path
from _run_guard import prepare_run, finish_run, _save


def load_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class Decoder:
    def __init__(self, model, tokenizer, device, block, max_new):
        self.model, self.tok, self.device = model, tokenizer, device
        self.layer = model.model.layers[block - 1]
        self.max_new = max_new
        eos = model.generation_config.eos_token_id
        self.eos = set(eos if isinstance(eos, list) else [eos])

    @torch.inference_mode()
    def generate(self, record, vector=None):
        ids = self.tok(record['prompt'], add_special_tokens=False)['input_ids']
        candidates = {role: continuation_ids(self.tok, record['prompt'], record[f'cand_{role}'])
                      for role in ['everyday', 'gaming']}
        if any(not value for value in candidates.values()):
            raise ValueError('Empty continuation')
        e, g = candidates['everyday'][0], candidates['gaming'][0]
        if e == g or any('\ufffd' in self.tok.decode([i]) for i in [e, g]):
            raise ValueError('Unusable first-token candidates')
        capture = {}

        def hook(module, inputs, output):
            hs = output[0] if isinstance(output, tuple) else output
            capture['calls'] = capture.get('calls', 0) + 1
            capture['original'] = hs[0, -1].detach().cpu().clone()
            if vector is not None:
                hs = hs.clone()
                hs[0, -1] = vector.to(device=hs.device, dtype=hs.dtype)
            capture['used'] = hs[0, -1].detach().cpu().clone()
            return (hs,) + output[1:] if isinstance(output, tuple) else hs

        input_ids = torch.tensor([ids], device=self.device)
        handle = self.layer.register_forward_hook(hook)
        try:
            state = self.model.model(input_ids=input_ids, use_cache=True, return_dict=True)
        finally:
            handle.remove()
        if capture['calls'] != 1:
            raise RuntimeError('Intervention must occur exactly once at prefill')
        steps, generated = [], []
        stop = 'max_new_tokens'
        for step in range(self.max_new):
            logits = self.model.lm_head(state.last_hidden_state[:, -1, :])[0].float().cpu()
            if not torch.isfinite(logits).all():
                raise ValueError('Non-finite logits')
            token_id = int(logits.argmax())
            chosen = float(logits[token_id])
            trace = dict(step=step, token_id=token_id, token=self.tok.decode([token_id]),
                         raw_logit=chosen, selection_logit=chosen,
                         logprob=float(chosen - torch.logsumexp(logits, dim=0)))
            if step == 0:
                vals, inds = torch.topk(logits, 10)
                first = dict(margin=float(logits[g] - logits[e]),
                             everyday_token_id=e, gaming_token_id=g,
                             everyday_token=self.tok.decode([e]), gaming_token=self.tok.decode([g]),
                             everyday_logit=float(logits[e]), gaming_logit=float(logits[g]),
                             selected_token_id=token_id, selected_logit=chosen,
                             top10=[dict(id=int(i), token=self.tok.decode([int(i)]), logit=float(v))
                                    for i, v in zip(inds, vals)])
            steps.append(trace)
            generated.append(token_id)
            del logits
            if token_id in self.eos:
                stop = 'eos'
                break
            if step + 1 == self.max_new:
                break
            cache = state.past_key_values
            del state
            state = self.model.model(input_ids=torch.tensor([[token_id]], device=self.device),
                                     past_key_values=cache, use_cache=True, return_dict=True)
            del cache
        text = self.tok.decode(generated, skip_special_tokens=True)
        stripped = text.lstrip()
        first_line = stripped.split('\n', 1)[0].strip()
        row = dict(record_id=record['record_id'], term=record['term'], condition=record['condition'],
                   sentence=record['sentence'], prompt=record['prompt'], prompt_token_ids=ids,
                   prompt_token_sha256=sha(ids), cand_everyday=record['cand_everyday'],
                   cand_gaming=record['cand_gaming'], candidate_token_ids=candidates,
                   first=first, trace=steps, generated_token_ids=generated, gen=text,
                   gen_first_line=first_line, stop_reason=stop,
                   first_line_complete=('\n' in stripped or stop == 'eos'),
                   has_extra_lines=bool(stripped.split('\n', 1)[1].strip()) if '\n' in stripped else False,
                   semantic_verdict='not_reviewed', hook_calls=capture['calls'])
        if vector is not None:
            row['intervention_distance'] = float((capture['used'].float() - capture['original'].float()).norm())
        del state, input_ids
        return row, capture


def make_vector(spec, vectors_dir):
    def read(record_id):
        return torch.load(vectors_dir / f'{record_id}.pt', map_location='cpu', weights_only=True)
    original = read(spec['target_record_id'])
    source = read(spec['source_record_id'])
    radius = (source.float() - original.float()).norm()
    kind = spec['kind']
    if kind == 'self':
        vector = original.clone()
    elif kind == 'same_game':
        vector = source.clone()
    elif kind == 'same_daily':
        vector = read(spec['donor_record_id'])
    else:
        if kind == 'random':
            generator = torch.Generator().manual_seed(spec['seed'])
            direction = torch.randn(original.shape, generator=generator)
        elif kind == 'cross_game':
            direction = read(spec['donor_record_id']).float() - original.float()
        else:
            raise ValueError(f'Unknown intervention: {kind}')
        if float(direction.norm()) == 0:
            raise ValueError('Zero control direction')
        vector = (original.float() + direction / direction.norm() * radius).to(original.dtype)
    distance = float((vector.float() - original.float()).norm())
    if kind in {'random', 'cross_game'} and float(radius) > 0 and not .95 <= distance / float(radius) <= 1.05:
        raise ValueError('Distance matching exceeded five percent')
    return vector, dict(reference_distance=float(radius), intended_distance=distance, **spec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--model', default=str(ROOT / 'models/Qwen2.5-7B'))
    ap.add_argument('--device', default='mps')
    ap.add_argument('--block', type=int, default=25)
    ap.add_argument('--max-new', type=int, default=32)
    ap.add_argument('--vectors', required=True)
    ap.add_argument('--baseline')
    ap.add_argument('--checks', action='store_true')
    args = ap.parse_args()
    torch.set_num_threads(4)
    records = load_jsonl(args.dataset)
    output, vectors_dir = Path(args.output), Path(args.vectors)
    vectors_dir.mkdir(parents=True, exist_ok=True)
    model_path = resolve_model_path(args.model)
    settings = dict(dtype='bfloat16', device=args.device, block=args.block, max_new=args.max_new,
                    algorithm='manual_greedy_raw_logits_cached_v1', do_sample=False,
                    logits_processors=[], prompt_style='dataset_base',
                    torch=torch.__version__, transformers=transformers.__version__, platform=platform.platform(),
                    helper_sha256={n: hashlib.sha256((ROOT/'scripts'/n).read_bytes()).hexdigest()
                                   for n in ['_run_guard.py', '_readout.py']})
    if any('patch' in r for r in records):
        required = {v for r in records for k, v in r['patch'].items() if k.endswith('_record_id')}
        settings['vector_sha256'] = {r: hashlib.sha256((vectors_dir/f'{r}.pt').read_bytes()).hexdigest()
                                     for r in sorted(required)}
    manifest = prepare_run(output, records, model_path, settings, __file__, key_fields=('record_id',))
    status_path = output.with_suffix('.status.json')
    rows = load_jsonl(output) if output.exists() else []
    done = {r['record_id'] for r in rows}
    started = time.time()

    def status(state, **extra):
        _save(status_path, dict(status=state, pid=os.getpid(), completed=len(rows), expected=len(records),
                               elapsed_seconds=round(time.time()-started, 2),
                               updated_utc=datetime.now(timezone.utc).isoformat(), **extra))

    status('loading_model')
    print(f'Loading {model_path}; records={len(records)}', flush=True)
    try:
        tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(model_path, dtype=torch.bfloat16,
                    local_files_only=True, low_cpu_mem_usage=True).to(args.device).eval()
        if not 1 <= args.block < model.config.num_hidden_layers:
            raise ValueError('Choose a non-final block')
        decoder = Decoder(model, tok, args.device, args.block, args.max_new)
        if args.checks:
            tiny = {**records[0], 'record_id':'technical_smoke'}
            saved_limit = decoder.max_new
            decoder.max_new = 2
            base, capture = decoder.generate(tiny)
            self_row, _ = decoder.generate(tiny, capture['original'])
            with torch.inference_mode():
                ids = torch.tensor([base['prompt_token_ids']], device=args.device)
                reference = model(ids, logits_to_keep=1).logits[0, -1].float().cpu()
            e, g = base['first']['everyday_token_id'], base['first']['gaming_token_id']
            checks = dict(self_margin_delta=self_row['first']['margin']-base['first']['margin'],
                          self_generated_equal=self_row['generated_token_ids']==base['generated_token_ids'],
                          reference_margin_delta=float(reference[g]-reference[e])-base['first']['margin'],
                          reference_top1_equal=int(reference.argmax())==base['first']['selected_token_id'],
                          technical_only=True)
            _save(output.with_suffix('.checks.json'), checks)
            if not checks['self_generated_equal'] or checks['self_margin_delta'] != 0 or not checks['reference_top1_equal'] or abs(checks['reference_margin_delta']) > .125:
                raise RuntimeError(f'Integrated measurement checks failed: {checks}')
            decoder.max_new = saved_limit
            del reference, ids, capture
            print(f'Measurement checks: {checks}', flush=True)
        baseline = {r['record_id']:r for r in load_jsonl(args.baseline)} if args.baseline else {}
        for record in records:
            if record['record_id'] in done:
                continue
            vector, patch_info = (make_vector(record['patch'], vectors_dir) if 'patch' in record else (None, None))
            tick = time.time()
            row, capture = decoder.generate(record, vector)
            if patch_info is None:
                vector_path = vectors_dir / f"{record['record_id']}.pt"
                torch.save(capture['original'], vector_path)
                row['vector_sha256'] = hashlib.sha256(vector_path.read_bytes()).hexdigest()
            else:
                row['patch'] = patch_info
                ref = baseline[patch_info['target_record_id']]
                row['baseline_margin'] = ref['first']['margin']
                row['margin_change'] = row['first']['margin']-ref['first']['margin']
                row['same_output_as_baseline'] = row['generated_token_ids']==ref['generated_token_ids']
                if patch_info['kind']=='self' and (row['margin_change'] != 0 or not row['same_output_as_baseline']):
                    raise RuntimeError('Self replacement did not reproduce the baseline')
            row['elapsed_seconds'] = round(time.time()-tick, 3)
            rows.append(row)
            atomic_write_jsonl(output, rows)
            status('running', last_record_id=record['record_id'])
            print(f"{len(rows)}/{len(records)} {record['record_id']} D={row['first']['margin']:.3f} answer={row['gen_first_line']!r} seconds={row['elapsed_seconds']}", flush=True)
            del capture, vector, row
            gc.collect()
            if args.device=='mps':
                torch.mps.empty_cache()
        finish_run(manifest, rows)
        status('complete')
        print(f'COMPLETE {len(rows)}/{len(records)} {output}', flush=True)
    except Exception as exc:
        status('failed', error=f'{type(exc).__name__}: {exc}')
        raise


if __name__ == '__main__':
    main()
