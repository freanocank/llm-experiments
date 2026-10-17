#!/usr/bin/env python3
"""Exercise COMET capacity boundaries without updating a policy model."""
import argparse
import json
from pathlib import Path
import shutil
import traceback

import numpy as np

from grpo_client import RewardClient
from sft_support import Recorder, read_jsonl, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    args = parser.parse_args()
    rec = Recorder(args.run_dir)
    root = Path(__file__).resolve().parents[1]
    client = None
    try:
        for name in ('check_grpo_overflow.py','grpo_client.py','grpo_reward_worker.py','grpo_rewards.py','sft_support.py'):
            shutil.copyfile(root/'scripts'/name, rec.root/'inputs'/name)
        original = read_jsonl(root/'runs/2026-09-22_grpo_c_02/outputs/rollouts.local.jsonl')[0]
        write_json(rec.root/'inputs/source_group.local.json', original)
        client = RewardClient(root, rec.root/'logs/reward_worker.log', 'mps')
        texts = [c['raw_text'] for c in original['candidates']]
        request = {'op':'reward','source':original['source'],'reference':original['reference'],
                   'diversity_weight':0.0,'output_overflow_policy':'reward_negative_one'}
        same = client.request(**request,candidates=texts)
        max_diff = max(abs(old['comet_raw']-new['comet_raw'])
                       for old,new in zip(original['candidates'],same['candidates']))
        if max_diff > 1e-6 or any(c['comet_output_overflow'] for c in same['candidates']):
            raise ValueError('Scoreable historical candidates changed')
        # Explicit failure injection, not synthetic training or evaluation data.
        long_text = original['reference']*100
        mixed = client.request(**request,candidates=[long_text,*texts[1:]])
        first = mixed['candidates'][0]
        if first['reward'] != -1 or first['comet_raw'] is not None or not first['comet_output_overflow']:
            raise ValueError('Unscorable candidate was truncated or assigned a fake score')
        if first['comet_token_lengths']['mt'] <= 512:
            raise ValueError('Boundary fixture did not exceed the limit')
        if not first['advantage'] < 0 or not all(np.isfinite(c['advantage']) for c in mixed['candidates']):
            raise ValueError('Mixed-group advantages are invalid')
        all_long = client.request(**request,candidates=[long_text]*4)
        if not all_long['zero_variance'] or any(c['advantage'] != 0 for c in all_long['candidates']):
            raise ValueError('All-unscorable group must skip the optimizer')
        source_error = None
        try:
            client.request(**{**request,'source':long_text},candidates=texts)
        except RuntimeError as error:
            source_error = str(error)
        if source_error != 'Reward worker: Training source/reference exceeds COMET limit':
            raise ValueError('Source overflow did not remain a hard error')
        client.close()
        worker_exited = client.process.poll() is not None
        client = None
        write_json(rec.root/'outputs/result.json',{'status':'PASS',
            'historical_score_max_difference':max_diff,'mixed_group':mixed,'all_overflow_group':all_long,
            'invalid_source_error':source_error,'worker_cleanup_after_error_passed':worker_exited,
            'policy_training_updates':0,'failure_injection_not_added_to_training':True,
            'test_or_challenge_access':False})
        rec.event('complete',historical_max_difference=max_diff,overflow_penalty=-1,worker_cleanup=worker_exited)
        rec.finish('complete','COMET_BOUNDARY_AND_CLEANUP_CHECKS_PASS')
    except BaseException as error:
        if client is not None:
            client.close()
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc())
        rec.event('failed',error=type(error).__name__,message=str(error))
        rec.finish('failed','NOT_PASSED')
        raise


if __name__ == '__main__':
    main()
