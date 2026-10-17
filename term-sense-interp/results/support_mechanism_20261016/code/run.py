"""Bounded, serial Qwen support study. Never writes historical run files."""
import gc
import hashlib
import json
import os
import platform
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault('PYTORCH_MPS_HIGH_WATERMARK_RATIO', '0.95')
os.environ.setdefault('PYTORCH_MPS_LOW_WATERMARK_RATIO', '0.75')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer
from _readout import atomic_write_jsonl, continuation_ids
from _run_guard import prepare_run, finish_run, _save


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tensor_of(output):
    return output[0] if isinstance(output, tuple) else output


def module_at(model, block, component):
    layer = model.model.layers[block-1]
    return layer.self_attn if component == 'attn' else layer.mlp if component == 'mlp' else layer


@torch.inference_mode()
def generate(model, tok, record, design, patch=None, vector=None, capture_all=False):
    ids = tok(record['prompt'], add_special_tokens=False)['input_ids']
    assert ids == record['prompt_token_ids']
    e, g = [continuation_ids(tok, record['prompt'], record[k])[0] for k in ['cand_everyday', 'cand_gaming']]
    assert tok.decode([e]) == '支持' and tok.decode([g]) == '辅助'
    captured, counts, handles = {}, {}, []

    def snapshot(name):
        def hook(module, args, output):
            counts[name] = counts.get(name, 0)+1
            captured[name] = tensor_of(output)[0, -1].detach().cpu().clone()
        return hook

    if capture_all:
        handles.append(model.model.embed_tokens.register_forward_hook(snapshot('embedding')))
        for block in range(1, len(model.model.layers)+1):
            for component in ['attn', 'mlp', 'resid']:
                name = f'b{block:02d}_{component}'
                handles.append(module_at(model, block, component).register_forward_hook(snapshot(name)))
    if patch:
        def replace(module, args, output):
            counts['intervention'] = counts.get('intervention', 0)+1
            original = tensor_of(output)
            captured['original'] = original[0, -1].detach().cpu().clone()
            changed = original.clone()
            changed[0, -1] = vector.to(device=changed.device, dtype=changed.dtype)
            captured['used'] = changed[0, -1].detach().cpu().clone()
            captured['nonlast_unchanged'] = torch.equal(original[:, :-1], changed[:, :-1])
            return (changed,)+output[1:] if isinstance(output, tuple) else changed
        handles.append(module_at(model, patch['block'], patch['component']).register_forward_hook(replace))
    try:
        state = model.model(input_ids=torch.tensor([ids], device=design['device']), use_cache=True, return_dict=True)
    finally:
        for handle in handles:
            handle.remove()
    if any(n != 1 for n in counts.values()):
        raise RuntimeError('Every capture/intervention hook must fire exactly once during prefill')
    if capture_all:
        assert len(captured) == 85
        captured['final_norm'] = state.last_hidden_state[0, -1].detach().cpu().clone()
    trace, generated, first = [], [], None
    eos = model.generation_config.eos_token_id
    eos = set(eos if isinstance(eos, list) else [eos])
    stop = 'max_new_tokens'
    for step in range(design['max_new_tokens']):
        logits = model.lm_head(state.last_hidden_state[:, -1, :])[0].float().cpu()
        if not torch.isfinite(logits).all():
            raise RuntimeError('Non-finite raw logits')
        chosen = int(logits.argmax())
        if step == 0:
            values, indices = logits.topk(10)
            first = dict(margin=float(logits[g]-logits[e]), everyday_logit=float(logits[e]),
                         gaming_logit=float(logits[g]), everyday_token_id=e, gaming_token_id=g,
                         selected_token_id=chosen, selected_token=tok.decode([chosen]),
                         top10=[dict(id=int(i), token=tok.decode([int(i)]), logit=float(v)) for i, v in zip(indices, values)])
        trace.append(dict(step=step, token_id=chosen, token=tok.decode([chosen]), raw_logit=float(logits[chosen])))
        generated.append(chosen)
        del logits
        if chosen in eos:
            stop = 'eos'
            break
        if step+1 < design['max_new_tokens']:
            cache = state.past_key_values
            del state
            state = model.model(input_ids=torch.tensor([[chosen]], device=design['device']),
                                past_key_values=cache, use_cache=True, return_dict=True)
            del cache
    text = tok.decode(generated, skip_special_tokens=True)
    stripped = text.lstrip()
    row = dict(**record, first=first, generated_token_ids=generated, gen=text,
               gen_first_line=stripped.split('\n', 1)[0].strip(),
               first_line_complete=('\n' in stripped or stop == 'eos'), stop_reason=stop,
               trace=trace, hook_calls=counts)
    if patch:
        row.update(patch)
        row['intervention_distance'] = float((captured['used'].float()-captured['original'].float()).norm())
        row['nonlast_unchanged'] = captured['nonlast_unchanged']
    del state
    return row, captured


