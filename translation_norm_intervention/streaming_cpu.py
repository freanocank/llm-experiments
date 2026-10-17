"""Keep original low-precision weights; cast each operation's weights to FP32.

This changes storage and allocation, not weight values or arithmetic precision.
Conventional-loader parity was measured on 1.5B. The 7B run separately passed
its frozen numerical gates; full-resident conventional 7B parity was not run.
"""
from __future__ import annotations

from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

from model_ops import Engine


class FloatEmbedding(nn.Module):
    def __init__(self, original):
        super().__init__()
        self.original = original

    @property
    def weight(self):
        return self.original.weight

    def forward(self, ids):
        return self.original(ids).float()


class FloatLinear(nn.Module):
    def __init__(self, original):
        super().__init__()
        self.original = original

    @property
    def weight(self):
        return self.original.weight

    def forward(self, value):
        bias = self.original.bias
        return F.linear(value.float(), self.original.weight.float(),
                        None if bias is None else bias.float())


def convert_storage(module):
    counts = {"linear": 0, "embedding": 0}
    for name, child in list(module.named_children()):
        if isinstance(child, nn.Linear):
            setattr(module, name, FloatLinear(child))
            counts["linear"] += 1
        elif isinstance(child, nn.Embedding):
            setattr(module, name, FloatEmbedding(child))
            counts["embedding"] += 1
        else:
            nested = convert_storage(child)
            for key in counts:
                counts[key] += nested[key]
            # Small norm parameters/buffers stay FP32, as in conventional loading.
            for parameter in child.parameters(recurse=False):
                if parameter.is_floating_point():
                    parameter.data = parameter.data.float()
            for buffer_name, buffer in child.named_buffers(recurse=False):
                if buffer.is_floating_point():
                    setattr(child, buffer_name, buffer.float())
    return counts


class StreamingCPUEngine(Engine):
    def __init__(self, model_path: Path, protocol):
        if protocol["device"] != "cpu" or protocol["dtype"] != "float32":
            raise ValueError("Streaming loader is CPU FP32 only")
        torch.set_num_threads(4)
        torch.manual_seed(protocol["seed"])
        self.device = torch.device("cpu")
        self.protocol = protocol
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True, use_fast=True)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path, local_files_only=True, dtype=torch.bfloat16,
            device_map={"": "cpu"}, attn_implementation="eager")
        self.model.eval().requires_grad_(False)
        self.storage_conversion = convert_storage(self.model)
        eos = self.model.generation_config.eos_token_id
        self.eos_ids = {eos} if isinstance(eos, int) else set(eos)
        self.forward_calls = 0
