"""Offline Qwen inference, isolated KV branches and complete candidate scoring."""
from __future__ import annotations

import copy
from contextlib import nullcontext
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from radial_intervention import RadialScale


class CPUEmbedding(torch.nn.Module):
    """Keep the large vocabulary matrix on CPU; return FP32 activations to MPS."""
    def __init__(self, embedding, device):
        super().__init__()
        self.inner = embedding
        self.device = device

    @property
    def weight(self):
        return self.inner.weight

    def forward(self, ids):
        return self.inner(ids.cpu()).to(self.device)


class CPULMHead(torch.nn.Module):
    """Run the vocabulary projection in FP32 on CPU without changing weights."""
    def __init__(self, head):
        super().__init__()
        self.inner = head

    @property
    def weight(self):
        return self.inner.weight

    def forward(self, hidden):
        return self.inner(hidden.cpu())


def log_probabilities(logits):
    return torch.log_softmax(logits.detach().float().cpu().double(), dim=-1)


def distribution_difference(clean, changed):
    a, b = log_probabilities(clean), log_probabilities(changed)
    return {"max_logit_error": float((clean.float().cpu() - changed.float().cpu()).abs().max()),
            "kl_clean_to_changed": float((a.exp() * (a - b)).sum()),
            "argmax_changed": int(clean.argmax()) != int(changed.argmax())}


def cache_arrays(cache):
    return [(layer.keys, layer.values) for layer in cache.layers if layer.keys is not None]


def clone_cache(cache):
    cloned = copy.deepcopy(cache)
    for original, copied in zip(cache_arrays(cache), cache_arrays(cloned)):
        assert all(a.data_ptr() != b.data_ptr() for a, b in zip(original, copied))
    return cloned


