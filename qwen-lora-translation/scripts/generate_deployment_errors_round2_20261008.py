"""Finite two-policy greedy generation, after full source/reference review.

Round 2: 27 retained references, 54 full raw outputs.
No scores, labels, optimizer updates or held-out body reads occur here.
The original reference strings and all raw tokens are preserved.
"""
import os

os.environ.update(
    HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
    TOKENIZERS_PARALLELISM="false", MLX_ENABLE_TF32="1",
)

import fcntl
import gc
import hashlib
import json
import time
import traceback
from pathlib import Path
from string import Template

from negative_refresh_support_v2_20261008 import (
    ROOT, append, check_frozen, item, read, read_jsonl, save, utc, verify,
)

OUT = ROOT / "reports/deployment-error-mining-round2-20261008"
BASE = Path("/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit")
POOL = ROOT / "data/prepared/ek2-expanded-sft-v2-lore-ui"


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def generate_preserving_failure(mx, model, tok, prefix):
    """Same native greedy loop as run_valid_comparison.generate; keep failures."""
    output = []
    stop = None
    start = time.monotonic()
    failure = None
    try:
        cache = model.language_model.make_cache()
        x = mx.array([prefix], dtype=mx.int32)
        for _ in range(512):
            logits = model.language_model(x, cache=cache).logits
            token = int(mx.argmax(logits[0, -1]).item())
            if token in (248044, 248046):
                stop = token
                break
            output.append(token)
            x = mx.array([[token]], dtype=mx.int32)
    except BaseException:
        failure = traceback.format_exc()
    return {
        "raw_text": tok.decode(output, skip_special_tokens=False),
        "generated_token_ids": output, "output_tokens": len(output),
        "stop_reason": "exception" if failure else "eos" if stop is not None else "max_tokens",
        "stop_token_id": stop, "seconds": time.monotonic() - start,
        "failure_traceback": failure,
    }


