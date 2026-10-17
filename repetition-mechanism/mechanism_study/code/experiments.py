"""Registered observation, stopping intervention, and loop-history experiments."""
from __future__ import annotations

import json
import random
from collections import Counter

import torch

from common import ROOT, append_row, object_hash, save_json
from engine import cleanup, matched_random

BLOCKS = [7,14,21,25]
RANDOM_SEEDS = [619,1237,2027]


def save_capture(info, key, vector_dir):
    vectors = {'residual':info.pop('raw_vectors'),
               'final_normalized':info.pop('final_normalized_vector')}
    path = vector_dir / (key+'.pt')
    torch.save(vectors,path)
    info['vector_file']=str(path.relative_to(ROOT))
    return vectors['residual']


def observe(engine, rows, specs, run_dir, progress):
    by_id={r['record_id']:r for r in rows}
    states, observations={},{}
    for spec in specs:
        key=spec['record_id']+'__'+spec['kind']
        progress('observing',key)
        if 'skip' in spec:
            append_row(run_dir/'observations.jsonl',dict(spec,probe_id=key))
            continue
        source=by_id[spec['record_id']]
        state,logits,info=engine.state(source['prompt_token_ids'],spec['suffix_token_ids'],capture=True)
        if 'expected_natural_next_id' in spec and spec['expected_natural_next_id'] is not None:
            info['natural_replay_next_matches']=int(logits.argmax())==spec['expected_natural_next_id']
            if not info['natural_replay_next_matches']:
                raise RuntimeError(f'Natural replay changed next token: {key}')
        states[key]=save_capture(info,key,run_dir/'vectors')
        row=dict(spec,probe_id=key,**info)
        observations[key]=row
        append_row(run_dir/'observations.jsonl',row)
        del state,logits
        cleanup()
    return states,observations


def run_patch_set(engine, target, source, target_vec, source_vec, same_class,
                  *, pair_id, run_dir, progress, max_new, expected_cycle=None):
    """One input pair, one direction, all registered blocks and control arms."""
    prompt=target['prompt_token_ids']; suffix=target['suffix_token_ids']
    method=target.get('method','cached_suffix')
    def getstate(**extra):
        return engine.state(prompt,suffix,method=method,**extra)
    state,baseline_logits,baseline_info=getstate()
    baseline=engine.generate(state,max_new,expected_cycle)
    append_row(run_dir/'patch_baselines.jsonl',dict(pair_id=pair_id,target=target['key'],
        source=source['key'],next=baseline_info['next'],**baseline))
    del state
    for block in BLOCKS:
        original=target_vec[block-1]
        donor=source_vec[block-1]
        arms=[('source',donor,{}),('self',original,{})]
        if same_class:
            same_key,same_vec=same_class[:2]
            arm_name=same_class[2] if len(same_class)>2 else 'same_class'
            arms.append((arm_name,same_vec[block-1],{'donor_key':same_key}))
        for seed in RANDOM_SEEDS:
            vec,meta=matched_random(original,donor,seed)
            arms.append(('random_'+str(seed),vec,meta))
        for arm,vector,meta in arms:
            key=f'{pair_id}__{target["key"]}__block{block}__{arm}'
            progress('intervening',key)
            state,logits,info=getstate(patch=(block,vector))
            generated=engine.generate(state,max_new,expected_cycle)
            self_error=float((logits-baseline_logits).abs().max()) if arm=='self' else None
            if arm=='self' and (self_error!=0 or generated['generated_token_ids']!=baseline['generated_token_ids']):
                raise RuntimeError(f'Self replacement mismatch: {key}, error={self_error}')
            append_row(run_dir/'patches.jsonl',dict(patch_id=key,pair_id=pair_id,
                target=target['key'],source=source['key'],block=block,arm=arm,
                target_input_token_sha256=object_hash(prompt+suffix),
                intervention_distance=float((vector.float()-original.float()).norm()),
                source_distance=float((donor.float()-original.float()).norm()),
                self_max_abs_logit_error=self_error,control=meta,
                baseline_next=baseline_info['next'],**info,**generated))
            del state,logits
            cleanup()


