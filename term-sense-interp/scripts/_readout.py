# -*- coding: utf-8 -*-
"""读数工具 —— **全项目唯一实现**（审查 问题合集 5 的 C3 教训）。

历史问题：三个提取脚本各有一份读数逻辑，改一处漏两处，导致
- 7B 的 `margin_readout` 字段缺失（旧脚本）
- `decode_top1` 读在术语位而不是答案位
- `flush()` 用 "w" 模式，崩溃时把已有进度**清空**（本意相反）

本模块提供两件事：
1. `first_token_id` / `candidate_ids`：候选译文的**干净切分**，并做字节回退检查
2. `atomic_write_jsonl`：原子落盘（先写 .tmp 再 os.replace），崩溃不毁进度
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def candidate_ids(tok, cand: str) -> tuple[list[int], int]:
    """Return the complete tokenizer sequence and byte-fragment count.

    Invisible boundary tokens are not necessarily BOS. Never silently remove
    them from a sequence whose probability is being measured.
    """
    ids = tok(cand.strip(), add_special_tokens=False)["input_ids"]
    bad = sum(1 for i in ids if "\ufffd" in tok.decode([i]))
    return ids, bad


def first_token_id(tok, cand: str) -> tuple[int | None, int]:
    """Only use a visible, complete first token for the first-token proxy."""
    ids, bad = candidate_ids(tok, cand)
    if not ids:
        return None, bad
    first = tok.decode([ids[0]])
    if not first.strip() or "\ufffd" in first:
        return None, bad
    return ids[0], bad


def continuation_ids(tok, prompt: str, candidate: str) -> list[int]:
    prefix = tok(prompt, add_special_tokens=False)["input_ids"]
    full = tok(prompt + candidate, add_special_tokens=False)["input_ids"]
    if full[:len(prefix)] != prefix:
        raise ValueError("候选与 prompt 边界发生合并，不能按原答案位计分。")
    return full[len(prefix):]


def atomic_write_jsonl(path: Path, rows: list[dict]) -> None:
    """原子写 JSONL：先写临时文件再 os.replace，进程被杀也不会留下半截文件。

    ⚠️ 绝对不要用 `path.open("w")` 直接写——那是"先截断再写"，
    如果在写入过程中被杀，已有进度会被清空（本意是"最多丢 N 条"，结果相反）。
    """
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_done_keys(path: Path) -> tuple[list[dict], set[tuple[str, str]]]:
    """读已有产物，返回 (行列表, 已完成的 (term, condition) 集合) 供续跑。"""
    if not path.exists():
        return [], set()
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows.append(r)
    return rows, {(r["term"], r["condition"]) for r in rows}


def resolve_model_path(p: str) -> str:
    """把本地模型路径解析成真正含 `config.json` 的目录。

    **P33**：项目里存在两种目录布局，且症状一模一样、极易误判：
      - `00_download_modelscope.py`（早期走 modelscope SDK）→
        `blobs/ + snapshots/<hash>/ + refs/ + trees/` 缓存布局；
        真正可加载的是 `snapshots/<hash>/`，**上层目录里没有 config.json**。
      - `00b_fetch_resume.py`（现在）→ 平铺的 `config.json + *.safetensors`。

    传缓存布局的上层目录时，`Path.exists()` 为真但 `from_pretrained` 找不到
    config，会尝试去连远端，最后抛出
    `ValueError: Couldn't instantiate the backend tokenizer ... sentencepiece or tiktoken`。
    **这个报错完全不像"路径错了"**，很容易被当成"模型没下完"或"缺依赖"而查错方向
    （2026-09-17 07:30 实际就绕了十几分钟）。

    项目模型入口已迁到 ~/Models/model_paths.json；兼容旧 models/<name> 参数。
    规则：平铺目录（有 config.json）直接用；缓存目录取 snapshots 下的 hash 目录；
    都不满足就原样返回，交给 transformers 自己报错。
    """
    p = os.fspath(p)
    pth = Path(p).expanduser()
    if not pth.exists():
        store = Path(os.environ.get("LOCAL_MODEL_ROOT", str(Path.home() / "Models")))
        registry = store / "model_paths.json"
        alias = p
        legacy_roots = {
            Path(__file__).resolve().parents[1] / "models",
            Path.home() / "Desktop/term-sense-interp/models",
        }
        if pth.parent == Path("models") or pth.parent in legacy_roots:
            alias = pth.name
        if registry.is_file():
            aliases = json.loads(registry.read_text())["aliases"]
            if alias in aliases:
                pth = Path(aliases[alias])
                if not pth.is_dir():
                    raise FileNotFoundError(f"集中模型目录不可用：{pth}")
    if not pth.exists():
        return p
    if (pth / "config.json").exists():
        return str(pth.resolve())
    snaps = sorted((pth / "snapshots").glob("*")) if (pth / "snapshots").is_dir() else []
    for s in snaps:
        if (s / "config.json").exists():
            return str(s.resolve())
    return str(pth.resolve())


def preflight_candidates(tok, records: list[dict], exclude: set[str] | None = None) -> dict:
    """跑批**之前**的候选体检（审查 X5 / X7）。

    只靠"跑完再发现问题"代价太大——Yi 那次是跑完之后才从"首 token 2.8% vs 整词 89.4%"
    这个怪数反推出来的。这个函数把三件事提前到跑批前：

      1. **两候选首 token 相同**的比例（>5% → 主指标会大面积变 None）
      2. **字节回退**（首 token 是半个 UTF-8 字节）
      3. **多 token 候选**比例（首 token 口径读到的不是整个词）

    返回 dict；调用方据此决定"用首 token 口径还是整串口径"，并**打印出来留档**。
    """
    exclude = exclude or set()
    n = same = fb = multi = invisible = 0
    first_ids: dict[int, list[str]] = {}
    for r in records:
        if r["term"] in exclude:
            continue
        e, eb = first_token_id(tok, r["cand_everyday"])
        g, gb = first_token_id(tok, r["cand_gaming"])
        n += 1
        if e is None or g is None:
            invisible += 1
        if e is not None and e == g:
            same += 1
            first_ids.setdefault(e, []).append(r["term"])
        fb += (eb > 0) + (gb > 0)
        for role in ("cand_everyday", "cand_gaming"):
            ids, _ = candidate_ids(tok, r[role])
            if len(ids) > 1:
                multi += 1
    res = {
        "n_pairs": n, "unusable_first_pairs": invisible,
        "same_first_token": same,
        "same_first_token_rate": round(same / max(1, n), 4),
        "byte_fallback": fb,
        "byte_fallback_rate": round(fb / max(1, 2 * n), 4),
        "multi_token_rate": round(multi / max(1, 2 * n), 4),
        "collision_examples": {str(k): v[:5] for k, v in list(first_ids.items())[:3]},
    }
    # 判据只取两条，**多 token 率不作为否决项**（这一点想过一遍）：
    #   - 两候选首 token 相同 → 主指标恒为 0/None，**必然不可用**；
    #   - 字节回退 → 首 token 是半个 UTF-8 字节，量纲与别的模型不同，**不可用**。
    #   - 多 token 率高**不等于**不可用：候选跨几个 token 是所有 BPE 词表的常态
    #     （Qwen 73%、InternLM 99%），只要两候选的**首 token 不同**，
    #     "首 token 的 logit 差"仍然是一个合法的相对读数。
    #     整词口径是**更严格**的复核，不是"多 token 就必须换"。
    res["first_token_usable"] = (res["same_first_token_rate"] <= 0.05
                                 and res["byte_fallback_rate"] <= 0.05
                                 and invisible == 0)
    res["verdict"] = ("✅ 首 token 口径可用（建议同时报整词口径复核）" if res["first_token_usable"]
                      else "❌ 首 token 口径不可用 → 必须用整串口径")
    return res
