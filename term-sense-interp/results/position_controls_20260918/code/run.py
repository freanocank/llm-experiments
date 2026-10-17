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

os.environ.setdefault('PYTORCH_MPS_HIGH_WATERMARK_RATIO', '0.95')
os.environ.setdefault('PYTORCH_MPS_LOW_WATERMARK_RATIO', '0.75')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer
from _readout import atomic_write_jsonl, continuation_ids, resolve_model_path
from _run_guard import prepare_run, finish_run, _save
from _lens import check_lens_logits


def load_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class Decoder:
    def __init__(self, model, tokenizer, device, block, max_new, profile_layers=False):
        self.model, self.tok, self.device = model, tokenizer, device
        self.default_block = block
        self.max_new = max_new
        self.profile_layers = profile_layers
        eos = model.generation_config.eos_token_id
        self.eos = set(eos if isinstance(eos, list) else [eos])

    @torch.inference_mode()
    def generate(self, record, vector=None):
        ids = self.tok(record['prompt'], add_special_tokens=False)['input_ids']
        if ids != record['frozen_prompt_token_ids']:
            raise ValueError('Prompt token IDs differ from frozen alignment')
        block = record.get('block', self.default_block)
        position_name = record['position_name']
        position = record['positions'][position_name]['token_index']
        if ids[position] != record['positions'][position_name]['token_id']:
            raise ValueError('Patch token is not the frozen token')
        candidates = {role: continuation_ids(self.tok, record['prompt'], record[f'cand_{role}'])
                      for role in ['everyday', 'gaming']}
        if any(not value for value in candidates.values()):
            raise ValueError('Empty continuation')
        e, g = candidates['everyday'][0], candidates['gaming'][0]
        if e == g or any(not self.tok.decode([i]).strip() or '\ufffd' in self.tok.decode([i]) for i in [e, g]):
            raise ValueError('Unusable first-token candidates')
        capture = {'layers': {}, 'vectors': {}, 'changed_positions': []}

        def hook(module, inputs, output):
            hs = output[0] if isinstance(output, tuple) else output
            capture['calls'] = capture.get('calls', 0) + 1
            capture['original'] = hs[0, position].detach().cpu().clone()
            if vector is not None:
                before = hs
                hs = hs.clone()
                hs[0, position] = vector.to(device=hs.device, dtype=hs.dtype)
                changed = torch.any(hs != before, dim=-1).nonzero().cpu().tolist()
                if changed not in ([], [[0, position]]):
                    raise RuntimeError('Hook changed an unintended token position')
                capture['changed_positions'] = changed
            capture['used'] = hs[0, position].detach().cpu().clone()
            return (hs,) + output[1:] if isinstance(output, tuple) else hs

        input_ids = torch.tensor([ids], device=self.device)
        handle = self.model.model.layers[block - 1].register_forward_hook(hook)
        profiles = []
        if self.profile_layers:
            for layer_number, layer in enumerate(self.model.model.layers, start=1):
                def snapshot(module, inputs, output, number=layer_number):
                    hs = output[0] if isinstance(output, tuple) else output
                    capture['layers'][number] = hs[:, -1, :].detach().clone()
                    if number in record['capture_blocks']:
                        for name, info in record['positions'].items():
                            capture['vectors'][f"{record['record_id']}__b{number}__{name}"] = hs[0, info['token_index']].detach().cpu().clone()
                profiles.append(layer.register_forward_hook(snapshot))
        try:
            state = self.model.model(input_ids=input_ids, use_cache=True, return_dict=True)
        finally:
            handle.remove()
            for profile in profiles:
                profile.remove()
        if capture['calls'] != 1:
            raise RuntimeError('Intervention must occur exactly once at prefill')
        steps, generated = [], []
        stop = 'max_new_tokens'
        layer_readouts, profile_error = [], None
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
                if self.profile_layers:
                    hidden = torch.cat([capture['layers'][n] for n in sorted(capture['layers'])], dim=0)
                    projected = self.model.lm_head(self.model.model.norm(hidden)).float()
                    profile_error = check_lens_logits(projected[-1], logits, 'bfloat16')
                    chosen_ids = projected.argmax(-1).cpu().tolist()
                    pairs = projected[:, [e, g]].cpu().tolist()
                    for n, (scores, top_id) in enumerate(zip(pairs, chosen_ids), start=1):
                        layer_readouts.append(dict(block=n, relative_depth=n/len(pairs),
                            everyday_logit=scores[0], gaming_logit=scores[1], margin=scores[1]-scores[0],
                            top_token_id=top_id, top_token=self.tok.decode([top_id])))
                    del projected, hidden
                    capture['layers'].clear()
                vals, inds = torch.topk(logits, 10)
                first = dict(margin=float(logits[g] - logits[e]),
                             everyday_token_id=e, gaming_token_id=g,
                             everyday_token=self.tok.decode([e]), gaming_token=self.tok.decode([g]),
                             everyday_logit=float(logits[e]), gaming_logit=float(logits[g]),
                             selected_token_id=token_id, selected_logit=chosen,
                             top10=[dict(id=int(i), token=self.tok.decode([int(i)]), logit=float(v))
                                    for i, v in zip(inds, vals)])
                first['diagnostic_candidates'] = []
                for text in record.get('diagnostic_candidates', []):
                    alternative = continuation_ids(self.tok, record['prompt'], text)
                    first['diagnostic_candidates'].append(dict(text=text, token_ids=alternative,
                        first_token=self.tok.decode([alternative[0]]), first_logit=float(logits[alternative[0]]),
                        single_token=len(alternative)==1))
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
        row.update({key:record[key] for key in ['task_prompt','prompt_style','sentence_set','example_set','pilot_seen'] if key in record})
        row['layer_readouts'] = layer_readouts
        row.update(block=block, position_name=position_name, positions=record['positions'], changed_positions=capture['changed_positions'])
        row['lens_final_selfcheck_max_abs_error'] = profile_error
        if vector is not None:
            row['intervention_distance'] = float((capture['used'].float() - capture['original'].float()).norm())
        del state, input_ids
        return row, capture

    @torch.inference_mode()
    def score_candidates(self, record):
        prompt_ids = self.tok(record['prompt'], add_special_tokens=False)['input_ids']
        candidates = dict(everyday=record['cand_everyday'], gaming=record['cand_gaming'])
        for i, text in enumerate(record.get('diagnostic_candidates', [])):
            if text not in candidates.values():
                candidates[f'diagnostic_{i}'] = text
        scores = {}
        for name, text in candidates.items():
            ids = continuation_ids(self.tok, record['prompt'], text)
            if not ids:
                raise ValueError('Empty candidate sequence')
            inputs = torch.tensor([prompt_ids+ids], device=self.device)
            state = self.model.model(input_ids=inputs, use_cache=False, return_dict=True)
            start = len(prompt_ids)-1
            logits = self.model.lm_head(state.last_hidden_state[:, start:start+len(ids), :]).float()
            targets = torch.tensor(ids, device=self.device).view(1,-1,1)
            logprobs = torch.log_softmax(logits, dim=-1).gather(-1,targets)[0,:,0].cpu().tolist()
            scores[name] = dict(text=text, token_ids=ids, tokens=[self.tok.decode([i]) for i in ids],
                                first_logit=float(logits[0,0,ids[0]]), logprobs=logprobs,
                                total_logprob=sum(logprobs), mean_logprob=sum(logprobs)/len(ids),
                                includes_terminal_token=False)
            del inputs, state, logits, targets
        return scores