class Engine:
    def __init__(self, model_path: Path, protocol):
        torch.set_num_threads(4)
        self.device = torch.device(protocol["device"])
        torch.random.default_generator.manual_seed(protocol["seed"])
        if self.device.type == "mps":
            torch.mps.manual_seed(protocol["seed"])
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True, use_fast=True)
        initial_device = "cpu" if protocol.get("cpu_vocab") else str(self.device)
        self.model = AutoModelForCausalLM.from_pretrained(model_path, local_files_only=True,
                                                       dtype=getattr(torch, protocol["dtype"]), device_map={"": initial_device},
                                                       attn_implementation=protocol["attention"])
        if protocol.get("cpu_vocab"):
            self.model.model.layers.to(self.device)
            self.model.model.norm.to(self.device)
            self.model.model.rotary_emb.to(self.device)
            self.model.model.embed_tokens = CPUEmbedding(self.model.model.embed_tokens, self.device)
            self.model.lm_head = CPULMHead(self.model.lm_head)
        self.model.eval()
        self.protocol = protocol
        eos = self.model.generation_config.eos_token_id
        self.eos_ids = {eos} if isinstance(eos, int) else set(eos)
        self.forward_calls = 0

    def forward(self, ids, cache=None, keep=1, use_cache=True):
        self.forward_calls += 1
        tensor = torch.tensor([ids], device=self.device, dtype=torch.long)
        total_length = len(ids) + (int(cache.get_seq_length()) if cache is not None else 0)
        output = self.model(input_ids=tensor, attention_mask=torch.ones((1, total_length), device=self.device, dtype=torch.long),
                            past_key_values=cache, use_cache=use_cache, logits_to_keep=keep)
        if not bool(torch.isfinite(output.logits).all()):
            raise FloatingPointError("Model produced nonfinite logits; do not score or silently continue")
        return output

    def prefill(self, case, layer=None, alpha=1.0, position=None):
        hook = None if layer is None else RadialScale(self.model.model.layers[layer], case["target_position"] if position is None else position,
                                                     alpha, len(case["input_ids"]))
        with hook if hook is not None else nullcontext():
            output = self.forward(case["input_ids"])
        return output.logits[0, -1].detach().float().cpu(), output.past_key_values, hook.to_dict() if hook else None

    def score_cached(self, first, cache, ids):
        branch = clone_cache(cache)
        scores = []
        logits = first
        for index, token in enumerate(ids):
            scores.append(float(log_probabilities(logits)[token]))
            if index + 1 < len(ids):
                output = self.forward([token], branch)
                branch, logits = output.past_key_values, output.logits[0, -1].detach().float().cpu()
        return {"token_ids": ids, "token_logprobs": scores, "total_logprob": sum(scores), "mean_logprob": sum(scores) / len(scores)}

    def score_uncached(self, case, ids, layer=None, alpha=1.0, position=None):
        sequence = case["input_ids"] + ids
        hook = None if layer is None else RadialScale(self.model.model.layers[layer], case["target_position"] if position is None else position, alpha, len(sequence))
        indices = torch.arange(len(case["input_ids"]) - 1, len(sequence) - 1, device=self.device)
        with hook if hook is not None else nullcontext():
            output = self.forward(sequence, keep=indices, use_cache=False)
        logits = output.logits[0].detach().float().cpu()
        scores = [float(log_probabilities(row)[token]) for row, token in zip(logits, ids)]
        return {"token_ids": ids, "token_logprobs": scores, "total_logprob": sum(scores), "mean_logprob": sum(scores) / len(scores)}, logits

    def generate_cached(self, first, cache):
        branch = clone_cache(cache)
        logits, tokens, scores = first, [], []
        for _ in range(self.protocol["max_new_tokens"]):
            token = int(logits.argmax())
            tokens.append(token)
            scores.append(float(log_probabilities(logits)[token]))
            if token in self.eos_ids:
                break
            output = self.forward([token], branch)
            branch, logits = output.past_key_values, output.logits[0, -1].detach().float().cpu()
        return {"token_ids": tokens, "token_logprobs": scores, "text": self.tokenizer.decode(tokens, skip_special_tokens=True),
                "raw_text": self.tokenizer.decode(tokens, skip_special_tokens=False),
                "stop_reason": "eos" if tokens and tokens[-1] in self.eos_ids else "length_cap"}

    def condition(self, case, layer=None, alpha=1.0, position=None):
        first, cache, hook = self.prefill(case, layer, alpha, position)
        length = int(cache.get_seq_length())
        candidates = {name: self.score_cached(first, cache, ids) for name, ids in case["candidate_ids"].items()}
        generated = self.generate_cached(first, cache)
        assert int(cache.get_seq_length()) == length
        top = torch.topk(first, 10)
        lp = log_probabilities(first)
        margin = candidates["correct"]["total_logprob"] - candidates["competing"]["total_logprob"]
        mean_margin = candidates["correct"]["mean_logprob"] - candidates["competing"]["mean_logprob"]
        record = {"sample_id": case["id"], "lemma": case["lemma"], "sense": case["sense"], "split": case["split"],
                  "prompt_sha256": case["prompt_sha256"], "input_ids": case["input_ids"],
                  "target_char_range": case["target_char_range"], "target_position": case["target_position"],
                  "readout_position": case["readout_position"], "intervened_position": case["target_position"] if position is None else position,
                  "layer": layer, "alpha": alpha, "dtype": self.protocol["dtype"], "cpu_vocab": bool(self.protocol.get("cpu_vocab")), "hook": hook, "candidates": candidates,
                  "candidate_margin": margin, "mean_candidate_margin": mean_margin, "generation": generated,
                  "eos_probability_first": float(sum(lp[t].exp() for t in self.eos_ids)),
                  "top_tokens": [{"id": int(t), "text": self.tokenizer.decode([int(t)]), "logit": float(v), "probability": float(lp[t].exp())} for t, v in zip(top.indices, top.values)]}
        return record, first.numpy()


def save_logits(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **records)
