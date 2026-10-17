#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""比较两个提取产物是否在**同设置**下给出同一读数（DSH 001 证据脚本）。

用于回答两件事：
1. `02_extract_hf.py` 与 `02_extract_big.py` 的结果差异有多大
   （两者实现不同：前者 output_hidden_states，后者逐层 hook + 只取两个位置）；
2. 产物字段是否自我一致（`term_end` 是否落在 prompt 内、
   `readout_pos` 是否等于 `prompt_len - 1`、末层 lens 误差是否有限）。

⚠️ **DSH 002 修正**：上一版无论差多大都返回 0，报告里还写死了
`"key_set_equal": True`，等于"只打印 PASS"。现在：

- `key_set_equal` 由**实际比较**得出；
- `--strict` 打开硬门禁：数值字段最大绝对差超过 `--atol`、键集不同、
  自我一致性检查不过（`term_end` 越界 / `readout_pos` 不是末位 /
  `lens_error` 缺失或不有限 / 仍写 `term_pos` 字段）→ **退出码 1**；
- 键集不同在所有模式下都直接 `raise`（这是"两个产物不可比"，不是"差异大"）。

用法：
    .venv/bin/python scripts/25_dsh_compare_extract.py \\
        --a results/baseline/dsh001_smoke_hf.jsonl \\
        --b results/baseline/dsh001_smoke_big.jsonl \\
        --json results/repair_20260917/dsh001/evidence/hf_vs_big.json
    # 加 --strict 时，任何一项不过 → 非零退出
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

NUM_FIELDS = ("margin_readout", "margin_term", "margin_first_soft", "margin_seq_norm",
              "readout_pos", "term_start", "term_end", "prompt_len")
BOOL_FIELDS = ("decode_top1_is_everyday", "decode_top1_is_gaming", "prefix_ok_both")
# 允许"某个产物本来就不写这个字段"（例如 instruct 产物没有 margin_first_soft）。
# 但**两边都写了**的字段必须逐条比得上。
OPTIONAL_NUM_FIELDS = {"margin_first_soft", "margin_seq_norm"}
# 这些字段是"位置/长度"，必须是整数且逐条完全相等，不该有浮点容差。
EXACT_NUM_FIELDS = {"readout_pos", "term_start", "term_end", "prompt_len"}


