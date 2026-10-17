"""One-shot, single-position residual scaling with a PyTorch pre-forward hook.

This file does not load a model or run the complete translation experiment.
Attach it to a decoder BLOCK, before its input normalization, not to the
normalization output. Tested locally with small tensors; pretrained-model
and KV-cache integration must still pass the checks in experiment_spec.md.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

import torch
from torch import Tensor, nn


@dataclass(frozen=True)
class ScaleLog:
    position: int
    scale: float
    sequence_length: int
    dtype: str
    norm_before: float
    norm_after: float
    norm_ratio: float
    cosine_before_after: float


class RadialScale:
    """Scale one residual vector once during the first full-prompt forward.

    Requirements: batch size 1, a three-dimensional hidden-state tensor,
    either the first positional argument or keyword ``hidden_states``.
    ``expected_sequence_length`` is the length of the actual first forward:
    prompt length for prefill, prompt+candidate length for uncached scoring.
    A second forward in the same context is intentionally left untouched.
    Do not reuse this object for another condition; create a fresh object.
    """

    def __init__(
        self,
        block: nn.Module,
        position: int,
        scale: float,
        expected_sequence_length: int,
    ) -> None:
        if not isinstance(position, int) or position < 0:
            raise ValueError("position must be a non-negative integer")
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("Use finite scale > 0; zero/negative scales are different experiments")
        if expected_sequence_length <= position:
            raise ValueError("position must be inside expected_sequence_length")
        self.block = block
        self.position = position
        self.scale = float(scale)
        self.expected_sequence_length = expected_sequence_length
        self.calls = 0
        self.interventions = 0
        self.log: ScaleLog | None = None
        self._handle: Any = None
        self._used = False

    def _hook(
        self, module: nn.Module, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> tuple[tuple[Any, ...], dict[str, Any]] | None:
        self.calls += 1
        if self.interventions:
            return None

        positional = bool(args)
        h = args[0] if positional else kwargs.get("hidden_states")
        if not isinstance(h, Tensor) or h.ndim != 3:
            raise ValueError("Expected hidden_states with shape [1, sequence, hidden]")
        if h.shape[0] != 1 or h.shape[1] != self.expected_sequence_length:
            raise ValueError(
                f"Expected [1, {self.expected_sequence_length}, hidden]; got {tuple(h.shape)}. "
                "Check prompt length, batching and prefill/decode timing."
            )
        if not h.is_floating_point():
            raise TypeError("Hidden states must have a floating dtype")

        measurement_dtype = torch.float64 if h.dtype == torch.float64 else torch.float32
        before = h[0, self.position].detach().to(measurement_dtype).clone()
        if not bool(torch.isfinite(before).all()) or float(before.norm()) == 0:
            raise ValueError("The selected hidden state must be finite and nonzero")
        modified = h.clone()  # Never modify a saved clean activation in place.
        modified[0, self.position] = (before * self.scale).to(h.dtype)
        after = modified[0, self.position].detach().to(measurement_dtype).clone()
        if not bool(torch.isfinite(after).all()) or float(after.norm()) == 0:
            raise ValueError("Scaling overflowed or underflowed in the model dtype")

        nb, na = float(before.norm()), float(after.norm())
        cosine = float(torch.dot(before, after) / (before.norm() * after.norm()))
        self.log = ScaleLog(
            position=self.position,
            scale=self.scale,
            sequence_length=h.shape[1],
            dtype=str(h.dtype),
            norm_before=nb,
            norm_after=na,
            norm_ratio=na / nb,
            cosine_before_after=cosine,
        )
        self.interventions += 1
        if positional:
            return (modified, *args[1:]), kwargs
        updated_kwargs = dict(kwargs)
        updated_kwargs["hidden_states"] = modified
        return args, updated_kwargs

    def __enter__(self) -> "RadialScale":
        if self._used:
            raise RuntimeError("Use a fresh RadialScale for each independent condition")
        self._used = True
        self._handle = self.block.register_forward_pre_hook(self._hook, with_kwargs=True)
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> bool:
        if self._handle is not None:
            self._handle.remove()
            self._handle = None
        if exc_type is None and self.interventions != 1:
            raise RuntimeError("The intended block was not intervened on exactly once")
        return False

    def to_dict(self) -> dict[str, Any]:
        if self.log is None:
            raise RuntimeError("No intervention has occurred")
        return {**asdict(self.log), "hook_calls": self.calls, "interventions": self.interventions}
