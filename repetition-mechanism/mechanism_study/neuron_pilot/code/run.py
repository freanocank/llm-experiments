"""Leave-one-shot-condition-out FFN ablation pilot, fixed before execution."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil
import sys
import time

PILOT = Path(__file__).resolve().parents[1]
ROOT = PILOT.parent
sys.path.insert(0, str(ROOT/'code'))
from common import append_row, digest, load_jsonl, longest_cycle, now, require_release, save_json
from engine import Engine, cleanup, metrics
from components import Intervention, discover, random_coordinates, select_candidates

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

SEEDS = [619, 1237, 2027]
KS = [128, 1024]


def describe_cycle(result, tokenizer):
    cycle = longest_cycle(result['generated_token_ids'])
    if cycle:
        cycle['unit_text'] = tokenizer.decode(cycle['unit_token_ids'])
    return cycle


@torch.inference_mode()
def anchor_state(engine, cache, last_token):
    return engine.model.model(input_ids=torch.tensor([[last_token]], device='mps'),
        past_key_values=copy.deepcopy(cache), use_cache=True, return_dict=True)


def main():
    result_dir = PILOT/'results'
    if (result_dir/'run_manifest.json').exists():
        raise RuntimeError('Pilot already started; inspect evidence rather than overwrite.')
    manifest = json.loads((ROOT/'source_manifest.json').read_text())
    release = require_release(manifest['source_dir'])
    assert json.loads((ROOT/'validation.json').read_text())['status'] == 'PASS'
    for name, entry in manifest['files'].items():
        assert digest(ROOT/'frozen'/name) == entry['sha256'], name
    model_plan = json.loads((ROOT/'frozen/source_model_plan.json').read_text())
    config = model_plan['variants']['qwen7b_instruct_plain']
    path = Path(config['model_path'])
    identity = config['source_model_identity']
    for name, sha in identity['model_config_tokenizer_sha256'].items():
        assert digest(path/name) == sha, name
    for name, expected in identity['weight_file_stats'].items():
        p = path/name
        assert [str(p.resolve()), p.stat().st_size, p.stat().st_mtime_ns] == expected, name
    rows = load_jsonl(ROOT/'frozen/behavior_observations.jsonl')
    by_id = {r['record_id']:r for r in rows}
    heldouts = [f'qwen7b_instruct_plain__craft__shots{s}' for s in [0, 1, 8]]
    chats = sorted([r for r in rows if r['family']=='instruct' and r['prompt_style']=='chat'],
                   key=lambda r:r['record_id'])
    cycles = {r['source_id']:r['exact_cycle'] for r in load_jsonl(ROOT/'behavior_audit.jsonl')}
    for name in ['components.py', 'run.py']:
        shutil.copy2(PILOT/'code'/name, PILOT/'frozen'/name)
    shutil.copy2(PILOT/'PLAN.md', PILOT/'frozen/PLAN.md')
    run_manifest = {'created_utc':now(), 'release':release, 'model_path':str(path),
        'identity':identity, 'torch':torch.__version__, 'transformers':transformers.__version__,
        'device':'mps', 'dtype':'bfloat16', 'k':KS, 'seeds':SEEDS, 'radius':30,
        'loop_window':96, 'chat_window':16, 'heldout_records':heldouts,
        'chat_records':[r['record_id'] for r in chats],
        'discovery':'full prefill; input token positions [onset-30,onset) and [onset,onset+30)',
        'loop_intervention':'cached natural prefix; first hook processes token at onset-1 to predict onset',
        'selection':'mean post-minus-pre across other two conditions; global top positive coordinates',
        'input_sha256':digest(ROOT/'frozen/behavior_observations.jsonl'),
        'audit_sha256':digest(ROOT/'behavior_audit.jsonl'),
        'frozen_sha256':{p.name:digest(p) for p in (PILOT/'frozen').glob('*')},
        'shared_code_sha256':{n:digest(ROOT/'code'/n) for n in ['common.py', 'engine.py']}}
    save_json(result_dir/'run_manifest.json', run_manifest)
    started = time.time()
    def progress(stage, record):
        save_json(result_dir/'status.json', {'status':'running', 'stage':stage,
            'record':record, 'updated_utc':now(), 'pid':os.getpid(),
            'elapsed_seconds':round(time.time()-started, 2)})
        print(stage, record, flush=True)
    model = engine = None
    try:
        torch.set_num_threads(4)
        torch.manual_seed(0)
        progress('loading', str(path))
        tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16,
            local_files_only=True, low_cpu_mem_usage=True).to('mps').eval()
        assert model.config.num_hidden_layers==28 and model.config.intermediate_size==18944
        engine = Engine(model, tok)
        discoveries = {}
        for rid in heldouts:
            progress('discovery', rid)
            row, cycle = by_id[rid], cycles[rid]
            onset = cycle['start'] + cycle['period']
            discoveries[rid] = discover(model, row['prompt_token_ids'], row['generated_token_ids'], onset)
            torch.save(discoveries[rid], PILOT/'vectors'/f'{rid}.pt')
            append_row(result_dir/'discovery.jsonl', {'record_id':rid, 'onset':onset,
                'cycle':cycle, 'pre_window':[onset-30, onset], 'post_window':[onset, onset+30],
                'vector_file':f'neuron_pilot/vectors/{rid}.pt'})
            cleanup()
        chat_baselines = {}
        for row in chats:
            state, _, _ = engine.state(row['prompt_token_ids'])
            result = engine.generate(state, 16)
            assert result['generated_token_ids'] == row['generated_token_ids'], row['record_id']
            chat_baselines[row['record_id']] = result
            append_row(result_dir/'baselines.jsonl', dict(kind='chat', record_id=row['record_id'], **result))
            del state
        for rid in heldouts:
            row, cycle = by_id[rid], cycles[rid]
            onset = cycle['start']+cycle['period']
            progress('prepare_cache', rid)
            state, _, _ = engine.state(row['prompt_token_ids'], row['generated_token_ids'][:onset-1])
            pristine_cache = state.past_key_values
            cache_length = pristine_cache.get_seq_length()
            last_token = row['generated_token_ids'][onset-1]
            del state
            with torch.inference_mode():
                state = anchor_state(engine, pristine_cache, last_token)
                baseline_logits = model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
                baseline = engine.generate(state, 96, cycle['unit_token_ids'])
            assert baseline['generated_token_ids'] == row['generated_token_ids'][onset:onset+96], rid
            assert pristine_cache.get_seq_length() == cache_length
            append_row(result_dir/'baselines.jsonl', dict(kind='loop', record_id=rid, onset=onset,
                next=metrics(baseline_logits,tok), **baseline))
            del state
            for k in KS:
                selection = select_candidates(discoveries, rid, k)
                sets = {seed:random_coordinates(selection, seed) for seed in SEEDS}
                selection['random_sets'] = sets
                selection_id = f'{rid}__k{k}'
                save_json(result_dir/f'{selection_id}__selection.json', selection)
                arms = [('sham', None), ('target_zero', None)]
                arms += [(f'random_zero_{seed}', seed) for seed in SEEDS]
                arms += [(f'random_energy_{seed}', seed) for seed in SEEDS]
                for arm, seed in arms:
                    progress('intervene', f'{selection_id}__{arm}')
                    mode = arm if seed is None else arm.rsplit('_',1)[0]
                    random_set = sets[seed] if seed is not None else None
                    meta = {'heldout':rid, 'selection_id':selection_id, 'k':k, 'arm':arm,
                            'mode':mode, 'seed':seed, 'training_records':selection['training_records']}
                    with torch.inference_mode(), Intervention(model,selection,mode,random_set) as hook:
                        state = anchor_state(engine, pristine_cache, last_token)
                        logits = model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
                        result = engine.generate(state, 96, cycle['unit_token_ids'])
                    assert pristine_cache.get_seq_length() == cache_length
                    if mode == 'sham':
                        assert torch.equal(logits, baseline_logits), (selection_id,'sham logits')
                        assert result['generated_token_ids'] == baseline['generated_token_ids']
                    append_row(result_dir/'loop_trials.jsonl', dict(meta, onset=onset,
                        next=metrics(logits,tok), new_exact_cycle=describe_cycle(result,tok),
                        hook=hook.summary(), **result))
                    del state, logits
                    for chat in chats:
                        with torch.inference_mode(), Intervention(model,selection,mode,random_set) as hook:
                            state, logits, info = engine.state(chat['prompt_token_ids'])
                            result = engine.generate(state, 16)
                        same = result['generated_token_ids'] == chat_baselines[chat['record_id']]['generated_token_ids']
                        if mode == 'sham':
                            assert same, chat['record_id']
                        firstline = result['gen'].strip().split('\n',1)[0]
                        append_row(result_dir/'chat_trials.jsonl', dict(meta, record_id=chat['record_id'],
                            original_first_line=chat['gen_first_line'], first_line=firstline,
                            first_line_preserved=firstline==chat['gen_first_line'], exact_output_preserved=same,
                            next=info['next'], hook=hook.summary(), **result))
                        del state, logits
                    cleanup()
            del pristine_cache
            cleanup()
        output_hashes = {str(p.relative_to(PILOT)):digest(p) for p in result_dir.glob('*')
                         if p.name not in {'status.json','run_manifest.json'}}
        output_hashes.update({str(p.relative_to(PILOT)):digest(p) for p in (PILOT/'vectors').glob('*.pt')})
        save_json(result_dir/'status.json', {'status':'complete','completed_utc':now(),
            'elapsed_seconds':round(time.time()-started,2),'output_sha256':output_hashes})
        print('COMPLETE', flush=True)
    except Exception as exc:
        save_json(result_dir/'status.json', {'status':'failed','updated_utc':now(),
            'error':f'{type(exc).__name__}: {exc}'})
        raise
    finally:
        del engine, model
        cleanup()
    save_json(PILOT/'INFERENCE_RELEASED.json', {'released':True,'completed_utc':now()})


if __name__=='__main__':
    main()
