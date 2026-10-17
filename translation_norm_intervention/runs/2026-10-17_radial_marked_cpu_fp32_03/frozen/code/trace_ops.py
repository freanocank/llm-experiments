"""Explicit decoder-module snapshots, causal-prefix checks and shared-prefix probes."""
from __future__ import annotations

from contextlib import nullcontext

import torch

from model_ops import distribution_difference
from radial_intervention import RadialScale


class Capture:
    def __init__(self, model):
        self.model = model
        self.values = {}
        self.handles = []

    def save(self, key, value):
        if isinstance(value, tuple):
            value = value[0]
        self.values[key] = value.detach().float().cpu().clone()

    def __enter__(self):
        for index, block in enumerate(self.model.model.layers):
            self.handles.append(block.register_forward_pre_hook(lambda m, a, k, i=index: self.save(f"{i}:block_input", a[0] if a else k["hidden_states"]), with_kwargs=True))
            for name, module in [("input_norm", block.input_layernorm), ("attention", block.self_attn), ("mlp", block.mlp), ("block_output", block)]:
                self.handles.append(module.register_forward_hook(lambda m, a, out, i=index, n=name: self.save(f"{i}:{n}", out)))
            self.handles.append(block.post_attention_layernorm.register_forward_pre_hook(lambda m, a, i=index: self.save(f"{i}:attention_residual", a[0])))
        norm = self.model.model.norm
        self.handles.append(norm.register_forward_pre_hook(lambda m, a: self.save("final:before_norm", a[0])))
        self.handles.append(norm.register_forward_hook(lambda m, a, out: self.save("final:after_norm", out)))
        return self

    def __exit__(self, *args):
        for handle in self.handles:
            handle.remove()


def snapshots(engine, case, layer=None, alpha=1.0):
    hook = RadialScale(engine.model.model.layers[layer], case["target_position"], alpha, len(case["input_ids"])) if layer is not None else None
    with hook if hook else nullcontext():
        with Capture(engine.model) as capture:
            output = engine.forward(case["input_ids"])
    return capture.values, output.logits[0, -1].detach().float().cpu()


def compare_snapshots(case, clean, changed):
    positions = {"source": case["target_position"], "previous": case["target_position"] - 1, "readout": case["readout_position"]}
    records = []
    for node, original in clean.items():
        modified = changed[node]
        prefix_error = float((original[:, :case["target_position"]] - modified[:, :case["target_position"]]).abs().max())
        for role, position in positions.items():
            a, b = original[0, position].double(), modified[0, position].double()
            records.append({"node": node, "role": role, "position": position,
                            "norm_ratio": float(b.norm() / a.norm()),
                            "cosine": float(torch.dot(a, b) / (a.norm() * b.norm())),
                            "l2_difference": float((a - b).norm()), "max_abs_difference": float((a - b).abs().max()),
                            "causal_prefix_max_error": prefix_error})
    return records


def shared_prefix_probe(engine, case, prefix, layer, alpha):
    clean_logits, clean_cache, _ = engine.prefill(case)
    changed_logits, changed_cache, _ = engine.prefill(case, layer, alpha)
    results = []
    for count in range(len(prefix) + 1):
        difference = distribution_difference(clean_logits, changed_logits)
        ids = case["input_ids"] + prefix[:count]
        hook = RadialScale(engine.model.model.layers[layer], case["target_position"], alpha, len(ids))
        with hook:
            rebuilt = engine.forward(ids, use_cache=False).logits[0, -1].detach().float().cpu()
        equivalence = distribution_difference(changed_logits, rebuilt)
        results.append({"prefix_token_ids": prefix[:count], **difference,
                        "cached_vs_reapplied_uncached_max_error": equivalence["max_logit_error"]})
        if count < len(prefix):
            a = engine.forward([prefix[count]], clean_cache)
            b = engine.forward([prefix[count]], changed_cache)
            clean_cache, changed_cache = a.past_key_values, b.past_key_values
            clean_logits, changed_logits = a.logits[0, -1].detach().float().cpu(), b.logits[0, -1].detach().float().cpu()
    return results