def main():
    OUT.mkdir(exist_ok=True)
    lock = (OUT / "generation.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    manifest = OUT / "generation-manifest.json"
    assert not manifest.exists(), "Preserve the existing attempt; do not duplicate generation."
    check_frozen()
    plan = read(OUT / "plan.json")
    verify(plan["inputs"])
    review = read(OUT / "source-review.json")
    assert review["status"] == "ALL64_FULL_SOURCE_TARGET_READ_NOT_HUMAN_GOLD"
    candidates = read(OUT / "source-candidates.json")
    assert item(OUT / "source-candidates.json")["sha256"] == review["candidate_file_sha256"]
    assert len(candidates) == len(review["rows"]) == 64
    decisions = {r["segment_id"]: r for r in review["rows"]}
    for p in candidates:
        r = p["row"]
        d = decisions[r["segment_id"]]
        assert d["full_source_and_project_target_actually_read"] and not d["human_gold"]
        assert not d["target_rewritten"] and not r["synthetic"]
        assert r["split"] in ("train", "reserve")
        assert d["source_sha256"] == digest(r["source"])
        assert d["project_target_sha256"] == digest(r["target"])
    retained = [p for p in candidates if decisions[p["row"]["segment_id"]]["decision"] == "KEEP_FOR_GENERATION"]
    assert len(retained) == review["retained_for_generation"] == 27

    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(BASE), local_files_only=True, trust_remote_code=False)
    prompt = read(POOL / "prompt.json")
    prompts = []
    for p in retained:
        r = p["row"]
        user = Template(prompt["user_template"]).substitute(module=r["module"], context=r["context"], source=r["source"])
        messages = [{"role": "system", "content": prompt["system"]}, {"role": "user", "content": user}]
        prefix = tok.apply_chat_template(messages, tokenize=True, return_dict=False, add_generation_prompt=True, **prompt["chat_template_kwargs"])
        full = tok.apply_chat_template(messages + [{"role": "assistant", "content": r["target"]}], tokenize=True, return_dict=False, add_generation_prompt=False, **prompt["chat_template_kwargs"])
        assert full[:len(prefix)] == prefix
        assert r["tokens"] == {"prefix": len(prefix), "complete": len(full), "supervised": len(full) - len(prefix), "prefix_matches": True}
        assert len(full) <= 800
        prompts.append({"review_index": p["review_index"], "segment_id": r["segment_id"], "group_id": r["leakage_group_id"], "source": r["source"], "project_target": r["target"], "messages": messages, "tokens": prefix})
    with (OUT / "generation-prompts.jsonl").open("x") as f:
        for p in prompts:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    extra_paths = [OUT / "plan.json", OUT / "source-candidates.json", OUT / "source-review.json", OUT / "generation-prompts.jsonl", Path(__file__), ROOT / "scripts/run_valid_comparison.py", ROOT / "scripts/negative_refresh_support_v2_20261008.py", ROOT / "scripts/generate_deployment_errors_20261008.py", ROOT / "scripts/review_deployment_sources_round2_20261008.py", ROOT / "scripts/replay_pilot_support_20260927.py"]
    extra_paths += [p for p in sorted(BASE.iterdir()) if p.is_file()]
    by_path = {f["path"]: f for f in plan["inputs"] + [item(p) for p in extra_paths]}
    files = list(by_path.values())
    policy = {"rows_per_arm": len(prompts), "arms": plan["generators"], "generation_order": ["G_parent", "batch2_dpo"], "max_new_tokens": 512, "decoding": "native precision greedy argmax", "MLX_ENABLE_TF32": "1", "seed": 42, "eos_token_ids": [248044, 248046], "cross_sample_cache_reuse": False, "reference_used_in_generation": False, "exception_policy": "Save full partial tokens and traceback, then stop the attempt. No invented reward or silently omitted candidate.", "human_gold": False}
    save(OUT / "generation-freeze.json", {"utc": utc(), "files": files, "policy": policy}, exclusive=True)
    verify(files)
    save(manifest, {"utc": utc(), "status": "running", "pid": os.getpid(), "phase": "loading_first_model", "rows_per_arm": len(prompts), "total_expected": 2 * len(prompts), "done": 0, "training_updates": 0, "new_API_calls": 0, "challenge_body_read": False}, exclusive=True)

    import mlx.core as mx
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    mx.set_memory_limit(16 * 1024 ** 3)
    mx.set_cache_limit(1024 ** 3)
    mx.random.seed(42)
    output_path = OUT / "generated-candidates.jsonl"
    assert not output_path.exists()
    counts = {}
    for arm in policy["generation_order"]:
        verify(files)
        adapter = ROOT / plan["generators"][arm]
        append(OUT / "generation-events.jsonl", {"utc": utc(), "phase": "arm_loading", "arm": arm})
        model = apply_lora_layers(load_model(BASE, lazy=False, strict=True, trust_remote_code=False), str(adapter))
        model.eval()
        counts[arm] = {"rows": 0, "eos": 0, "caps": 0, "empty": 0, "exceptions": 0}
        for arm_index, p in enumerate(prompts, 1):
            result = generate_preserving_failure(mx, model, tok, p["tokens"])
            assert result["output_tokens"] == len(result["generated_token_ids"]) <= 512
            append(output_path, {"arm": arm, "arm_index": arm_index, "review_index": p["review_index"], "segment_id": p["segment_id"], "group_id": p["group_id"], "generator": str(adapter.relative_to(ROOT)), **result})
            c = counts[arm]
            c["rows"] += 1
            c["eos"] += result["stop_reason"] == "eos"
            c["caps"] += result["stop_reason"] == "max_tokens"
            c["empty"] += not result["raw_text"].strip()
            c["exceptions"] += result["stop_reason"] == "exception"
            progress = {"utc": utc(), "phase": "generation", "arm": arm, "done_in_arm": arm_index, "total_in_arm": len(prompts), "done_total": sum(x["rows"] for x in counts.values()), "seconds": result["seconds"], "output_tokens": result["output_tokens"], "stop": result["stop_reason"], "peak_metal_bytes": mx.get_peak_memory(), "peak_metal_gib": mx.get_peak_memory() / 1024 ** 3}
            append(OUT / "generation-events.jsonl", progress)
            state = read(manifest)
            state.update(phase="generation", arm=arm, done=progress["done_total"], counts=counts, last_event_utc=progress["utc"])
            save(manifest, state)
            print(json.dumps(progress), flush=True)
            if result["failure_traceback"]:
                raise RuntimeError("Candidate exception preserved in generated-candidates.jsonl; stopped without labels or updates.")
            gc.collect()
            mx.clear_cache()
        del model
        gc.collect()
        mx.clear_cache()
        verify(files)
        append(OUT / "generation-events.jsonl", {"utc": utc(), "phase": "arm_unloaded", "arm": arm, "active_metal_bytes": mx.get_active_memory()})

    check_frozen()
    verify(files)
    output = read_jsonl(output_path)
    assert len(output) == len(prompts) * 2
    for arm in policy["generation_order"]:
        arm_rows = [r for r in output if r["arm"] == arm]
        assert [r["segment_id"] for r in arm_rows] == [r["segment_id"] for r in prompts]
        assert all(tok.decode(r["generated_token_ids"], skip_special_tokens=False) == r["raw_text"] for r in arm_rows)
    save(OUT / "generation-complete.json", {"utc": utc(), "status": "ALL54_RAW_OUTPUTS_RETAINED_SEMANTIC_REVIEW_PENDING", "rows": len(output), "rows_per_arm": len(prompts), "counts": counts, "files": [item(output_path), item(OUT / "generation-prompts.jsonl"), item(OUT / "generation-freeze.json")], "peak_metal_gib": mx.get_peak_memory() / 1024 ** 3, "optimizer_updates": 0, "COMET_calls": 0, "API_calls": 0, "human_gold": False}, exclusive=True)
    state = read(manifest)
    state.update(status="complete", pid=None, phase="semantic_review_pending", completed_utc=utc(), counts=counts)
    save(manifest, state)
    print("COMPLETE_TWO_FROZEN_POLICIES_NO_LABELS_OR_UPDATES", flush=True)


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        stamp = str(time.time_ns())
        OUT.mkdir(exist_ok=True)
        with (OUT / f"generation-failure-{stamp}.txt").open("x") as f:
            f.write(traceback.format_exc())
        m = OUT / "generation-manifest.json"
        if m.exists() and read(m).get("pid") == os.getpid():
            s = read(m)
            s.update(status="failed", pid=None, failed_utc=utc())
            save(m, s)
        raise
