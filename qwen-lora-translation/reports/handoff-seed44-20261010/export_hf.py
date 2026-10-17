"""Export the frozen MLX seed44 text backbone and LoRA to HF FP16.

This is a deployment conversion, not further training or a new quality result.
The quantized base is dequantized as stored; no original BF16 weights are fetched.
"""
import argparse
import gc
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", MLX_ENABLE_TF32="0")

import mlx.core as mx
import numpy as np

NORM_SUFFIXES = (
    ".input_layernorm.weight", ".post_attention_layernorm.weight",
    "model.norm.weight", ".q_norm.weight", ".k_norm.weight",
)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024**2), b""):
            h.update(block)
    return h.hexdigest()


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def main(args):
    begin = time.monotonic()
    out = args.output
    assert not list(out.glob("*.safetensors")), "Do not overwrite an existing export."
    out.mkdir(parents=True, exist_ok=True)
    source_hash = sha(args.base / "model.safetensors")
    adapter_hash = sha(args.adapter / "adapters.safetensors")
    assert source_hash == "5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db"
    assert adapter_hash == "9681ee56b379ac2f8073186e86bd52cfe85f36fd1db75a51bba9031c52116426"
    mx.set_memory_limit(16 * 1024**3)
    mx.set_cache_limit(512 * 1024**2)
    config = json.loads((args.base / "config.json").read_text())
    adapter_config = json.loads((args.adapter / "adapter_config.json").read_text())
    scale = adapter_config["lora_parameters"]["scale"]
    assert scale == 20 and adapter_config["lora_parameters"]["rank"] == 16
    weights = mx.load(str(args.base / "model.safetensors"), lazy=True)
    adapters = mx.load(str(args.adapter / "adapters.safetensors"), lazy=True)
    text_config = dict(config["text_config"])
    text_config.update(architectures=["Qwen3_5ForCausalLM"], dtype="float16",
                       tie_word_embeddings=True, transformers_version="5.17.0")
    for key in ["mtp_num_hidden_layers", "mtp_use_dedicated_embeddings", "mamba_ssm_dtype"]:
        text_config.pop(key, None)
    save(out / "config.json", text_config)
    save(out / "generation_config.json", {"do_sample": False, "max_new_tokens": 512,
         "eos_token_id": [248044, 248046], "pad_token_id": 248044,
         "use_cache": True, "transformers_version": "5.17.0"})
    for name in ["tokenizer.json", "tokenizer_config.json", "chat_template.jinja", "vocab.json"]:
        shutil.copy2(args.base / name, out / name)
    converted, shard_paths, mapping, buffer = [], [], {}, {}
    buffer_bytes = 0
    used_adapters = set()

    def flush():
        nonlocal buffer, buffer_bytes
        if not buffer:
            return
        name = f"part-{len(shard_paths) + 1:05d}.safetensors"
        mx.save_safetensors(str(out / name), buffer, metadata={"format": "pt"})
        for key in buffer:
            mapping[key] = name
        shard_paths.append(name)
        buffer, buffer_bytes = {}, 0
        gc.collect()
        mx.clear_cache()

    for source_key in sorted(weights):
        if not source_key.startswith("language_model.model."):
            continue
        if source_key.endswith((".scales", ".biases")):
            continue
        value = weights[source_key]
        steps = []
        module = source_key.removesuffix(".weight")
        if source_key.endswith(".weight") and module + ".scales" in weights:
            value = mx.dequantize(value, weights[module + ".scales"], weights[module + ".biases"],
                                  group_size=64, bits=4, mode="affine")
            steps.append("dequantize_stored_affine4_to_native_BF16")
        value = value.astype(mx.float32)
        if module + ".lora_a" in adapters:
            a, b = adapters[module + ".lora_a"], adapters[module + ".lora_b"]
            assert a.shape[1] == b.shape[0] == 16
            delta = (scale * b.T) @ a.T
            assert delta.shape == value.shape
            value = value + delta
            used_adapters.update([module + ".lora_a", module + ".lora_b"])
            steps.append("merge_FP32_scale20_B_transpose_matmul_A_transpose")
        if source_key.endswith("conv1d.weight"):
            assert value.ndim == 3 and value.shape[-1] == 1
            value = value.transpose(0, 2, 1)
            steps.append("reverse_MLX_depthwise_convolution_axes")
        if any(source_key.endswith(suffix) for suffix in NORM_SUFFIXES):
            assert value.ndim == 1
            value = value - 1.0
            steps.append("reverse_MLX_RMSNorm_plus_one_convention")
        target_key = source_key.removeprefix("language_model.")
        # Recurrent decay A_log is retained in FP32; all other stored values FP16.
        dtype = mx.float32 if target_key.endswith(".A_log") else mx.float16
        exported = value.astype(dtype)
        mx.eval(value, exported)
        assert bool(mx.all(mx.isfinite(exported)).item()), source_key
        error = float(mx.max(mx.abs(value - exported.astype(mx.float32))).item())
        size = exported.size * exported.itemsize
        if buffer and buffer_bytes + size > 1500 * 1024**2:
            flush()
        buffer[target_key] = exported
        buffer_bytes += size
        converted.append({"source_key": source_key, "target_key": target_key,
            "shape": list(exported.shape), "dtype": str(dtype), "bytes": size,
            "steps": steps, "max_abs_storage_rounding": error})
        print(json.dumps({"tensors": len(converted), "key": target_key,
            "shape": list(exported.shape), "peak_GiB": mx.get_peak_memory() / 1024**3}), flush=True)
    flush()
    assert used_adapters == set(adapters), "All 496 LoRA tensors must be consumed."
    assert len(used_adapters) == 496
    n = len(shard_paths)
    renames = {name: f"model-{i:05d}-of-{n:05d}.safetensors" for i, name in enumerate(shard_paths, 1)}
    for old, new in renames.items():
        (out / old).rename(out / new)
    save(out / "model.safetensors.index.json", {"metadata": {"total_size": sum(x["bytes"] for x in converted)},
                                               "weight_map": {k: renames[v] for k, v in mapping.items()}})
    assert sha(args.base / "model.safetensors") == source_hash
    assert sha(args.adapter / "adapters.safetensors") == adapter_hash
    result = {"status": "EXPORTED_TENSOR_AND_RUNTIME_AUDIT_PENDING", "source_base_sha256": source_hash,
        "source_adapter_sha256": adapter_hash, "tensors": converted,
        "tensor_count": len(converted), "lora_tensors_merged": len(used_adapters),
        "stored_bytes": sum(x["bytes"] for x in converted), "seconds": time.monotonic() - begin,
        "peak_Metal_GiB": mx.get_peak_memory() / 1024**3,
        "text_only": True, "vision_exported": False, "new_training_updates": 0,
        "important": "Dequantized existing MLX4bit plus merged LoRA, NOT recovered original full precision weights. FP16 merge and backend change can alter outputs; historical metrics are MLX-only.",
        "shards": [{"name": new, "sha256": sha(out / new), "bytes": (out / new).stat().st_size} for new in renames.values()]}
    save(args.report, result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base", type=Path, required=True)
    p.add_argument("--adapter", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    main(p.parse_args())
