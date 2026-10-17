#!/usr/bin/env python3
"""顺序下载 Qwen2.5 base 模型（HF 的 hf CLI 在本机会静默卡住，改用 hub 的 Python API）。

用法:
    .venv/bin/python scripts/00_download_models.py                 # 默认全部
    .venv/bin/python scripts/00_download_models.py Qwen/Qwen2.5-7B # 只下一个
"""
from __future__ import annotations

import os
import sys
import time

os.environ.setdefault("HTTPS_PROXY", "http://127.0.0.1:7890")
os.environ.setdefault("HTTP_PROXY", "http://127.0.0.1:7890")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # 本机 xet 传输会卡住，走传统 CDN

from huggingface_hub import snapshot_download  # noqa: E402

DEFAULT_MODELS = ["Qwen/Qwen2.5-1.5B", "Qwen/Qwen2.5-7B", "Qwen/Qwen2.5-14B"]
IGNORE = ["*.gguf", "*.pth", "*.msgpack", "*.h5", "*.onnx", "*.tflite"]


def fetch(repo: str, max_retry: int = 10) -> str | None:
    for attempt in range(1, max_retry + 1):
        try:
            path = snapshot_download(
                repo,
                allow_patterns=None,
                ignore_patterns=IGNORE,
                max_workers=4,
            )
            print(f"DONE {repo} -> {path}", flush=True)
            return path
        except Exception as exc:  # noqa: BLE001
            print(f"retry {repo} attempt={attempt} err={type(exc).__name__}: {exc}"[:300], flush=True)
            time.sleep(min(30, 5 * attempt))
    print(f"FAILED {repo}", flush=True)
    return None


if __name__ == "__main__":
    models = sys.argv[1:] or DEFAULT_MODELS
    for m in models:
        fetch(m)
    print("ALL_DOWNLOADS_FINISHED", flush=True)
