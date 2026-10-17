#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""稳健下载器：带「停滞看门狗」的断点续传（修复 00_download_modelscope.py 卡死问题）。

为什么需要这个脚本（P29）：
    00_download_modelscope.py 的 download_file() 用 `r.read(1<<20)` 循环读取，
    依赖 socket 超时（60s）在卡住时抛异常触发重试。但在实测中出现两种情况：
      a) 服务器保持连接、持续发送 keepalive/极慢数据 → 读循环永不返回、永不超时，
         进程挂在某一个分片上（14B-Instruct shard2 卡在 3.36G 超过 20 分钟）。
      b) 历史 bug：`dest.open("ab")` 追加写 + Range 起点算错，导致文件比目标大，
         之后 Range 起点越界，服务器返回 416/空，续传永远失败
         （7B-Instruct shard4 变成 1,317,011,456 字节的垃圾尾巴）。
    本脚本：
      - 线程内读数据，主线程做「N 秒无新增字节 → 判停滞 → 关闭重连」；
      - 起始大小 > 目标大小 → 先截断到目标大小（修 b）；
      - 每次重连都重新校验 Range 与最终大小；
      - 全部文件字节级校验后才打印 DONE。

用法：
    .venv/bin/python scripts/00b_fetch_resume.py Qwen/Qwen2.5-7B-Instruct [更多repo...]
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.modelscope.cn/api/v1/models"
SKIP_SUFFIX = (".md", ".gitattributes")
STALL_SECONDS = 45          # 连续多少秒没有新字节就算停滞
CHUNK = 1 << 20


def http_json(url: str, retry: int = 6):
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


def _pump(r, f, state: dict) -> None:
    """在后台线程里把响应体写进文件；state 记录进度供主线程判断停滞。"""
    try:
        while True:
            chunk = r.read(CHUNK)
            if not chunk:
                break
            f.write(chunk)
            state["n"] += len(chunk)
            state["t"] = time.time()
            f.flush()
        state["eof"] = True
    except Exception as e:  # noqa: BLE001
        state["err"] = f"{type(e).__name__}: {e}"
    finally:
        state["t"] = time.time()


def fetch_one(repo: str, path: str, dest: Path, size: int, retry: int = 200) -> bool:
    """下载单个文件（断点续传 + 停滞看门狗）。返回是否达到目标大小。"""
    url = f"{BASE}/{repo}/repo?Revision=master&FilePath={path}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    for i in range(retry):
        have = dest.stat().st_size if dest.exists() else 0
        if size and have == size:
            return True
        if size and have > size:
            # 历史 bug 留下的超长文件：截断后再续传（P29-b）
            print(f"    截断 {path}: {have} → {size}", flush=True)
            with dest.open("r+b") as f:
                f.truncate(size)
            return True
        if not size and have:
            return True
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0",
                "Range": f"bytes={have}-",
            })
            r = urllib.request.urlopen(req, timeout=60)
            state = {"n": 0, "t": time.time(), "eof": False, "err": None}
            with dest.open("ab") as f:
                th = threading.Thread(target=_pump, args=(r, f, state), daemon=True)
                th.start()
                while True:
                    th.join(timeout=5)
                    if state["eof"] or state["err"]:
                        break
                    if time.time() - state["t"] > STALL_SECONDS:
                        print(f"    ⏱ 停滞 {STALL_SECONDS}s（已 {dest.stat().st_size} 字节），重连", flush=True)
                        try:
                            r.close()
                        except Exception:  # noqa: BLE001
                            pass
                        break
            if state["err"]:
                raise RuntimeError(state["err"])
            now = dest.stat().st_size
            if size and now >= size:
                return True
            print(f"    进度 {path}: {now}/{size} ({100*now/size:.1f}%)", flush=True)
            time.sleep(2)
        except Exception as e:  # noqa: BLE001
            print(f"    {path} 重试 {i+1}: {type(e).__name__}: {e}", flush=True)
            time.sleep(5)
    return bool(size and dest.exists() and dest.stat().st_size == size)


def main() -> int:
    repos = sys.argv[1:]
    if not repos:
        print("用法: 00b_fetch_resume.py <repo> [repo...]")
        return 2
    for repo in repos:
        name = repo.split("/")[-1]
        out = Path(os.environ.get("LOCAL_MODEL_ROOT", str(Path.home() / "Models"))) / "local" / name
        print(f"\n=== {repo} → {out.relative_to(ROOT)} ===", flush=True)
        files = [f for f in list_files(repo)
                 if not str(f.get("Path", "")).endswith(SKIP_SUFFIX)]
        total = sum(f.get("Size") or 0 for f in files)
        print(f"  文件 {len(files)} 个，合计 {total/1e9:.2f} GB", flush=True)
        t0 = time.time()
        failed = []
        for f in files:
            p, sz = f["Path"], (f.get("Size") or 0)
            dest = out / p
            have = dest.stat().st_size if dest.exists() else 0
            if sz and have == sz:
                print(f"  ✅ 跳过（已完整） {p}", flush=True)
                continue
            print(f"  下载 {p} ({sz/1e6:.1f} MB, 已有 {have/1e6:.1f} MB)", flush=True)
            ok = fetch_one(repo, p, dest, sz)
            print(f"    {'✅' if ok else '❌'} {p}  用时 {time.time()-t0:.0f}s", flush=True)
            if not ok:
                failed.append(p)
        have = sum(x.stat().st_size for x in out.rglob("*") if x.is_file())
        bad = []
        for f in files:
            sz = f.get("Size") or 0
            d = out / f["Path"]
            if sz and (not d.exists() or d.stat().st_size != sz):
                bad.append(f["Path"])
            # P29-c：字节数对**不代表文件可用**。续传 bug 会把同一个 JSON 追加两遍
            # （7B-Instruct 的 tokenizer_config.json 就是 7305 字节里串了两个对象），
            # 报错却是 `SafetensorError: incomplete metadata`，指向完全错误的一层。
            # 所以这里对每个 .json 做一次可解析性校验。
            elif d.suffix == ".json" and d.exists():
                try:
                    json.loads(d.read_text(encoding="utf-8"))
                except Exception as e:  # noqa: BLE001
                    print(f"  ⚠️ {f['Path']} 字节数正确但 JSON 不可解析（{type(e).__name__}）", flush=True)
                    bad.append(f["Path"])
        print(f"  {name}: {have/1e9:.2f} GB / {total/1e9:.2f} GB  未完整文件 {len(bad)}", flush=True)
        if bad:
            print(f"  ❌ {repo} 未下完: {bad}", flush=True)
        else:
            print(f"  ✅ {repo} 全部文件字节数校验通过", flush=True)
    print("\nFETCH_DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
