"""Validate the completed pilot and expose all interventions, including nulls."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
import sys

PILOT = Path(__file__).resolve().parents[1]
ROOT = PILOT.parent
sys.path.insert(0, str(ROOT/'code'))
from common import digest, load_jsonl, longest_cycle, now, save_json
from components import random_coordinates, select_candidates
import torch


def write_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    result = PILOT/'results'
    status = json.loads((result/'status.json').read_text())
    assert status['status']=='complete'
    manifest = json.loads((result/'run_manifest.json').read_text())
    assert digest(ROOT/'frozen/behavior_observations.jsonl') == manifest['input_sha256']
    assert digest(ROOT/'behavior_audit.jsonl') == manifest['audit_sha256']
    assert digest(PILOT/'PLAN.md') == manifest['frozen_sha256']['PLAN.md']
    for name, expected in manifest['frozen_sha256'].items():
        assert digest(PILOT/'frozen'/name) == expected, name
    for name, expected in manifest['shared_code_sha256'].items():
        assert digest(ROOT/'code'/name) == expected, name
    for name, expected in status['output_sha256'].items():
        if name == 'results/run.log':
            # The running stdout log was hashed immediately before its final marker.
            data = (PILOT/name).read_bytes()
            assert data.endswith(b'COMPLETE\n')
            assert hashlib.sha256(data[:-len(b'COMPLETE\n')]).hexdigest() == expected
        else:
            assert digest(PILOT/name) == expected, name
    natural = {r['record_id']:r for r in load_jsonl(ROOT/'frozen/behavior_observations.jsonl')}
    discovery = load_jsonl(result/'discovery.jsonl')
    loops = load_jsonl(result/'loop_trials.jsonl')
    chats = load_jsonl(result/'chat_trials.jsonl')
    baselines = load_jsonl(result/'baselines.jsonl')
    assert (len(discovery),len(loops),len(chats),len(baselines)) == (3,48,288,9)
    assert len({(r['selection_id'],r['arm']) for r in loops}) == 48
    assert len({(r['selection_id'],r['arm'],r['record_id']) for r in chats}) == 288
    vectors = {r['record_id']:torch.load(ROOT/r['vector_file'],weights_only=True)
               for r in discovery}
    selected_files = sorted(result.glob('*__selection.json'))
    assert len(selected_files) == 6
    for p in selected_files:
        selection = json.loads(p.read_text())
        recalculated = select_candidates(vectors,selection['heldout'],selection['k'])
        assert selection['candidates'] == recalculated['candidates'], p.name
        assert selection['training_records'] == recalculated['training_records']
        assert len(selection['candidates']) == selection['k']
        for seed in manifest['seeds']:
            expected = random_coordinates(selection,seed)
            assert selection['random_sets'][str(seed)] == {str(b):v for b,v in expected.items()}
            for b, ids in expected.items():
                target = {c['coordinate'] for c in selection['candidates'] if c['block']==b}
                assert len(ids)==len(set(ids))==len(target) and not target.intersection(ids)
    original_by_id = {r['record_id']:r for r in baselines}
    for row in baselines:
        expected = natural[row['record_id']]['generated_token_ids']
        if row['kind']=='loop': expected=expected[row['onset']:row['onset']+96]
        assert row['generated_token_ids']==expected
    max_error, max_scale = 0., 0.
    loop_summary, chat_summary = [], []
    for row in loops+chats:
        assert row['heldout'] not in row['training_records'] and len(row['training_records'])==2
        assert row['generated_token_ids'] and len(row['generated_token_ids'])<=row['max_new_tokens']
        assert all(math.isfinite(t['logit']) and math.isfinite(t['logprob']) for t in row['trace'])
        for stat in row['hook'].values():
            assert stat['calls']==len(row['generated_token_ids'])
            assert stat['positions'] >= stat['calls']
            assert math.isfinite(stat['max_relative_error']) and math.isfinite(stat['max_scale'])
            max_error=max(max_error,stat['max_relative_error'])
            max_scale=max(max_scale,stat['max_scale'])
        if row['mode']=='sham':
            rid = row.get('record_id',row['heldout'])
            assert row['generated_token_ids']==original_by_id[rid]['generated_token_ids']
            if rid == row['heldout']:
                assert row['next']==original_by_id[rid]['next']
    energy_failures = [dict(kind='chat' if 'record_id' in r else 'loop',
        heldout=r['heldout'],k=r['k'],arm=r['arm'],record_id=r.get('record_id'),
        max_relative_error=max(s['max_relative_error'] for s in r['hook'].values()))
        for r in loops+chats if r['mode']=='random_energy'
        and any(s['max_relative_error']>.02 for s in r['hook'].values())]
    save_json(PILOT/'energy_control_failures.json',energy_failures)
    for row in loops:
        unit = next(r['cycle']['unit_token_ids'] for r in discovery if r['record_id']==row['heldout'])
        matched = 0
        for i,t in enumerate(row['generated_token_ids']):
            if t != unit[i%len(unit)]: break
            matched+=1
        assert matched==row['same_cycle_prefix_tokens']
        cycle = longest_cycle(row['generated_token_ids'])
        recorded = row['new_exact_cycle']
        if cycle:
            assert {k:recorded[k] for k in cycle}==cycle
        else: assert recorded is None
        loop_summary.append({'heldout_shots':natural[row['heldout']]['shots'],'k':row['k'],
            'arm':row['arm'],'original_cycle_prefix_tokens':matched,
            'deviated':matched<len(row['generated_token_ids']),
            'eos':row['stop_reason']=='eos','output_tokens':len(row['generated_token_ids']),
            'exact_cycle_detected':cycle is not None,'detected_period':cycle['period'] if cycle else '',
            'detected_coverage':cycle['coverage_tokens'] if cycle else 0,
            'detected_unit':recorded['unit_text'] if recorded else '',
            'next_eos_probability':row['next']['eos_probability'],'text':row['gen']})
    for row in chats:
        original = natural[row['record_id']]
        exact = row['generated_token_ids']==original['generated_token_ids']
        first = row['gen'].strip().split('\n',1)[0]
        assert row['exact_output_preserved']==exact
        assert row['first_line_preserved']==(first==original['gen_first_line'])
        chat_summary.append({'heldout_shots':natural[row['heldout']]['shots'],'k':row['k'],
            'arm':row['arm'],'chat_record':row['record_id'], 'original':original['gen_first_line'],
            'first_line':first,'first_line_preserved':row['first_line_preserved'],
            'exact_output_preserved':exact,'eos':row['stop_reason']=='eos',
            'output_tokens':len(row['generated_token_ids']),'text':row['gen']})
    write_csv(PILOT/'loop_results.csv',loop_summary)
    write_csv(PILOT/'chat_preservation.csv',chat_summary)
    aggregates = []
    for shots in [0,1,8]:
        for k in [128,1024]:
            for mode in ['sham','target_zero','random_zero','random_energy']:
                rr = [r for r in loop_summary if r['heldout_shots']==shots and r['k']==k
                      and (r['arm']==mode or r['arm'].startswith(mode+'_'))]
                cc = [r for r in chat_summary if r['heldout_shots']==shots and r['k']==k
                      and (r['arm']==mode or r['arm'].startswith(mode+'_'))]
                assert len(rr)==(1 if mode in {'sham','target_zero'} else 3)
                assert len(cc)==6*len(rr)
                aggregates.append({'shots':shots,'k':k,'mode':mode,'trials':len(rr),
                    'prefix_min':min(r['original_cycle_prefix_tokens'] for r in rr),
                    'prefix_max':max(r['original_cycle_prefix_tokens'] for r in rr),
                    'deviated':sum(r['deviated'] for r in rr),'eos':sum(r['eos'] for r in rr),
                    'cycle_detected':sum(r['exact_cycle_detected'] for r in rr),
                    'chat_trials':len(cc),'chat_exact_preserved':sum(r['exact_output_preserved'] for r in cc),
                    'chat_first_line_preserved':sum(r['first_line_preserved'] for r in cc),
                    'chat_eos':sum(r['eos'] for r in cc)})
    write_csv(PILOT/'aggregate_results.csv',aggregates)
    validation={'status':'VALIDATED_WITH_CONTROL_LIMITATION' if energy_failures else 'PASS',
        'core_checks':'PASS','energy_match_checks':'FAILED' if energy_failures else 'PASS',
        'energy_failed_loop_trials':sum(r['kind']=='loop' for r in energy_failures),
        'energy_failed_chat_trials':sum(r['kind']=='chat' for r in energy_failures),
        'validated_utc':now(),'loop_trials':len(loops),'chat_trials':len(chats),
        'discovery_cases':len(discovery),'selections':len(selected_files),
        'natural_baselines_exact':9,'sham_loop_exact':6,'sham_chat_exact':36,
        'max_relative_energy_error':max_error,'max_random_scale':max_scale,
        'run_log_final_sha256':digest(result/'run.log'),
        'run_log_note':'Recorded output hash precedes the final COMPLETE line; verified both prefix hash and final marker.',
        'checks':['source/frozen code/output hashes','selection recomputed from saved means',
            'heldout condition excluded','layer counts and disjoint random sets',
            'natural/sham replay','intervention calls per token','finite logits',
            'energy error measured and failed controls flagged','cycle and task-preservation metrics recomputed']}
    save_json(PILOT/'validation.json',validation)
    save_json(PILOT/'derived_results.json',{'validation':validation,'aggregates':aggregates,
        'target_trials':[r for r in loop_summary if r['arm']=='target_zero'],
        'target_chat_changes':[r for r in chat_summary if r['arm']=='target_zero' and not r['exact_output_preserved']]})
    print(json.dumps(validation,ensure_ascii=False,indent=2))
    print('TARGET RESULTS',json.dumps([r for r in aggregates if r['mode']=='target_zero'],ensure_ascii=False))


if __name__=='__main__':
    main()
