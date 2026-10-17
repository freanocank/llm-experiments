#!/usr/bin/env python3
"""Check package hashes with the Python standard library; no model load."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
    checked = 0
    for row in manifest["files"]:
        relative = Path(row["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Unsafe manifest path")
        p = ROOT / relative
        h = hashlib.sha256()
        with p.open("rb") as f:
            for block in iter(lambda: f.read(8 * 1024**2), b""):
                h.update(block)
        if p.stat().st_size != row["bytes"] or h.hexdigest() != row["sha256"]:
            raise RuntimeError(f"Checksum mismatch: {relative}")
        checked += 1
    editable = []
    for row in manifest.get("editable_files", []):
        path = ROOT / row["path"]
        if not path.exists():
            status = "MISSING_EDITABLE_FILE"
        else:
            h = hashlib.sha256(path.read_bytes()).hexdigest()
            status = "UNCHANGED_TEMPLATE" if h == row["initial_sha256"] else "USER_EDITED_ALLOWED"
        editable.append({"path": row["path"], "status": status})
    print(json.dumps({"status": "PASS", "fixed_files_checked": checked,
                      "editable_review_files": editable,
                      "note": "Hashes validate fixed file integrity, not translation quality or CUDA performance. Editing the listed review CSVs is allowed."}, ensure_ascii=False))


if __name__ == "__main__":
    main()