def main():
    design = json.loads((HERE/'frozen/design.json').read_text())
    for name, digest in design['data_sha256'].items():
        assert file_sha(HERE/'frozen'/name) == digest
    for name, digest in design['code_sha256'].items():
        assert file_sha(HERE/'code'/name) == digest
    for name, digest in design['source_sha256'].items():
        assert file_sha(ROOT/name) == digest
    observations = read(HERE/'frozen/observations.jsonl')
    patches = read(HERE/'frozen/patches.jsonl')
    specs = observations + patches
    torch.set_num_threads(4)
    assert torch.backends.mps.is_available()
    run = HERE/'runs/qwen7b_base_plain'
    tensors = run/'tensors'
    tensors.mkdir(parents=True, exist_ok=True)
    output = run/'records.jsonl'
    settings = dict(design_sha256=file_sha(HERE/'frozen/design.json'),
                    dtype=design['dtype'], device=design['device'], max_new_tokens=design['max_new_tokens'],
                    torch=torch.__version__, transformers=transformers.__version__, platform=platform.platform(),
                    helper_sha256={name:file_sha(ROOT/'scripts'/name) for name in ['_readout.py','_run_guard.py']},
                    raw_greedy=True, add_special_tokens=False, final_norm_once=True,
                    mps_high_watermark=os.environ['PYTORCH_MPS_HIGH_WATERMARK_RATIO'],
                    mps_low_watermark=os.environ['PYTORCH_MPS_LOW_WATERMARK_RATIO'])
    manifest = prepare_run(output, specs, design['model'], settings, __file__, key_fields=('record_id',))
    rows = read(output) if output.exists() else []
    completed = {r['record_id'] for r in rows}
    started = time.time()
    def status(stage, **extra):
        _save(HERE/'status.json', dict(status=stage, pid=os.getpid(), completed_units=len(rows),
            expected_units=len(specs), elapsed_seconds=round(time.time()-started, 2),
            updated_utc=datetime.now(timezone.utc).isoformat(), **extra))
    try:
        status('loading_model')
        print('Loading existing local Qwen2.5-7B; 52 planned generations', flush=True)
        tok = AutoTokenizer.from_pretrained(design['model'], local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(design['model'], dtype=torch.bfloat16,
                    local_files_only=True, low_cpu_mem_usage=True).to(design['device']).eval()
        assert len(model.model.layers) == 28
        readout_path = run/'readout_weights.pt'
        with torch.inference_mode():
            e, g = [continuation_ids(tok, observations[0]['prompt'], observations[0][k])[0]
                    for k in ['cand_everyday','cand_gaming']]
            torch.save(dict(everyday=model.lm_head.weight[e].detach().cpu().clone(),
                            gaming=model.lm_head.weight[g].detach().cpu().clone(),
                            norm_weight=model.model.norm.weight.detach().cpu().clone(),
                            norm_eps=model.model.norm.variance_epsilon), readout_path)
        status('running')
        for record in observations:
            if record['record_id'] in completed:
                continue
            start = time.time()
            row, capture = generate(model, tok, record, design, capture_all=True)
            path = tensors/f"{record['record_id']}.pt"
            torch.save(capture, path)
            row.update(tensor_sha256=file_sha(path), elapsed_seconds=round(time.time()-start, 3))
            rows.append(row)
            completed.add(row['record_id'])
            atomic_write_jsonl(output, rows)
            status('running', latest_record_id=row['record_id'])
            print(f"{len(rows):02d}/52 {row['record_id']}: {row['gen_first_line']} margin={row['first']['margin']:+.4f}", flush=True)
            del capture
        # An additional ordinary library forward, separate from 52 generation units.
        measurement_path = run/'measurement_checks.json'
        if not measurement_path.exists():
            with torch.inference_mode():
                direct = model(input_ids=torch.tensor([observations[0]['prompt_token_ids']], device=design['device']),
                               use_cache=False, logits_to_keep=1, return_dict=True).logits[0, -1].float().cpu()
            baseline = next(r for r in rows if r['record_id'] == 'factorial_0000')
            error = max(abs(float(direct[i])-baseline['first'][k]) for i,k in [(e,'everyday_logit'),(g,'gaming_logit')])
            check = dict(separate_technical_prefills=1, candidate_max_abs_error=error,
                         same_selected_token=int(direct.argmax()) == baseline['first']['selected_token_id'],
                         limit=design['checks']['direct_manual_firststep_max_candidate_error'])
            _save(measurement_path, check)
            if error > check['limit'] or not check['same_selected_token']:
                raise RuntimeError('Manual vs library first-step measurement check failed')
            del direct
        baselines = {r['record_id']:r for r in observations}
        for patch in patches:
            if patch['record_id'] in completed:
                continue
            start = time.time()
            target_id, donor_id = patch['target_record_id'], patch['source_record_id']
            key = f"b{patch['block']:02d}_{patch['component']}"
            original = torch.load(tensors/f'{target_id}.pt', weights_only=True)[key]
            donor = torch.load(tensors/f'{donor_id}.pt', weights_only=True)[key]
            reference = float((donor.float()-original.float()).norm())
            if patch['kind'] == 'random':
                direction = torch.randn(original.shape, generator=torch.Generator().manual_seed(patch['seed']))
                vector = (original.float()+direction/direction.norm()*reference).to(original.dtype)
            else:
                vector = donor.clone()
            planned_distance = float((vector.float()-original.float()).norm())
            if patch['kind'] == 'random':
                assert reference > 0 and .95 <= planned_distance/reference <= 1.05
            record = dict(baselines[target_id], record_id=patch['record_id'], family='patch')
            row, capture = generate(model, tok, record, design, patch=patch, vector=vector)
            row.update(reference_distance=reference, intended_distance=planned_distance,
                       original_matches_saved=torch.equal(original, capture['original']),
                       used_matches_planned=torch.equal(vector, capture['used']),
                       elapsed_seconds=round(time.time()-start, 3))
            if not row['original_matches_saved'] or not row['used_matches_planned']:
                raise RuntimeError('Intervention mismatch with captured baseline or planned donor')
            torch.save(capture, tensors/f"{patch['record_id']}.pt")
            row['tensor_sha256'] = file_sha(tensors/f"{patch['record_id']}.pt")
            if patch['kind'] == 'self':
                baseline = next(r for r in rows if r['record_id'] == target_id)
                if row['generated_token_ids'] != baseline['generated_token_ids'] or row['first'] != baseline['first']:
                    raise RuntimeError('Self intervention failed exact reproduction')
            rows.append(row)
            completed.add(row['record_id'])
            atomic_write_jsonl(output, rows)
            status('running', latest_record_id=row['record_id'])
            print(f"{len(rows):02d}/52 {row['record_id']}: {row['gen_first_line']} margin={row['first']['margin']:+.4f}", flush=True)
            del capture, original, donor, vector
            gc.collect()
        finish_run(manifest, rows)
        status('complete', measurement_checks='passed', readout_weights_sha256=file_sha(readout_path))
        print('COMPLETE: 52/52 generation units; separate first-step check saved', flush=True)
    except BaseException as exc:
        status('failed', error=repr(exc), traceback=traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
