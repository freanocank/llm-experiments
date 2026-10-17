#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从 ModelScope 下载模型（国内可达，HF 不通时的替代路径）。

背景：本机访问 huggingface.co / hf-mirror.com 长期不通（代理时好时坏），
但 modelscope.cn 稳定可达（实测 4.4 MB/s）。ModelScope 上 Qwen 官方模型
与 HF 版本同源同格式，加载方式完全一致。

下载到 `~/Models/local/<name>/`，脚本里用本地路径即可（我们的提取/patching 脚本
都接受本地 snapshot 路径）。

用法：
    .venv/bin/python scripts/00_download_modelscope.py Qwen/Qwen2.5-0.5B
    .venv/bin/python scripts/00_download_modelscope.py Qwen/Qwen2.5-14B
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.modelscope.cn/api/v1/models"
# 只跳过确实用不到的文件。
# ⚠️ 早期版本写成 (".md", ".gitattributes", "configuration.json")，
# 但下面的过滤用的是 endswith(SKIP_SUFFIX)，`.json` 一律没被跳；
# 真正的问题是 ModelScope 的 config 列表里 tokenizer.json 排在后面、
# 中途失败就再没补上——所以这里只跳 .md / .gitattributes，其余全下。
SKIP_SUFFIX = (".md", ".gitattributes")


def http_json(url: str, retry: int = 5):
    for i in range(retry):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"  json 重试 {i+1}: {type(e).__name__}", flush=True)
            time.sleep(3)
    raise RuntimeError(f"无法获取 {url}")


def list_files(repo: str, revision: str = "master") -> list[dict]:
    d = http_json(f"{BASE}/{repo}/repo/files?Revision={revision}")
    return d.get("Data", {}).get("Files", [])


def download_file(repo: str, path: str, dest: Path, size: int, retry: int = 8) -> bool:
    url = f"{BASE}/{repo}/repo?Revision=master&FilePath={path}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    for i in range(retry):
        have = dest.stat().st_size if dest.exists() else 0
        if size and have >= size:
            return True
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0",
                "Range": f"bytes={have}-",          # 断点续传
            })
            with urllib.request.urlopen(req, timeout=60) as r, dest.open("ab") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            if not size or dest.stat().st_size >= size:
                return True
        except Exception as e:  # noqa: BLE001
            print(f"    {path} 重试 {i+1}: {type(e).__name__}", flush=True)
            time.sleep(5)
    return bool(size and dest.exists() and dest.stat().st_size >= size)


def main() -> int:
    repos = sys.argv[1:] or ["Qwen/Qwen2.5-0.5B", "Qwen/Qwen2.5-14B"]
    for repo in repos:
        name = repo.split("/")[-1]
        out = Path(os.environ.get("LOCAL_MODEL_ROOT", str(Path.home() / "Models"))) / "local" / name
        print(f"\n=== {repo} → {out.relative_to(ROOT)} ===", flush=True)
        files = [f for f in list_files(repo)
                 if not str(f.get("Path", "")).endswith(SKIP_SUFFIX)]
        total = sum(f.get("Size") or 0 for f in files)
        print(f"  文件 {len(files)} 个，合计 {total/1e9:.2f} GB", flush=True)
        t0 = time.time()
        for f in files:
            p, sz = f["Path"], (f.get("Size") or 0)
            dest = out / p
            if dest.exists() and sz and dest.stat().st_size >= sz:
                print(f"  跳过（已有） {p}", flush=True)
                continue
            print(f"  下载 {p} ({sz/1e6:.1f} MB)", flush=True)
            ok = download_file(repo, p, dest, sz)
            print(f"    {'✅' if ok else '❌'} {p}  用时 {time.time()-t0:.0f}s", flush=True)
            if not ok:
                print(f"  !! {repo} 未下完，下次运行会续传", flush=True)
        have = sum(x.stat().st_size for x in out.rglob("*") if x.is_file())
        print(f"  {name}: {have/1e9:.2f} GB / {total/1e9:.2f} GB", flush=True)
    print("\nALL_MODELSCOPE_DOWNLOADS_DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
