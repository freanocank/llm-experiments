"""Versioned MetricX reward adaptation; it does not emit COMET scores."""
import math
import numpy as np
from grpo_rewards import bleu, visible_length


def combine(reference, candidates, scores, diversity_weight):
    if len(candidates) != len(scores) or len(candidates) < 2:
        raise ValueError('Every candidate must have a full-input score')
    if diversity_weight not in (0.0, 0.2):
        raise ValueError('Reward weights differ from the declared protocol')
    reference_length = visible_length(reference)
    if not reference_length:
        raise ValueError('Zero visible reference length')
    results = []
    for i, (text, score) in enumerate(zip(candidates, scores)):
        if score is None or not math.isfinite(score) or not 0 <= score <= 25:
            raise ValueError('Missing or invalid MetricX score; no fabricated reward')
        hypothesis = text.strip()
        others = [t.strip() for j, t in enumerate(candidates) if j != i and t.strip()]
        diversity = 1 - sum(bleu(hypothesis, t) for t in others)/len(others) if hypothesis and others else 0.0
        length = visible_length(hypothesis)
        penalty = max(-abs(math.log(length/reference_length)), -2.0) if length else -2.0
        row = {'metricx_raw': float(score), 'quality': 1-float(score)/25,
               'bleu': bleu(hypothesis, reference), 'diversity': diversity, 'length': penalty,
               'visible_length': length, 'reference_visible_length': reference_length,
               'empty': not bool(hypothesis)}
        row['reward'] = (-1.0 if row['empty'] else
                         .4*row['quality'] + .3*row['bleu'] + diversity_weight*diversity + .1*penalty)
        results.append(row)
    values = np.array([r['reward'] for r in results], dtype=np.float64)
    std = float(values.std(ddof=1))
    for row, advantage in zip(results, (values-values.mean())/(std+1e-4)):
        row['advantage'] = float(advantage)
    return {'candidates': results, 'mean_reward': float(values.mean()), 'reward_std': std,
            'zero_variance': std <= 1e-12, 'advantage_epsilon': 1e-4, 'std_ddof': 1,
            'quality_metric': 'MetricX-24-Hybrid-Large', 'quality_mapping': '1 - raw_score / 25'}
