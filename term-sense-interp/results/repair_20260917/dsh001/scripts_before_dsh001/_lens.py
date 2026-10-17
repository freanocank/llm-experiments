# -*- coding: utf-8 -*-
"""共享的 logit lens 实现。

为什么要自己算而不用 model.unembed(model.ln_final(...))：
1) MPS 上对 (1, d_model) 输入调 model.unembed 会偶发返回降维结果
   （(1, 151936) 被当成 2 维，再 [0,0] 就成标量）；
2) 这个 TransformerLens 版本里 Qwen 的 ln_final 是 `RMSNormPre`：fold_ln=True 时
   scale 已折进 W_U，它只剩"除以 RMS"一步，没有 w/b 参数。
   正确公式 = rms_only(x) → unembed(x)，而不是 LN(x) → unembed(x)。

改动这里之后，务必跑 02_extract.py 开头的硬自校验（末层 lens vs 模型真实 logits）。
"""

from __future__ import annotations

import torch


def check_lens_logits(reconstructed, actual, dtype="float32") -> float:
    """Engineering self-check, not a statistical significance threshold.

    bf16/float16 model matmuls round differently from the CPU float32 lens.
    Loose low-precision tolerances catch missing normalization; float32 is used
    for the small-model regression. Any failed/nonfinite check stops the run.
    """
    a, b = reconstructed.float().cpu(), actual.detach().float().cpu()
    atol = {"float32": 1e-3, "float16": 0.05, "bfloat16": 0.3}[dtype]
    rtol = 1e-4 if dtype == "float32" else 0.01
    if a.shape != b.shape or not torch.isfinite(a).all() or not torch.isfinite(b).all():
        raise RuntimeError("lens 自校验失败：形状或数值无效，停止运行。")
    error = (a - b).abs().max().item()
    if not torch.allclose(a, b, atol=atol, rtol=rtol):
        raise RuntimeError(f"lens 自校验失败 max|差|={error:.6g}；先修测量工具。")
    return error


def make_lens(model):
    """返回 lens(resid) -> (d_vocab,) 的闭包，全程 CPU + float32。

    为什么要自己算而不用 model.unembed(model.ln_final(...))：
    1) MPS 上对 (1, d_model) 输入调 model.unembed 会偶发返回降维结果（见 README 的坑记录）；
    2) 这个 TransformerLens 版本里 Qwen 的 ln_final 是 `RMSNormPre`，在 fold_ln=True 下
       scale 已经被折进 W_U / W_V，`ln_final` 只剩"除以 RMS"这一步（无 w/b 参数）。
       所以正确公式是 rms_only → unembed，而不是 LN(x) → unembed。
    自校验会拿它和模型最后一层的真实 logits 对齐，公式错了会立刻报出来。
    """
    W_U = model.unembed.W_U.detach().to("cpu", torch.float32)   # (d_model, d_vocab)
    b_U = model.unembed.b_U.detach().to("cpu", torch.float32)   # (d_vocab,)
    eps = float(model.cfg.eps)
    ln = model.ln_final
    fold_ln = getattr(ln, "w", None) is None   # RMSNormPre 无 w/b = 已折叠

    def lens(resid: torch.Tensor) -> torch.Tensor:
        x = resid.detach().to("cpu", torch.float32)
        if x.ndim == 2:
            x = x[-1]                            # (d_model,)
        x = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + eps)
        if not fold_ln:
            x = x * ln.w.detach().to("cpu", torch.float32) + ln.b.detach().to("cpu", torch.float32)
        return x @ W_U + b_U

    return lens


def make_lens_hf(model):
    """给 HF 模型（AutoModelForCausalLM）用的 logit lens。

    与 TransformerLens 版的区别：这里取的是模型**原始**残差流，
    所以必须做完整 RMSNorm（含权重）。最后一层的 hidden 已经过 final norm，
    调用时用 already_normed=True 跳过。
    """
    W_U = model.lm_head.weight.detach().to("cpu", torch.float32).T
    ln_w = model.model.norm.weight.detach().to("cpu", torch.float32)
    eps = getattr(model.config, "rms_norm_eps", 1e-6)

    def lens(resid: torch.Tensor, *, already_normed: bool = False) -> torch.Tensor:
        x = resid.detach().to("cpu", torch.float32)
        if x.ndim == 2:
            x = x[-1]
        if not already_normed:
            x = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + eps) * ln_w
        return x @ W_U

    return lens