def make_vector(spec, vectors_dir):
    def read(record_id):
        return torch.load(vectors_dir / f'{record_id}.pt', map_location='cpu', weights_only=True)
    original = read(spec['target_vector_id'])
    source = read(spec['source_vector_id'])
    radius = (source.float() - original.float()).norm()
    kind = spec['kind']
    if kind == 'self':
        vector = original.clone()
    elif kind == 'same_game':
        vector = source.clone()
    elif kind == 'same_daily':
        vector = read(spec['donor_vector_id'])
    else:
        if kind == 'random':
            generator = torch.Generator().manual_seed(spec['seed'])
            direction = torch.randn(original.shape, generator=generator)
        elif kind == 'cross_game':
            direction = read(spec['donor_vector_id']).float() - original.float()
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
    ap.add_argument('--profile-layers', action='store_true')
    ap.add_argument('--score-candidates', action='store_true')
    args = ap.parse_args()
    batch = Path(__file__).resolve().parents[1]
    integrity = json.loads((batch/'frozen/integrity.json').read_text())
    for rel, expected_hash in integrity.items():
        if hashlib.sha256((batch/rel).read_bytes()).hexdigest() != expected_hash:
            raise RuntimeError(f'Frozen input drift: {rel}')
    torch.set_num_threads(4)
    records = load_jsonl(args.dataset)
    output, vectors_dir = Path(args.output), Path(args.vectors)
    vectors_dir.mkdir(parents=True, exist_ok=True)
    model_path = resolve_model_path(args.model)
    settings = dict(dtype='bfloat16', device=args.device, block=args.block, max_new=args.max_new,
                    algorithm='manual_greedy_selected_prefill_position_v1', do_sample=False,
                    frozen_sha256=integrity, capture_blocks=[14,25],
                    logits_processors=[], prompt_styles=sorted({r.get('prompt_style','plain') for r in records}),
                    profile_layers=args.profile_layers, score_candidates=args.score_candidates,
                    final_norm_once=True, add_special_tokens=False,
                    mps_high_watermark=os.environ['PYTORCH_MPS_HIGH_WATERMARK_RATIO'],
                    torch=torch.__version__, transformers=transformers.__version__, platform=platform.platform(),
                    helper_sha256={n: hashlib.sha256((ROOT/'scripts'/n).read_bytes()).hexdigest()
                                   for n in ['_run_guard.py', '_readout.py','_lens.py']})
    if any('patch' in r for r in records):
        required = {v for r in records for k, v in r['patch'].items() if k.endswith('_vector_id')}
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
        decoder = Decoder(model, tok, args.device, args.block, args.max_new, args.profile_layers)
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
            if args.score_candidates:
                scored = decoder.score_candidates(tiny)
                errors = {role:abs(scored[role]['first_logit']-base['first'][role+'_logit']) for role in ['everyday','gaming']}
                checks['teacher_forced_first_logit_errors'] = errors
                if max(errors.values()) > .5:
                    raise RuntimeError(f'Teacher-forcing first-step alignment failed: {errors}')
            _save(output.with_suffix('.checks.json'), checks)
            if not checks['self_generated_equal'] or checks['self_margin_delta'] != 0 or not checks['reference_top1_equal'] or abs(checks['reference_margin_delta']) > .125:
                raise RuntimeError(f'Integrated measurement checks failed: {checks}')
            decoder.max_new = saved_limit
            del reference, ids, capture
            print(f'Measurement checks: {checks}', flush=True)
        baseline = {r['record_id']:r for r in load_jsonl(args.baseline)} if args.baseline else {}
        prior = {r['record_id']:r for r in load_jsonl(ROOT/'results/replication_20260918/runs/qwen7b_base_plain/observations.jsonl')}
        for record in records:
            if record['record_id'] in done:
                continue
            vector, patch_info = (make_vector(record['patch'], vectors_dir) if 'patch' in record else (None, None))
            tick = time.time()
            row, capture = decoder.generate(record, vector)
            if patch_info is None:
                if args.score_candidates:
                    row['candidate_sequence_scores'] = decoder.score_candidates(record)
                reference = prior[record['record_id']]
                if row['prompt_token_ids'] != reference['prompt_token_ids'] or row['generated_token_ids'] != reference['generated_token_ids'] or row['first']['margin'] != reference['first']['margin']:
                    _save(output.with_suffix('.baseline_mismatch.json'), dict(record=row, previous=reference))
                    raise RuntimeError('Repeated baseline differs from previous exact input/output/D')
                row['prior_baseline_exact'] = True
                if len(capture['vectors']) != 4:
                    raise RuntimeError('Missing position/layer vector capture')
                row['vector_sha256'] = {}
                for vector_id, value in capture['vectors'].items():
                    if not torch.isfinite(value).all() or value.dtype != torch.bfloat16:
                        raise ValueError('Invalid captured vector')
                    vector_path = vectors_dir / f'{vector_id}.pt'
                    torch.save(value, vector_path)
                    row['vector_sha256'][vector_id] = hashlib.sha256(vector_path.read_bytes()).hexdigest()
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
