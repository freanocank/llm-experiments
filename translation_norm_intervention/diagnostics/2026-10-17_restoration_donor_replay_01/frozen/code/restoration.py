"""One post-block vector restoration during prefill, with raw geometry evidence."""
from __future__ import annotations

from contextlib import ExitStack
import torch

from model_ops import Engine


def restored_vector(changed, clean, mode):
    a, b = changed.float(), clean.float()
    if not bool(torch.isfinite(a).all() and torch.isfinite(b).all()):
        raise ValueError("Restoration vectors must be finite")
    if float(a.norm()) == 0 or float(b.norm()) == 0:
        raise ValueError("Zero vectors have no direction")
    if mode == "none":
        return a.clone()
    if mode == "norm":
        return a * (b.norm() / a.norm())
    if mode == "direction":
        return b * (a.norm() / b.norm())
    if mode == "full":
        return b.clone()
    raise ValueError(mode)


def hidden(output):
    return output[0] if isinstance(output, tuple) else output


class VectorHook:
    def __init__(self, block, position, prompt_length, clean=None, mode=None):
        self.block, self.position, self.length = block, position, prompt_length
        self.clean, self.mode = clean, mode
        self.calls = 0
        self.before = self.after = None

    def hook(self, module, args, output):
        self.calls += 1
        h = hidden(output)
        if self.calls != 1 or h.shape[:2] != (1, self.length):
            raise ValueError("VectorHook must act exactly once on the full prompt")
        self.before = h[0, self.position].detach().float().cpu().clone()
        if self.mode is None:
            self.after = self.before.clone()
            return None
        self.after = restored_vector(self.before, self.clean, self.mode)
        modified = h.clone()
        modified[0, self.position] = self.after.to(h.device, h.dtype)
        return (modified, *output[1:]) if isinstance(output, tuple) else modified

    def __enter__(self):
        self.handle = self.block.register_forward_hook(self.hook)
        return self

    def __exit__(self, error_type, *args):
        self.handle.remove()
        if error_type is None and self.calls != 1:
            raise AssertionError("Restoration/capture did not fire exactly once")

    def evidence(self):
        a, b = self.before.double(), self.after.double()
        clean = self.clean.double() if self.clean is not None else a
        return {"mode": self.mode, "calls": self.calls, "position": self.position,
                "norm_before": float(a.norm()), "norm_after": float(b.norm()),
                "norm_clean": float(clean.norm()),
                "cosine_before_after": float(torch.nn.functional.cosine_similarity(a,b,dim=0)),
                "cosine_after_clean": float(torch.nn.functional.cosine_similarity(b,clean,dim=0))}


class RestorableEngine(Engine):
    def __init__(self, model_path, protocol):
        super().__init__(model_path, protocol)
        self.capture_sites = []
        self.restore_spec = None

    def prefill(self, case, layer=None, alpha=1.0, position=None):
        self.last_vectors, self.last_restore = {}, None
        with ExitStack() as stack:
            captures = {}
            for node, at in self.capture_sites:
                captures[(node,at)] = stack.enter_context(VectorHook(
                    self.model.model.layers[node], at, len(case["input_ids"])))
            restorer = None
            if self.restore_spec is not None:
                spec = self.restore_spec
                restorer = stack.enter_context(VectorHook(
                    self.model.model.layers[spec["node"]], spec["position"],
                    len(case["input_ids"]), spec["clean"], spec["mode"]))
            result = super().prefill(case, layer, alpha, position)
        self.last_vectors = {key: hook.before for key,hook in captures.items()}
        if restorer is not None:
            self.last_restore = restorer
        return result
