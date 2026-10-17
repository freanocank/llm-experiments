#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载「非 Qwen 家族」备选模型，用于跨家族复现 / 反向对照。

设计要点：
- HF 直连不通（curl 超时），走 hf-mirror.com；hub 库对镜像偶发 SSL 超时，故加长重试。
- 顺序下载、逐个落盘，按「小 → 大」排序，先拿快的。
- 断点续传：snapshot_download 自带 resume，重跑本脚本即可。
- 每类只取一个（见文件末尾 PLan）。

用法：
    .venv/bin/python scripts/30_download_alt_families.py            # 全部（按顺序）
    .venv/bin/python scripts/30_download_alt_families.py --batch 1  # 只下第 1 批
"""
from __future__ import annotations

import argparse
import os
import sys
import time

os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"   # HF 直连不通
os.environ["HF_HUB_DISABLE_XET"] = "1"                # xet 传输在本机会卡住
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "60")

from huggingface_hub import snapshot_download  # noqa: E402

# (批次, 类别, repo, 预计GB, 说明)
# 排序原则：小家族先下、每个家族 base→instruct 连着下（这样一个家族很快就能成套使用）。
PLAN = [
    # ---- 第 1 批：D 类反向对照（最小，且 base/instruct 共用同一分词器）----
    (1, "D-base", "unsloth/Llama-3.2-1B", 2.5,
     "与 Llama-3.1-8B 同一分词器（128k 英文词表）；实测该分词器下 18% 的中文候选首 token 是字节碎片"),
    (1, "D-instruct", "unsloth/Llama-3.2-1B-Instruct", 2.5,
     "同上分词器；用于回答「不听话是 base 的毛病还是任务的问题」"),
    # ---- 第 2 批：B 类特殊架构（小尺寸先验证能否跑通）----
    (2, "B-base", "internlm/internlm2_5-1_8b", 4,
     "上海AI Lab，需 trust_remote_code"),
    (2, "B-instruct", "internlm/internlm2_5-1_8b-chat", 4,
     "同家族 instruct 对照"),
    # ---- 第 3 批：A 类主力（标准架构，最好接）----
    (3, "A-base", "01-ai/Yi-1.5-9B", 18,
     "中文原生 + Llama 架构（脚本基本不用改）；实测首 token 无碎片"),
    (3, "A-instruct", "01-ai/Yi-1.5-9B-Chat", 18,
     "同家族 instruct 对照"),
    # ---- 第 4 批：C 类 MoE（最重，占总量一半以上，放最后）----
    (4, "C-base", "deepseek-ai/DeepSeek-V2-Lite", 31,
     "唯一现实可跑的中文 MoE（16B 总参 / 2.4B 激活）；MLA 注意力，MPS 风险最高"),
    (4, "C-instruct", "deepseek-ai/DeepSeek-V2-Lite-Chat", 31,
     "同家族 instruct 对照"),
]

IGNORE = ["*.gguf", "*.pth", "*.msgpack", "*.h5", "*.onnx", "*.tflite", "*.ot"]


def fetch(repo: str, retries: int = 12) -> str | None:
    for i in range(1, retries + 1):
        try:
            p = snapshot_download(repo, ignore_patterns=IGNORE, max_workers=4)
            print(f"  ✅ DONE {repo}\n     -> {p}", flush=True)
            return p
        except Exception as e:  # noqa: BLE001
            msg = f"{type(e).__name__}: {e}"[:200]
            print(f"  retry {i}/{retries}  {repo}  {msg}", flush=True)
            time.sleep(min(60, 5 * i))
    print(f"  ❌ FAILED {repo}", flush=True)
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", type=int, default=0, help="只下某一批；0=全部")
    a = ap.parse_args()

    todo = [x for x in PLAN if a.batch in (0, x[0])]
    print(f"计划下载 {len(todo)} 个模型，共约 {sum(x[3] for x in todo):.0f} GB")
    print("（实测带宽 ~1.4 MB/s，且并发不叠加）\n")

    ok, bad = [], []
    for batch, cat, repo, gb, why in todo:
        print(f"[批{batch}][{cat}] {repo}  约 {gb} GB  ≈ {gb*1024/1.4/3600:.1f} 小时", flush=True)
        print(f"    理由：{why}", flush=True)
        (ok if fetch(repo) else bad).append(repo)

    print(f"\n成功 {len(ok)}：")
    for r in ok:
        print("  ", r)
    if bad:
        print(f"失败 {len(bad)}（重跑本脚本可续传）：")
        for r in bad:
            print("  ", r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
