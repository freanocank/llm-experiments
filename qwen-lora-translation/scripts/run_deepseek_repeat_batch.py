#!/usr/bin/env python3
"""Run ten additional, exact-payload DeepSeek validation replicates, serially."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
QUEUE = ROOT / "reports/deepseek-repeat-20260923"
ORIGINAL = ROOT / "runs/2026-09-22_valid_deepseek_01"
SOURCE_PROMPTS = ROOT / "runs/2026-09-22_valid_ab_01/inputs/prompts.local.jsonl"
RUNS = [f"2026-09-23_valid_deepseek_repeat_{i:02d}" for i in range(1, 11)]


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, obj):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def verify_run(folder, expected_payload_sha):
    manifest = read(folder / "run-manifest.json")
    if manifest["status"] != "complete":
        raise ValueError(f"Incomplete API run {folder.name}: {manifest['status']}")
    for item in manifest["inputs"] + manifest["outputs"]:
        path = PROJECT_ROOT / item["path"]
        if path.stat().st_size != item["bytes"] or sha(path) != item["sha256"]:
            raise ValueError(f"Run artifact changed: {item['path']}")
    if sha(folder / "inputs/payloads.local.json") != expected_payload_sha:
        raise ValueError(f"Prompt payload changed in {folder.name}")
    summary = read(folder / "outputs/summary.json")
    rows = [json.loads(x) for x in (folder / "outputs/deepseek.local.jsonl").read_text().splitlines()]
    if summary["records"] != 200 or summary["ok"] != 200 or summary["failures"] or summary["length_caps"]:
        raise ValueError(f"API run failed coverage or length check: {folder.name}")
    if len(rows) != 200 or [r["index"] for r in rows] != list(range(1, 201)):
        raise ValueError(f"API output order differs: {folder.name}")
    if len({r["segment_id"] for r in rows}) != 200 or any(
        r["status"] != "ok" or not r["raw_text"].strip() or r["stop_reason"] == "length" for r in rows
    ):
        raise ValueError(f"Missing/empty/capped API output: {folder.name}")
    return {"run": str(folder.relative_to(ROOT)), "manifest_sha256": sha(folder / "run-manifest.json"),
            "payload_sha256": expected_payload_sha, "rows": 200, "usage": summary["usage"],
            "returned_models": sorted({r["returned_model"] for r in rows}),
            "fingerprints": sorted({str(r.get("system_fingerprint")) for r in rows}),
            "started_utc": manifest.get("started_utc"), "finished_utc": manifest.get("finished_utc")}


def main():
    QUEUE.mkdir(exist_ok=True)
    original = read(ORIGINAL / "outputs/summary.json")
    original_config = read(ORIGINAL / "inputs/config.json")
    payload_sha = sha(ORIGINAL / "inputs/payloads.local.json")
    if original["ok"] != 200 or original["failures"] or original["length_caps"] or original_config["model"] != "deepseek-flash":
        raise ValueError("Original comparator is not a complete non-thinking DeepSeek Flash run")
    if original_config["prompt_file_sha256"] != sha(SOURCE_PROMPTS):
        raise ValueError("Frozen validation prompt changed")
    plan = read(QUEUE / "plan.json")
    if (plan["count"] != 10 or plan["original_run_manifest_sha256"] != sha(ORIGINAL / "run-manifest.json")
            or plan["original_payload_sha256"] != payload_sha or plan["original_config_sha256"] != sha(ORIGINAL / "inputs/config.json")
            or plan["runs"] != RUNS):
        raise ValueError("Frozen repeat plan or original API run changed")
    state_path = QUEUE / "state.json"
    state = read(state_path) if state_path.exists() else {"stage": "PLANNED", "completed": [], "current": None}
    for number, name in enumerate(RUNS, 1):
        folder = ROOT / "runs" / name
        if folder.exists() and read(folder / "run-manifest.json")["status"] == "complete":
            receipt = verify_run(folder, payload_sha)
            state["completed"] = [r for r in state["completed"] if r["run"] != receipt["run"]] + [receipt]
            write(state_path, state)
            continue
        if not folder.exists():
            subprocess.run([sys.executable, str(PROJECT_ROOT / ".project/scripts/new_run.py"),
                            "qwen-lora-translation", name, "--question",
                            f"DeepSeek Flash exact-payload stability replicate {number}/10 on frozen 200 validation records."],
                           cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        elif read(folder / "run-manifest.json")["status"] != "planned":
            raise ValueError(f"Existing incomplete run needs manual recovery: {name}")
        state.update(stage="RUNNING", current=number, current_run=name,
                     updated_utc=datetime.now(timezone.utc).isoformat())
        write(state_path, state)
        with (QUEUE / f"round-{number:02d}.log").open("ab") as log:
            result = subprocess.run([sys.executable, "-u", "scripts/run_deepseek_valid.py", "--run-dir", str(folder)],
                                    cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            state.update(stage="FAILED", failed_round=number, exit_code=result.returncode,
                         updated_utc=datetime.now(timezone.utc).isoformat())
            write(state_path, state)
            raise RuntimeError(f"API round {number} failed; inspect local round log")
        receipt = verify_run(folder, payload_sha)
        state["completed"].append(receipt)
        state.update(stage="RUNNING", current=None, current_run=None,
                     updated_utc=datetime.now(timezone.utc).isoformat())
        write(state_path, state)
        print(json.dumps({"completed": number, "total": 10, "run": name,
                          "fingerprints": receipt["fingerprints"]}), flush=True)
    state.update(stage="GENERATION_COMPLETE_SCORING_PENDING", current=None, current_run=None,
                 updated_utc=datetime.now(timezone.utc).isoformat())
    write(state_path, state)
    print(json.dumps({"stage": state["stage"], "completed": len(state["completed"])}), flush=True)


if __name__ == "__main__":
    main()
