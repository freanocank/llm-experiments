#!/usr/bin/env python3
"""Verify the real reward service against frozen diagnostics before training."""
import argparse
import json
import math
from pathlib import Path
import shutil
from grpo_client import RewardClient
from metricx_rewards import combine
from sft_support import read_jsonl, sha, write_json, utc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    cases = read_jsonl(root/'reports/metricx-preflight-20260922/diagnostic-scores.local.jsonl')
    client = RewardClient(root, output/'worker.log', 'mps', metric='metricx')
    try:
        scores = client.request(op='score', samples=[{'src':r['source'], 'ref':r['reference'], 'mt':r['hypothesis']} for r in cases])
        errors = [abs(a-b['score']) for a,b in zip(scores['scores'],cases)]
        assert len(errors) == 34 and max(errors) < .002
        write_json(output/'diagnostic-service-scores.json', scores)
        group = read_jsonl(root/'runs/2026-09-22_grpo_c_02/outputs/rollouts.local.jsonl')[0]
        texts = [r['raw_text'] for r in group['candidates']]
        results = {}
        for diversity in (0.0, .2):
            result = client.request(op='reward', source=group['source'], reference=group['reference'], candidates=texts, diversity_weight=diversity, output_overflow_policy='preserve_and_fail')
            assert len(result['candidates']) == 4
            assert abs(sum(c['advantage'] for c in result['candidates'])) < 1e-10
            for row in result['candidates']:
                assert not any('comet' in key.lower() for key in row)
                expected = -1 if row['empty'] else .4*(1-row['metricx_raw']/25)+.3*row['bleu']+diversity*row['diversity']+.1*row['length']
                assert math.isclose(expected, row['reward'], rel_tol=0, abs_tol=1e-12)
            results[str(diversity)] = result
        for c,d in zip(results['0.0']['candidates'], results['0.2']['candidates']):
            assert c['metricx_raw'] == d['metricx_raw']
            if not c['empty']:
                assert abs(d['reward']-c['reward']-.2*c['diversity']) < 1e-12
        equal = combine('真实参考译文。', ['真实参考译文。']*4, [2.0]*4, 0)
        assert equal['zero_variance'] and all(r['advantage'] == 0 for r in equal['candidates'])
        better = combine('真实参考译文。', ['真实参考译文。']*4, [0,5,10,25], 0)
        assert better['candidates'][0]['advantage'] > 0 > better['candidates'][-1]['advantage']
        missing_rejected = False
        try:
            combine('真实参考译文。', ['真实参考译文。']*4, [2,None,2,2], 0)
        except ValueError:
            missing_rejected = True
        assert missing_rejected
        overflow_rejected = False
        try:
            client.request(op='reward', source=group['source'], reference=group['reference'], candidates=[texts[0], '完整译文。'*5000, texts[2], texts[3]], diversity_weight=0, output_overflow_policy='preserve_and_fail')
        except RuntimeError as error:
            overflow_rejected = 'exceeds 1536' in str(error)
        assert overflow_rejected
        write_json(output/'real-group-rewards.local.json', {'source':group['source'],'reference':group['reference'],'candidates':texts,'results':results})
        write_json(output/'result.json', {'status':'PASS','utc':utc(),'diagnostics_reproduced':34,
            'max_abs_difference':max(errors),'real_candidates_scored_per_group':4,
            'long_fixture_tokens_including_eos':scores['input_tokens_including_eos'][-1],
            'reward_math_verified':True,'quality_direction_verified':True,'zero_variance_verified':True,
            'missing_score_rejected':missing_rejected,'overflow_rejected_without_score':overflow_rejected,
            'original_failed_candidate_reproduced':False,'test_or_challenge_read':False})
        for name in ('check_metricx_reward.py','metricx_reward_worker.py','metricx_rewards.py','grpo_client.py','grpo_rewards.py','sft_support.py'):
            shutil.copyfile(root/'scripts'/name, output/name)
        write_json(output/'manifest.json',{'files':[{'path':p.name,'sha256':sha(p)} for p in sorted(output.iterdir()) if p.is_file() and p.name!='worker.log']})
        print(json.dumps(json.loads((output/'result.json').read_text()),ensure_ascii=False),flush=True)
    finally:
        client.close()


if __name__ == '__main__':
    main()
