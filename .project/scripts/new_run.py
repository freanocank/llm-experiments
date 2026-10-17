#!/usr/bin/env python3
"""Prepare a new, empty run record. Never execute experiments or load models."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def git_value(root, *args):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def prepare_run(root, experiment, run_id, question=None):
    registry = json.loads((root / ".project/experiments.json").read_text(encoding="utf-8"))
    known = {item["id"]: item for item in registry["experiments"]}
    if experiment not in known:
        raise ValueError("Unknown experiment; register it in .project/experiments.json first.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", run_id):
        raise ValueError("Use 1-80 lowercase letters, digits, hyphens or underscores.")
    folder = root / known[experiment]["path"] / "runs" / run_id
    if not folder.resolve().is_relative_to(root.resolve()):
        raise ValueError("Run directory must stay inside the repository.")
    manifest = json.loads((root / ".project/templates/run-manifest.json").read_text(encoding="utf-8"))
    # Read Git state BEFORE creating anything, so this run does not dirty its own provenance.
    manifest.update(experiment_id=experiment, run_id=run_id, question=question,
                    created_utc=datetime.now(timezone.utc).isoformat())
    status = git_value(root, "status", "--porcelain", "--untracked-files=normal")
    manifest["code"] = {"commit": git_value(root, "rev-parse", "--verify", "HEAD"),
                        "dirty": status != "" if status is not None else None}
    manifest["environment"].update(python=platform.python_version(), platform=platform.platform())
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.mkdir(exist_ok=False)
    for name in ("inputs", "outputs", "logs"):
        (folder / name).mkdir()
    (folder / "run-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (folder / "README.md").write_text(
        f"# {run_id}\n\n状态：planned；尚未运行。\n\n"
        "先补齐 run-manifest.json 的问题、模型、版本、生成设置及运行命令。\n"
        "本工具仅建立记录目录；不会替旧脚本改写输出位置或调用模型。\n"
        "执行前确认脚本实际输出到本批次；完成后记录文件哈希和验证状态。\n",
        encoding="utf-8")
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", help="ID from .project/experiments.json")
    parser.add_argument("run_id", help="For example 2026-09-20_01")
    parser.add_argument("--question")
    args = parser.parse_args()
    try:
        path = prepare_run(ROOT, args.experiment, args.run_id, args.question)
    except (ValueError, FileExistsError) as error:
        parser.exit(2, f"Not created: {error}\n")
    print(json.dumps({"path": str(path), "status": "planned", "model_called": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
