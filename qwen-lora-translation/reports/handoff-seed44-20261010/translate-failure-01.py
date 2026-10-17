#!/usr/bin/env python3
"""Offline English-to-Chinese translation with the supplied HF text model."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import time
import traceback
from pathlib import Path
from string import Template

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path):
    with Path(path).open(encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def render(row, template):
    # Reference translations and historical outputs NEVER enter this prompt.
    user = Template(template["user_template"]).substitute(
        module=row.get("module", "unclassified"),
        context=row.get("context", "Not supplied."), source=row["source"])
    return [{"role": "system", "content": template["system"]}, {"role": "user", "content": user}]


def doctor():
    result = {"python": sys.version, "platform": platform.platform(), "model_present": (ROOT / "model/config.json").exists()}
    for name in ["torch", "transformers", "tokenizers", "safetensors", "sacrebleu", "jinja2"]:
        try:
            result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result[name] = "MISSING"
    try:
        import torch
        result["cuda_available"] = torch.cuda.is_available()
        result["torch_cuda_build"] = torch.version.cuda
        result["gpus"] = [{"name": torch.cuda.get_device_name(i), "VRAM_GiB": torch.cuda.get_device_properties(i).total_memory / 1024**3}
                          for i in range(torch.cuda.device_count())]
    except Exception as error:
        result["torch_import_error"] = str(error)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def metrics(rows):
    if not rows or any(not r.get("reference") for r in rows):
        return {"BLEU": None, "chrF": None, "reason": "Not every input has a nonempty reference; no partial-corpus score computed."}
    from sacrebleu.metrics import BLEU, CHRF
    hyps = [r["translation"] for r in rows]
    refs = [[r["reference"] for r in rows]]
    bleu, chrf = BLEU(tokenize="zh"), CHRF()
    return {"BLEU": bleu.corpus_score(hyps, refs).score,
            "chrF": chrf.corpus_score(hyps, refs).score,
            "BLEU_signature": str(bleu.get_signature()), "chrF_signature": str(chrf.get_signature()),
            "COMET": None, "COMET_note": "COMET weights are not bundled or downloaded. No COMET score is inferred from BLEU/chrF."}


def run(args):
    import torch
    from transformers import AutoTokenizer, Qwen3_5ForCausalLM
    if args.text is not None:
        inputs = [{"segment_id": "custom-001", "source": args.text, "module": args.module, "context": args.context}]
    else:
        inputs = read_jsonl(args.input)
    if args.limit:
        inputs = inputs[:args.limit]
    if not inputs or any(not isinstance(r.get("source"), str) or not r["source"].strip() for r in inputs):
        raise ValueError("Input must contain nonempty source strings.")
    ids = [r.get("segment_id", f"custom-{i:04d}") for i, r in enumerate(inputs, 1)]
    if len(ids) != len(set(ids)):
        raise ValueError("segment_id must be unique within this run.")
    device = "cuda" if args.device == "auto" and torch.cuda.is_available() else "cpu" if args.device == "auto" else args.device
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable. Run doctor, install a CUDA-enabled PyTorch build, or explicitly choose --device cpu.")
    dtype_name = args.dtype or ("float16" if device == "cuda" else "float32")
    dtype = {"float16": torch.float16, "float32": torch.float32, "bfloat16": torch.bfloat16}[dtype_name]
    torch.set_num_threads(args.threads)
    torch.manual_seed(42)
    if torch.cuda.is_available():
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
    output = args.output or ROOT / "outputs" / time.strftime("run-%Y%m%d-%H%M%S")
    output.mkdir(parents=True, exist_ok=False)
    args.output = output
    manifest = {"status": "LOADING", "expected_rows": len(inputs), "model": "Qwen3.5-4B EK2 seed44 step500 HF FP16 export",
        "device": device, "dtype": dtype_name, "generation": {"greedy": True, "max_new_tokens": args.max_tokens,
            "eos_token_ids": [248044, 248046], "repetition_penalty": 1.0},
        "input_sha256": hashlib.sha256(json.dumps(inputs, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        "reference_used_in_prompt": False, "API_calls": 0, "new_training_updates": 0,
        "historical_score_scope": "Historical scores belong to original MLX inference, not this converted runtime."}
    write_json(output / "run.json", manifest)
    tokenizer = AutoTokenizer.from_pretrained(str(ROOT / "model"), local_files_only=True, trust_remote_code=False)
    model, loading = Qwen3_5ForCausalLM.from_pretrained(str(ROOT / "model"), dtype=dtype,
        local_files_only=True, trust_remote_code=False, attn_implementation="eager", output_loading_info=True)
    write_json(output / "loading.json", loading)
    if any(loading.get(k) for k in ["missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs"]):
        raise RuntimeError("Checkpoint loading was not clean. Inspect loading.json; do not continue with random/missing weights.")
    model = model.to(device).eval()
    template = json.loads((ROOT / "prompt.json").read_text(encoding="utf-8"))
    history = {r["segment_id"]: r for r in read_jsonl(ROOT / "historical/dev200-translations.jsonl")}
    results = []
    manifest.update(status="GENERATING", clean_loading=True)
    write_json(output / "run.json", manifest)
    with (output / "translations.jsonl").open("x", encoding="utf-8") as target, (output / "prompts.jsonl").open("x", encoding="utf-8") as prompts:
        for index, (row, segment_id) in enumerate(zip(inputs, ids), 1):
            messages = render(row, template)
            prefix = tokenizer.apply_chat_template(messages, tokenize=True, return_dict=False,
                add_generation_prompt=True, **template["chat_template_kwargs"])
            prompts.write(json.dumps({"segment_id": segment_id, "messages": messages, "prompt_token_ids": prefix}, ensure_ascii=False) + "\n")
            prompts.flush()
            x = torch.tensor([prefix], device=device, dtype=torch.long)
            start = time.monotonic()
            with torch.inference_mode():
                tokens = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                    do_sample=False, max_new_tokens=args.max_tokens, use_cache=True,
                    eos_token_id=[248044, 248046], pad_token_id=248044, repetition_penalty=1.0,
                    logits_to_keep=1)[0, len(prefix):].tolist()
            stop_id = tokens[-1] if tokens and tokens[-1] in [248044, 248046] else None
            generated = tokens[:-1] if stop_id is not None else tokens
            raw = tokenizer.decode(generated, skip_special_tokens=False)
            result = {"segment_id": segment_id, "module": row.get("module", "unclassified"),
                "source": row["source"], "reference": row.get("reference", row.get("target", "")),
                "raw_text": raw, "translation": raw.strip(), "generated_token_ids": generated,
                "stop_reason": "eos" if stop_id is not None else "max_tokens", "stop_token_id": stop_id,
                "output_tokens": len(generated), "seconds": time.monotonic() - start}
            results.append(result)
            target.write(json.dumps(result, ensure_ascii=False) + "\n")
            target.flush()
            print(f"[{index}/{len(inputs)}] {segment_id} {result['stop_reason']} {len(generated)} tokens", flush=True)
            if args.text is not None:
                print(raw)
            manifest.update(completed_rows=len(results), status="GENERATING")
            write_json(output / "run.json", manifest)
    columns = ["segment_id", "module", "source", "reference", "translation", "historical_mlx_translation", "historical_deepseek_translation", "stop_reason", "output_tokens", "human_rating", "human_notes"]
    with (output / "人工评价.csv").open("x", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in results:
            h = history.get(row["segment_id"], {})
            writer.writerow({**{k: row.get(k, "") for k in columns},
                "historical_mlx_translation": h.get("seed44_translation", ""),
                "historical_deepseek_translation": h.get("deepseek_original_single_round", ""),
                "human_rating": "", "human_notes": ""})
    summary = {"records": len(results), "eos": sum(r["stop_reason"] == "eos" for r in results),
        "length_caps": sum(r["stop_reason"] == "max_tokens" for r in results),
        "empty": sum(not r["translation"] for r in results), **metrics(results)}
    write_json(output / "metrics.json", summary)
    manifest.update(status="COMPLETE", completed_rows=len(results))
    write_json(output / "run.json", manifest)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Saved: {output}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--doctor", action="store_true")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--text")
    source.add_argument("--input", type=Path, default=ROOT / "examples/demo12.jsonl")
    p.add_argument("--module", default="unclassified")
    p.add_argument("--context", default="Not supplied.")
    p.add_argument("--output", type=Path)
    p.add_argument("--limit", type=int)
    p.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto")
    p.add_argument("--dtype", choices=["float16", "bfloat16", "float32"])
    p.add_argument("--max-tokens", type=int, default=512)
    p.add_argument("--threads", type=int, default=8)
    args = p.parse_args()
    if args.doctor:
        doctor()
        return
    if not 1 <= args.max_tokens <= 4096:
        p.error("max-tokens must be between 1 and 4096; historical setting is 512.")
    try:
        run(args)
    except Exception:
        # Preserve failure rather than replacing it with an empty translation/score.
        if args.output and args.output.exists():
            (args.output / "failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
            marker = args.output / "run.json"
            if marker.exists():
                state = json.loads(marker.read_text(encoding="utf-8"))
                state["status"] = "FAILED"
                write_json(marker, state)
        raise


if __name__ == "__main__":
    main()
