"""CPU provenance, full-token and isolation checks; not a semantic gold audit."""
import os
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
from collections import Counter
from pathlib import Path
from error_coverage_low_lr_support_20261006 import ROOT, check_frozen, item, read, read_jsonl, save, sha, utc, verify
from mine_training_errors_20261004 import norm

OUT = ROOT / "reports/deployment-error-mining-20261008"


def main():
    check_frozen()
    plan = read(OUT / "plan.json")
    verify(plan["inputs"])
    freeze = read(OUT / "generation-freeze.json")
    verify(freeze["files"])
    complete = read(OUT / "generation-complete.json")
    verify(complete["files"])
    assert read(OUT / "generation-manifest.json")["status"] == "complete"
    assert complete["optimizer_updates"] == complete["COMET_calls"] == complete["API_calls"] == 0
    candidates = read(OUT / "source-candidates.json")
    source_review = read(OUT / "source-review.json")
    assert sha(OUT / "source-candidates.json") == source_review["candidate_file_sha256"]
    by_id = {x["row"]["segment_id"]: x for x in candidates}
    ids = set(by_id)
    groups = {x["row"]["leakage_group_id"] for x in candidates}
    sources = {norm(x["row"]["source"]) for x in candidates}
    assert len(candidates) == len(ids) == len(groups) == len(sources) == 64
    assert all(p["row"]["split"] in ("train", "reserve") and not p["row"]["synthetic"] for p in candidates)
    isolation = {}
    for label, path in [
        ("dev200", ROOT / "data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/valid.jsonl"),
        ("exposed_regression300", ROOT / "runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl"),
    ]:
        pop = read_jsonl(path)
        overlaps = {
            "ids": sorted(ids & {r["segment_id"] for r in pop}),
            "groups": sorted(groups & {r.get("leakage_group_id", r.get("group_id")) for r in pop}),
            "normalized_sources": sorted(sources & {norm(r["source"]) for r in pop}),
        }
        assert not any(overlaps.values())
        isolation[label] = {"checks": overlaps, "rows": len(pop), "input": item(path)}
    challenge = ROOT / "data/prepared/ek2-real-v0.1/ids/challenge.jsonl"
    identity = read_jsonl(challenge)
    assert all(set(r) == {"segment_id", "leakage_group_id"} for r in identity)
    assert not ids & {r["segment_id"] for r in identity}
    assert not groups & {r["leakage_group_id"] for r in identity}
    isolation["challenge_identity_only"] = {"id_overlap": 0, "group_overlap": 0, "body_read": False, "normalized_body_checked": False, "input": item(challenge)}
    kept = [d["segment_id"] for d in source_review["rows"] if d["decision"] == "KEEP_FOR_GENERATION"]
    prompts = read_jsonl(OUT / "generation-prompts.jsonl")
    assert [p["segment_id"] for p in prompts] == kept and len(prompts) == 30
    raw = read_jsonl(OUT / "generated-candidates.jsonl")
    assert len(raw) == 60
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained("/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit", local_files_only=True, trust_remote_code=False)
    policy = read(ROOT / "data/prepared/ek2-expanded-sft-v2-lore-ui/prompt.json")
    for p in prompts:
        r = by_id[p["segment_id"]]["row"]
        assert (p["source"], p["project_target"], p["group_id"]) == (r["source"], r["target"], r["leakage_group_id"])
        prefix = tok.apply_chat_template(p["messages"], tokenize=True, return_dict=False, add_generation_prompt=True, **policy["chat_template_kwargs"])
        assert prefix == p["tokens"]
    for arm in ["G_parent", "batch2_dpo"]:
        arm_raw = [x for x in raw if x["arm"] == arm]
        assert [x["segment_id"] for x in arm_raw] == kept
        assert [x["arm_index"] for x in arm_raw] == list(range(1, 31))
        assert all(x["generator"] == plan["generators"][arm] for x in arm_raw)
        counts = {"rows": 30, "eos": 0, "caps": 0, "empty": 0, "exceptions": 0}
        for x in arm_raw:
            assert x["output_tokens"] == len(x["generated_token_ids"]) <= 512
            assert tok.decode(x["generated_token_ids"], skip_special_tokens=False) == x["raw_text"]
            assert x["stop_reason"] == "eos" and x["stop_token_id"] in (248044, 248046)
            assert x["raw_text"].strip() and x["failure_traceback"] is None
            counts["eos"] += 1
        assert counts == complete["counts"][arm]
    review = read(OUT / "preference-review.json")
    assert sha(OUT / "generated-candidates.jsonl") == review["generated_file_sha256"]
    assert sha(OUT / "source-review.json") == review["source_review_sha256"]
    assert len(review["rows"]) == 60 and all(d["full_output_actually_read"] and not d["human_gold"] for d in review["rows"])
    selected = read(OUT / "accepted-candidates.json")
    assert len(selected) == len({p["segment_id"] for p in selected}) == review["selected_unique_sources"] == 9
    for p in selected:
        x = raw[p["negative_index"] - 1]
        original = by_id[p["segment_id"]]["row"]
        assert p["original_row"] == original
        assert p["project_target"] == original["target"] and p["source"] == original["source"]
        assert p["rejected_candidate"] == x["raw_text"] and p["negative_generated_token_ids"] == x["generated_token_ids"]
        assert p["negative_arm"] == x["arm"] and p["negative_arm_index"] == x["arm_index"]
        assert not p["target_rewrite"] and not p["negative_rewrite"] and p["negative_stop_reason"] == "eos"
        earlier = [d for d in review["rows"] if d["segment_id"] == p["segment_id"] and d["decision"] == "SOURCE_SUPPORTED_MATERIAL_ERROR"]
        assert min(earlier, key=lambda d: ["G_parent", "batch2_dpo"].index(d["arm"]))["output_index"] == p["negative_index"]
    gate_counts = {"new_source_supported_unique_pairs": len(selected), "long80_error_pairs": sum(by_id[p["segment_id"]]["cues"]["words"] >= 80 for p in selected), "actual_role_or_condition_error_pairs": sum(p["review"]["counts_for_role_or_condition_gate"] for p in selected)}
    assert all(gate_counts[k] >= v for k, v in plan["minimum_for_new_data"].items())
    assert gate_counts["long80_error_pairs"] == review["selected_long80"] == 5
    assert gate_counts["actual_role_or_condition_error_pairs"] == review["selected_role_or_condition"] == 3
    paths = [OUT / x for x in ["plan.json", "source-candidates.json", "source-review.json", "generation-freeze.json", "generation-prompts.jsonl", "generated-candidates.jsonl", "generation-complete.json", "generation-manifest.json", "preference-review.json", "accepted-candidates.json"]]
    save(OUT / "mining-audit.json", {"utc": utc(), "status": "PROVENANCE_FULL_TOKENS_AND_ISOLATION_PASS_NOT_HUMAN_GOLD", "counts": gate_counts, "isolation": isolation, "all_60_raw_decodes_exact": True, "selected_original_and_negative_strings_unchanged": True, "gate_labels_independently_human_confirmed": False, "unique_generator_origins": dict(Counter(p["negative_arm"] for p in selected)), "files": [item(p) for p in paths], "auditor": item(Path(__file__)), "challenge_body_read": False, "optimizer_updates": 0, "API_calls": 0}, exclusive=True)
    print("MINING_PROVENANCE_TOKENS_ISOLATION_PASS_9_UNIQUE_PAIRS_NOT_HUMAN_GOLD", flush=True)


if __name__ == "__main__":
    main()
