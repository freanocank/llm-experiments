"""Gated-MLP discovery and registered causal controls; no weight edits."""
from __future__ import annotations

from collections import Counter
from contextlib import AbstractContextManager
import random

import torch


@torch.inference_mode()
def discover(model, prompt, generated, onset, radius=30):
    """Observe input-token positions [s-r,s) and [s,s+r), full prefill."""
    assert onset >= radius and onset + radius <= len(generated)
    start = len(prompt) + onset
    captures, handles = {}, []
    for block, layer in enumerate(model.model.layers, 1):
        def capture(module, inputs, block=block):
            x = inputs[0][0]
            captures[block] = torch.stack([
                x[start-radius:start].float().mean(0),
                x[start:start+radius].float().mean(0)]).cpu()
        handles.append(layer.mlp.down_proj.register_forward_pre_hook(capture))
    try:
        state = model.model(input_ids=torch.tensor(
            [prompt + generated[:onset+radius]], device='mps'),
            use_cache=False, return_dict=True)
        del state
    finally:
        for h in handles:
            h.remove()
    means = torch.stack([captures[i] for i in range(1, 29)])
    assert means.shape == (28, 2, 18944) and torch.isfinite(means).all()
    return {'before': means[:, 0], 'after': means[:, 1],
            'delta': means[:, 1] - means[:, 0]}


def select_candidates(discovery, heldout, k):
    training = sorted(set(discovery) - {heldout})
    assert len(training) == 2 and heldout not in training
    scores = torch.stack([discovery[r]['delta'] for r in training]).mean(0)
    values, flat = scores.flatten().topk(k)
    assert bool((values > 0).all()), 'Not enough positive candidates'
    width = scores.shape[1]
    candidates = [{'rank': rank+1, 'block': int(i)//width+1,
                   'coordinate': int(i)%width, 'mean_delta': float(value)}
                  for rank, (i, value) in enumerate(zip(flat, values))]
    return {'heldout': heldout, 'training_records': training, 'k': k,
            'candidate_definition': 'post-gating product, input to down_proj',
            'candidates': candidates,
            'layer_counts': dict(sorted(Counter(c['block'] for c in candidates).items()))}


def random_coordinates(selection, seed, width=18944):
    selected = {}
    for c in selection['candidates']:
        selected.setdefault(c['block'], []).append(c['coordinate'])
    result = {}
    for block, target in sorted(selected.items()):
        available = sorted(set(range(width)) - set(target))
        result[block] = random.Random(seed + block*100003).sample(available, len(target))
    return result


class Intervention(AbstractContextManager):
    """Continuous coordinate intervention, including all prefill positions."""
    def __init__(self, model, selection, mode, random_set=None):
        assert mode in {'sham', 'target_zero', 'random_zero', 'random_energy'}
        self.model, self.mode = model, mode
        self.target = {}
        for c in selection['candidates']:
            self.target.setdefault(c['block'], []).append(c['coordinate'])
        self.random = random_set
        self.handles, self.stats = [], {}

    def __enter__(self):
        for block, target in sorted(self.target.items()):
            module = self.model.model.layers[block-1].mlp.down_proj
            target_ix = torch.tensor(target, device=module.weight.device)
            random_ix = (torch.tensor(self.random[block], device=module.weight.device)
                         if self.random is not None else None)
            self.stats[block] = {'calls': 0, 'positions': 0, 'max_relative_error':
                torch.zeros((), device=module.weight.device), 'max_scale':
                torch.zeros((), device=module.weight.device)}

            def hook(module, inputs, block=block, ti=target_ix, ri=random_ix):
                x = inputs[0]
                stat = self.stats[block]
                stat['calls'] += 1
                stat['positions'] += x.shape[0]*x.shape[1]
                if self.mode == 'sham':
                    return inputs
                y = x.clone()
                if self.mode == 'target_zero':
                    y[..., ti] = 0
                elif self.mode == 'random_zero':
                    y[..., ri] = 0
                else:
                    target_norm = x.index_select(-1, ti).float().norm(dim=-1, keepdim=True)
                    random_values = x.index_select(-1, ri).float()
                    scale = target_norm / random_values.norm(dim=-1, keepdim=True).clamp_min(1e-12)
                    replacement = (random_values - scale*random_values).to(x.dtype)
                    y[..., ri] = replacement
                    actual_norm = (replacement.float()-random_values).norm(dim=-1, keepdim=True)
                    error = (actual_norm-target_norm).abs()/target_norm.clamp_min(1e-12)
                    stat['max_relative_error'] = torch.maximum(stat['max_relative_error'], error.max())
                    stat['max_scale'] = torch.maximum(stat['max_scale'], scale.max())
                return (y,) + inputs[1:]

            self.handles.append(module.register_forward_pre_hook(hook))
        return self

    def __exit__(self, *exc):
        for handle in self.handles:
            handle.remove()

    def summary(self):
        return {str(block): {key: float(value) if torch.is_tensor(value) else value
                           for key, value in stat.items()}
                for block, stat in self.stats.items()}