def stopping_patches(engine, rows, specs, states, obs, run_dir, progress):
    if rows[0]['family']!='instruct':
        return
    by_id={r['record_id']:r for r in rows}
    fixed={s['record_id']:s for s in specs if s['kind']=='fixed_answer'}
    def rid(term,style,shots):
        return f'qwen7b_instruct_{style}__{term}__shots{shots}'
    pairs=[('shots_craft_plain_0_8',rid('craft','plain',0),rid('craft','plain',8)),
           ('format_craft_8',rid('craft','plain',8),rid('craft','chat',8)),
           ('format_support_8',rid('support','plain',8),rid('support','chat',8))]
    for pair_id,a,b in pairs:
        for target_id,source_id in [(a,b),(b,a)]:
            target_key=target_id+'__fixed_answer'; source_key=source_id+'__fixed_answer'
            target=dict(fixed[target_id],prompt_token_ids=by_id[target_id]['prompt_token_ids'],key=target_key)
            source=dict(fixed[source_id],key=source_key)
            candidates=[s for i,s in fixed.items() if i not in {target_id,source_id}
                and s['term']==target['term'] and
                obs[i+'__fixed_answer']['next']['top_is_eos']==obs[target_key]['next']['top_is_eos']]
            candidates.sort(key=lambda s:(s['prompt_style']!=target['prompt_style'],
                abs(s['shots']-target['shots']),s['record_id']))
            same_key=candidates[0]['record_id']+'__fixed_answer' if candidates else None
            same=(same_key,states[same_key]) if same_key else None
            append_row(run_dir/'patch_design.jsonl',dict(pair_id=pair_id,target=target_key,
                source=source_key,same_class_donor=same_key,
                same_class_rule='Same term and fixed prefix; same EOS/non-EOS argmax; prefer same format then nearest shot count'))
            run_patch_set(engine,target,source,states[target_key],states[source_key],same,
                pair_id=pair_id,run_dir=run_dir,progress=progress,max_new=32)


def loop_history(engine, rows, audit, run_dir, progress):
    by_id={r['record_id']:r for r in rows}
    for a in audit:
        if not a['loop_probe_eligible'] or a['source_id'] not in by_id:
            continue
        row=by_id[a['source_id']]; cycle=a['exact_cycle']
        unit=cycle['unit_token_ids']; before=row['generated_token_ids'][:cycle['start']]
        states={}; cases={}
        for copies in [1,2,4,8]:
            suffix=before+unit*copies
            key=row['record_id']+f'__loop_{copies}'
            cases[key]={'key':key,'record_id':row['record_id'],'copies':copies,'history_control':'repeat',
                'prompt_token_ids':row['prompt_token_ids'],'suffix_token_ids':suffix,'method':'prefill_all'}
        for seed in [41,97]:
            rng=random.Random(seed); earlier=[]
            for _ in range(7):
                piece=list(unit); rng.shuffle(piece); earlier+=piece
            suffix=before+earlier+unit
            assert len(suffix)==len(before)+8*len(unit)
            assert Counter(suffix)==Counter(before+unit*8)
            assert suffix[-len(unit):]==unit
            key=row['record_id']+f'__loop_8_shuffle{seed}'
            cases[key]={'key':key,'record_id':row['record_id'],'copies':8,
                'history_control':f'shuffle_{seed}','seed':seed,
                'prompt_token_ids':row['prompt_token_ids'],'suffix_token_ids':suffix,'method':'prefill_all'}
        for key,case in cases.items():
            progress('loop_history',key)
            suffix=case['suffix_token_ids']
            meta=dict(case,unit_token_ids=unit,unit_text=engine.tok.decode(unit),
                suffix_text=engine.tok.decode(suffix),
                equals_observed_natural_prefix=suffix==row['generated_token_ids'][:len(suffix)])
            append_row(run_dir/'loop_inputs.jsonl',meta)
            state,logits,info=engine.state(case['prompt_token_ids'],suffix,capture=True,method='prefill_all')
            states[key]=save_capture(info,key,run_dir/'vectors')
            score=engine.score_cycle(state,unit)
            del state,logits
            state,_,_=engine.state(case['prompt_token_ids'],suffix,method='prefill_all')
            generated=engine.generate(state,48,unit)
            append_row(run_dir/'loop_history.jsonl',dict(probe_id=key,record_id=row['record_id'],
                term=row['term'],shots=row['shots'],variant=row['variant'],copies=case['copies'],
                history_control=case['history_control'],period=len(unit),unit_text=meta['unit_text'],
                equals_observed_natural_prefix=meta['equals_observed_natural_prefix'],
                continuation_score=score,**info,**generated))
            del state
            cleanup()
        if row['family']=='instruct' and row['term']=='craft':
            one=row['record_id']+'__loop_1'; eight=row['record_id']+'__loop_8'
            four=row['record_id']+'__loop_4'
            for target_key,source_key in [(one,eight),(eight,one)]:
                # All three donors contain the same cycle, but are not assumed to
                # have identical EOS/non-EOS behavior; label the arm accurately.
                run_patch_set(engine,cases[target_key],cases[source_key],states[target_key],states[source_key],
                    (four,states[four],'same_cycle_history'),pair_id='loop_'+row['record_id'],run_dir=run_dir,
                    progress=progress,max_new=48,expected_cycle=unit)
