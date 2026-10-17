"""Bind new runs to inputs and code; refuse silently resuming legacy artifacts.

Weights use resolved paths, sizes and nanosecond mtimes (not a full byte hash).
Tokenizer/config and project source files are SHA-256 hashed. This is run
identity protection, not a claim of independently verified model authenticity.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

_LOCKS = []


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def _save(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def prepare_run(output, records, model, settings, script, *, key_fields=("term", "condition")):
    output, script = Path(output), Path(script)
    keys = [tuple(r[k] for k in key_fields) for r in records]
    if len(keys) != len(set(keys)):
        raise ValueError("输入包含重复实验单元，拒绝运行。")
    model_path = Path(model).expanduser()
    if not model_path.is_dir():
        raise ValueError("修复后的运行请传本地模型目录，以便记录确切配置与权重身份。")
    model_path = model_path.resolve()
    small, weights = {}, {}
    for f in sorted(model_path.iterdir()):
        if not f.is_file():
            continue
        if f.suffix in {".json", ".txt", ".model", ".tiktoken", ".jinja"}:
            small[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
        elif f.suffix in {".safetensors", ".bin"}:
            stat = f.stat()
            weights[f.name] = [str(f.resolve()), stat.st_size, stat.st_mtime_ns]
    sources = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
               for f in sorted(script.parent.glob("*.py"))}
    identity = {
        "schema": "run-identity-v2", "model_path": str(model_path),
        "model_config_tokenizer_sha256": small, "weight_file_stats": weights,
        "records_sha256": digest(records), "settings": settings,
        "entrypoint": script.name, "sources_sha256": sources,
        "key_fields": list(key_fields), "expected_keys": keys,
    }
    signature = digest(identity)
    manifest = output.with_suffix(".run.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    lock = output.with_suffix(".lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        raise RuntimeError(f"同一产物已有运行占用：{output}。请使用新 tag。") from None
    _LOCKS.append(lock)  # Hold until process exit, including while loading weights.
    if output.exists() and not manifest.exists():
        raise RuntimeError(f"保留旧产物 {output.name}：没有运行指纹，不能混入新结果。请使用新 tag。")
    if manifest.exists():
        old = json.loads(manifest.read_text())
        if old.get("signature") != signature:
            raise RuntimeError("数据、模型、参数或程序版本发生变化；拒绝续跑。请使用新 tag。")
    if output.exists():
        rows = [json.loads(l) for l in output.read_text().splitlines() if l.strip()]
        existing = [tuple(r[k] for k in key_fields) for r in rows]
        if len(existing) != len(set(existing)) or not set(existing) <= set(keys):
            raise ValueError("已有结果含重复或不属于当前输入的单元。")
    _save(manifest, {"signature": signature, "identity": identity,
                     "status": "running", "started_or_resumed_utc": datetime.now(timezone.utc).isoformat()})
    return manifest


def finish_run(manifest, rows):
    manifest = Path(manifest)
    info = json.loads(manifest.read_text())
    fields = info["identity"]["key_fields"]
    expected = {tuple(k) for k in info["identity"]["expected_keys"]}
    actual = [tuple(r[k] for k in fields) for r in rows]
    if len(actual) != len(set(actual)) or not set(actual) <= expected:
        raise ValueError("结果键重复或超出本次输入。")
    info.update(status="complete" if set(actual) == expected else "partial",
                completed_units=len(actual), expected_units=len(expected),
                checked_utc=datetime.now(timezone.utc).isoformat())
    _save(manifest, info)