def read(path: Path) -> dict[tuple[str, str], dict]:
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    keyed = {}
    for r in rows:
        key = (r["term"], r["condition"])
        if key in keyed:
            raise ValueError(f"{path.name} 有重复键 {key}")
        keyed[key] = r
    return keyed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="基准产物（如 02_extract_hf）")
    ap.add_argument("--b", required=True, help="对照产物（如 02_extract_big）")
    ap.add_argument("--json", default="")
    ap.add_argument("--label-a", default="")
    ap.add_argument("--label-b", default="")
    ap.add_argument("--strict", action="store_true",
                    help="把差异变成门禁：超容差/自洽性不过 → 退出码 1")
    ap.add_argument("--atol", type=float, default=1e-3, help="数值字段允许的最大绝对差")
    ap.add_argument("--layer-atol", type=float, default=1e-3, help="margin_by_layer 允许的最大绝对差")
    args = ap.parse_args()

    pa, pb = Path(args.a), Path(args.b)
    a, b = read(pa), read(pb)
    la = args.label_a or pa.stem
    lb = args.label_b or pb.stem
    if set(a) != set(b):
        raise ValueError(f"键集不同：仅 A 有 {sorted(set(a)-set(b))[:5]}，仅 B 有 {sorted(set(b)-set(a))[:5]}")

    problems: list[str] = []
    report = {"a": str(pa), "b": str(pb), "label_a": la, "label_b": lb,
              "n_units": len(a), "key_set_equal": set(a) == set(b), "atol": args.atol,
              "layer_atol": args.layer_atol, "strict": args.strict,
              "num_fields": {}, "bool_fields": {}, "decode_top1_diff": [],
              "margin_by_layer_max_abs_diff": None, "self_consistency": {},
              "problems": problems}

    print(f"== 同设置产物对比 ==\n  A = {la}（{pa.name}）\n  B = {lb}（{pb.name}）\n"
          f"  单元={len(a)}  键集一致={'是' if report['key_set_equal'] else '否'}")
    print(f"\n{'字段':<22}{'A 非空':>8}{'B 非空':>8}{'最大绝对差':>14}{'完全一致':>10}")
    for f in NUM_FIELDS:
        va = [r.get(f) for r in a.values()]
        vb = [r.get(f) for r in b.values()]
        both = [(x, y) for x, y in zip(va, vb) if isinstance(x, (int, float)) and isinstance(y, (int, float))]
        diffs = [abs(x - y) for x, y in both]
        mx = max(diffs) if diffs else None
        exact = sum(1 for x, y in both if x == y)
        a_nonnull, b_nonnull = sum(v is not None for v in va), sum(v is not None for v in vb)
        report["num_fields"][f] = {"a_nonnull": a_nonnull, "b_nonnull": b_nonnull,
                                   "n_compared": len(both), "max_abs_diff": mx, "exact_equal": exact}
        print(f"{f:<22}{a_nonnull:>8}{b_nonnull:>8}"
              f"{(f'{mx:.3e}' if mx is not None else '—'):>14}{exact:>7}/{len(both)}")
        # 门禁 1：两边都写了这个字段，就必须逐条比得上
        if a_nonnull and b_nonnull:
            if len(both) != len(a):
                problems.append(f"{f}: 可比条数 {len(both)} != 单元数 {len(a)}")
            elif mx is not None and mx > (1e-12 if f in EXACT_NUM_FIELDS else args.atol):
                problems.append(f"{f}: 最大绝对差 {mx:.3e} 超过容差")
        elif a_nonnull or b_nonnull:
            # 只有一侧有值：不是"通过"，而是"这一侧根本没写这个字段"。如实记为缺口。
            only = la if a_nonnull else lb
            problems.append(f"{f}: 只有 {only} 写了（A={a_nonnull} B={b_nonnull}），"
                            f"另一侧整列为空，无法对拍")
        else:
            report["num_fields"][f]["both_absent"] = True

    for f in BOOL_FIELDS:
        agree = sum(1 for k in a if bool(a[k].get(f)) == bool(b[k].get(f)))
        report["bool_fields"][f] = {"agree": agree, "n": len(a)}
        print(f"{f:<22}{'':>16}{'':>14}{agree:>7}/{len(a)}")
        if agree != len(a):
            problems.append(f"{f}: 只有 {agree}/{len(a)} 一致")

    top1_bad = [k for k in a if a[k].get("decode_top1") != b[k].get("decode_top1")]
    report["decode_top1_diff"] = [{"term": t, "condition": c,
                                   "a": a[(t, c)].get("decode_top1"), "b": b[(t, c)].get("decode_top1")}
                                  for t, c in top1_bad]
    print(f"\n  decode_top1 不同：{len(top1_bad)}/{len(a)}  {report['decode_top1_diff'][:5]}")
    if top1_bad:
        problems.append(f"decode_top1: {len(top1_bad)} 条不同")

    layer_diffs = []
    layer_len_mismatch = 0
    layers_extra_a: set = set()
    layers_extra_b: set = set()
    for k in a:
        ma, mb = a[k].get("margin_by_layer") or [], b[k].get("margin_by_layer") or []
        la_, lb_ = a[k].get("lens_layers") or [], b[k].get("lens_layers") or []
        if len(ma) != len(mb) or len(la_) != len(lb_):
            # 两个提取器的**层采样策略**本来就不同（`02_extract_hf` 每层都算，
            # `02_extract_big` 默认每 2 层 + 末层，为省内存）。这不是错误，
            # 但必须只比较**共同层**，不能拿长度不同当"通过"。
            layer_len_mismatch += 1
            common_layers = sorted(set(la_) & set(lb_))
            layers_extra_a |= set(la_) - set(lb_)
            layers_extra_b |= set(lb_) - set(la_)
            idx_a = {L: i for i, L in enumerate(la_)}
            idx_b = {L: i for i, L in enumerate(lb_)}
            pairs = [(ma[idx_a[L]], mb[idx_b[L]]) for L in common_layers
                     if idx_a[L] < len(ma) and idx_b[L] < len(mb)]
        else:
            pairs = list(zip(ma, mb))
        for x, y in pairs:
            if isinstance(x, (int, float)) and isinstance(y, (int, float)) and math.isfinite(x) and math.isfinite(y):
                layer_diffs.append(abs(x - y))
    report["margin_by_layer_max_abs_diff"] = max(layer_diffs) if layer_diffs else None
    report["margin_by_layer_n_compared"] = len(layer_diffs)
    report["margin_by_layer_len_mismatch_units"] = layer_len_mismatch
    report["margin_by_layer_only_in_a"] = sorted(layers_extra_a)
    report["margin_by_layer_only_in_b"] = sorted(layers_extra_b)
    print(f"  margin_by_layer 最大绝对差：{report['margin_by_layer_max_abs_diff']}"
          f"（比较 {len(layer_diffs)} 个数）")
    if layer_len_mismatch:
        print(f"    注意：{layer_len_mismatch} 个单元的两侧层数不同（层采样策略不同），"
              f"已只比较共同层；仅 A 有 {report['margin_by_layer_only_in_a']}，"
              f"仅 B 有 {report['margin_by_layer_only_in_b']}")
        if not layer_diffs:
            problems.append("margin_by_layer: 两侧没有任何共同层，无法对拍")
    if report["margin_by_layer_max_abs_diff"] is not None \
            and report["margin_by_layer_max_abs_diff"] > args.layer_atol:
        problems.append(f"margin_by_layer: 最大绝对差 {report['margin_by_layer_max_abs_diff']:.3e} 超过容差")

    print("\n== 产物自我一致性 ==")
    for key, rows in ((la, a), (lb, b)):
        bad_term = [t for t, r in rows.items()
                    if r.get("term_end") is not None and not (0 <= r["term_end"] < r.get("prompt_len", 0))]
        bad_readout = [t for t, r in rows.items()
                       if r.get("readout_pos") is not None and r.get("prompt_len") is not None
                       and r["readout_pos"] != r["prompt_len"] - 1]
        errs = [r.get("lens_error") for r in rows.values() if isinstance(r.get("lens_error"), (int, float))]
        nonfinite = [t for t, r in rows.items()
                     if isinstance(r.get("lens_error"), (int, float)) and not math.isfinite(r["lens_error"])]
        has_term_pos = any("term_pos" in r for r in rows.values())
        report["self_consistency"][key] = {
            "term_end_out_of_range": len(bad_term),
            "readout_pos_not_last": len(bad_readout),
            "lens_error_max": max(errs) if errs else None,
            "lens_error_n": len(errs),
            "lens_error_nonfinite": len(nonfinite),
            "has_term_pos_field": has_term_pos,
        }
        sc = report["self_consistency"][key]
        print(f"  {key}: term_end 越界={sc['term_end_out_of_range']} "
              f"readout_pos≠末位={sc['readout_pos_not_last']} "
              f"lens_error max={sc['lens_error_max']} (n={sc['lens_error_n']}) "
              f"含 term_pos 字段={'是' if sc['has_term_pos_field'] else '否'}")
        if sc["term_end_out_of_range"]:
            problems.append(f"{key}: term_end 越界 {sc['term_end_out_of_range']} 条")
        if sc["readout_pos_not_last"]:
            problems.append(f"{key}: readout_pos 不是末位 {sc['readout_pos_not_last']} 条")
        if not sc["lens_error_n"]:
            problems.append(f"{key}: 没有逐单元 lens_error（末层重建未自校验）")
        if sc["lens_error_nonfinite"]:
            problems.append(f"{key}: lens_error 非有限 {sc['lens_error_nonfinite']} 条")
        if sc["has_term_pos_field"]:
            problems.append(f"{key}: 仍在写已废弃的 term_pos 字段")

    report["problems_count"] = len(problems)
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n写出 {args.json}")

    if problems:
        print(f"\n== 发现 {len(problems)} 个问题 ==")
        for p in problems:
            print(f"  ❌ {p}")
        if args.strict:
            print("STRICT 模式：退出码 1")
            return 1
        print("（未加 --strict，仅报告；加 --strict 会让这一轮以非零码失败）")
    else:
        print("\n✅ 所有比较与自洽性检查通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
