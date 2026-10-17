"""Frozen EN→ZH reward definitions, separate from policy optimization."""
import math
import re
import numpy as np
import sacrebleu

PROTECTED = re.compile(r"\[[^\[\]]*\]|\$[^$\r\n]+\$|@[^@!\s]+!|#!|#[A-Za-z_][A-Za-z_0-9]*(?::[\w.+-]+)?(?:;[A-Za-z_][A-Za-z_0-9]*(?::[\w.+-]+)?)*")


def visible_length(text):
    text = PROTECTED.sub('', text)
    text = re.sub(r'\\[ntr]', '', text)
    return sum(not char.isspace() for char in text)


def bleu(hypothesis, reference):
    if not hypothesis.strip() or not reference.strip():
        return 0.0
    return sacrebleu.sentence_bleu(hypothesis, [reference], tokenize='zh',
        smooth_method='exp', use_effective_order=True).score / 100.0


def combine(source, reference, candidates, comet_scores, diversity_weight):
    if len(candidates) != len(comet_scores) or len(candidates) < 2:
        raise ValueError('A complete candidate group is required')
    reference_length = visible_length(reference)
    if reference_length == 0:
        raise ValueError('Zero visible reference length')
    results = []
    for i, (text, comet) in enumerate(zip(candidates, comet_scores)):
        if not math.isfinite(comet):
            raise ValueError('Nonfinite COMET reward')
        hypothesis = text.strip()
        others = [value.strip() for j, value in enumerate(candidates) if j != i and value.strip()]
        diversity = 1.0 - sum(bleu(hypothesis, other) for other in others) / len(others) if hypothesis and others else 0.0
        generated_length = visible_length(hypothesis)
        length = max(-abs(math.log(generated_length / reference_length)), -2.0) if generated_length else -2.0
        components = {'comet_raw':float(comet), 'comet':float(np.clip(comet,0,1)),
            'bleu':bleu(hypothesis,reference), 'diversity':diversity, 'length':length,
            'visible_length':generated_length, 'reference_visible_length':reference_length,
            'empty':not bool(hypothesis)}
        components['reward'] = (-1.0 if not hypothesis else
            .4*components['comet'] + .3*components['bleu'] + diversity_weight*diversity + .1*length)
        results.append(components)
    rewards = np.array([row['reward'] for row in results], dtype=np.float64)
    std = float(rewards.std(ddof=1))
    advantages = (rewards - rewards.mean()) / (std + 1e-4)
    for row, advantage in zip(results, advantages):
        row['advantage'] = float(advantage)
    return {'candidates':results, 'mean_reward':float(rewards.mean()), 'reward_std':std,
            'zero_variance':std <= 1e-12, 'advantage_epsilon':1e-4, 'std_ddof':1}
