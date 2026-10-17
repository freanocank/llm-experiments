#!/usr/bin/env python3
"""Inventory local model files and package metadata without loading models or using the network."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


PACKAGES = [
    "mlx", "mlx-lm", "mlx-vlm", "torch", "transformers",
    "unbabel-comet", "sacrebleu", "huggingface-hub", "PyYAML",
]


def command(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=20)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def inspect_environment(executable):
    code = (
        "import sys,json,importlib.metadata as m\n"
        f"names={PACKAGES!r}\n"
        "out={'executable':sys.executable,'python':sys.version,'packages':{}}\n"
        "for name in names:\n"
        " try: out['packages'][name]=m.version(name)\n"
        " except m.PackageNotFoundError: out['packages'][name]=None\n"
        "print(json.dumps(out))\n"
    )
    raw = command([str(executable), "-c", code])
    if raw is None:
        return {"executable": str(executable), "error": "metadata inspection failed"}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"executable": str(executable), "error": "invalid metadata output"}


def inspect_model(root):
    report = {
        "path": str(root), "exists": root.is_dir(),
        "model_loaded": False, "weight_sha256_verified": False,
        "training_compatibility": "NOT_RUN", "files": [], "errors": [],
    }
    if not root.is_dir():
        report["errors"].append("model directory missing")
        return report
    try:
        config = json.loads((root / "config.json").read_text())
        report["model_type"] = config.get("model_type")
        report["quantization"] = config.get("quantization")
        report["num_layers"] = config.get("text_config", config).get("num_hidden_layers")
        index_path = root / "model.safetensors.index.json"
        weight_map = json.loads(index_path.read_text())["weight_map"] if index_path.exists() else {}
        shards = sorted(set(weight_map.values())) if weight_map else sorted(p.name for p in root.glob("*.safetensors"))
        if not shards:
            report["errors"].append("no weight shards found")
        for name in shards:
            path = (root / name).resolve()
            if not path.is_relative_to(root.resolve()):
                raise ValueError("shard index points outside the model directory")
            if not path.is_file():
                report["errors"].append(f"missing shard: {name}")
                continue
            with path.open("rb") as stream:
                header_size = struct.unpack("<Q", stream.read(8))[0]
                if not 0 < header_size <= 64 * 1024 * 1024:
                    raise ValueError(f"unexpected safetensors header size: {name}")
                header = json.loads(stream.read(header_size))
            tensors = {key: value for key, value in header.items() if key != "__metadata__"}
            expected_bytes = 8 + header_size + max(v["data_offsets"][1] for v in tensors.values())
            actual_bytes = path.stat().st_size
            missing_keys = sorted(key for key, shard in weight_map.items() if shard == name and key not in tensors)
            ok = expected_bytes == actual_bytes and not missing_keys
            report["files"].append({
                "file": name, "bytes": actual_bytes, "header_extent_bytes": expected_bytes,
                "header_extent_and_index_ok": ok, "tensor_count": len(tensors),
                "missing_indexed_tensors": missing_keys,
            })
            if not ok:
                report["errors"].append(f"header/index mismatch: {name}")
        report["weight_bytes_present"] = sum(item["bytes"] for item in report["files"])
        report["metadata_sha256"] = {}
        for name in ["config.json", "tokenizer.json", "tokenizer_config.json", "chat_template.jinja", "generation_config.json", "model.safetensors.index.json"]:
            path = root / name
            if path.is_file():
                report["metadata_sha256"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
            elif name in {"config.json", "tokenizer.json", "tokenizer_config.json"}:
                report["errors"].append(f"missing required metadata: {name}")
        source = root / "SOURCE.json"
        report["recorded_source"] = json.loads(source.read_text()) if source.exists() else None
        generation = root / "generation_config.json"
        backup = root / "generation_config.json.orig-backup"
        report["generation_config"] = json.loads(generation.read_text()) if generation.exists() else None
        report["generation_config_differs_from_local_backup"] = (
            report["generation_config"] != json.loads(backup.read_text()) if backup.exists() else None
        )
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        report["errors"].append(str(error))
    report["file_structure_status"] = "PASS" if not report["errors"] else "FAIL"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    model_root = Path(os.environ.get("LOCAL_MODEL_ROOT", str(Path.home() / "Models"))).expanduser()
    parser.add_argument("--model-dir", type=Path, default=model_root / "mlx/Qwen3.5-4B-MLX-4bit")
    parser.add_argument("--python", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        parser.error("output already exists; choose a new snapshot name")
    disk = shutil.disk_usage(Path(__file__).resolve().parents[1])
    report = {
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Offline file/header and package-metadata inventory; no model imports, downloads, inference, training or scoring.",
        "machine": {
            "platform": platform.platform(), "machine": platform.machine(),
            "chip": command(["sysctl", "-n", "machdep.cpu.brand_string"]),
            "memory_bytes": command(["sysctl", "-n", "hw.memsize"]),
            "disk_free_bytes": disk.free,
        },
        "model": inspect_model(args.model_dir.expanduser()),
        "environments": [inspect_environment(p.expanduser()) for p in (args.python or [Path(sys.executable)])],
        "weights_integrity_limit": "Header checks cannot detect arbitrary payload corruption; full weight hashing is still required before freezing a real run.",
    }
    encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(encoded)
        print(json.dumps({"output": str(args.output), "model_file_structure": report["model"].get("file_structure_status"), "model_execution": "NOT_RUN"}, ensure_ascii=False))
    else:
        print(encoded, end="")


if __name__ == "__main__":
    main()
