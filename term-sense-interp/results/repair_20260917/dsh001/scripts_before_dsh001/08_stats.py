#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""对已有结果做统计检验——回答"数据够不够有说服力"。

做四件事：
1. 每个条件 vs 无语境基线：配对 t 检验 + Cohen's d（配对设计，同一批术语）
2. 每个条件下的"游戏义胜出率"vs 50%：二项检验（判断是不是真的偏向某一边）
3. 三组关键对比（语境/框架/术语表）：配对 t 检验 + 效应量
4. 多重比较校正（Benjamini-Hochberg FDR），因为同一批数据做了多次比较

用法：
    .venv/bin/python scripts/08_stats.py
"""

from __future__ import annotations

import json
import math
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "results" / "baseline"
# 首字相同的术语：首 token 口径不可用，必须排除
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
LBL = {
    "cond0_noctx": "无语境（基线）",
    "cond1_default": "日常语境句",
    "cond2_gaming": "游戏语境句",
    "cond3_glossary": "游戏句+术语表",
    "cond4_frame_everyday": "歧义句+日常框架",
    "cond5_frame_gaming": "歧义句+游戏框架",
    "cond6_glossary_explain": "游戏句+术语表(解释)",
}


# ---------------------------------------------------------------- 统计工具
def t_cdf(t: float, df: float) -> float:
    """Student-t 的 CDF，用不完全贝塔函数的标准连分数实现。"""
    x = df / (df + t * t)
    ib = betainc(df / 2, 0.5, x)
    return 1 - 0.5 * ib if t > 0 else 0.5 * ib


def betainc(a: float, b: float, x: float) -> float:
    """正则化不完全贝塔函数 I_x(a,b)，Numerical Recipes 的连分数法。"""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * cf(a, b, x) / a
    return 1 - front * cf(b, a, 1 - x) / b


def cf(a: float, b: float, x: float, itmax: int = 200, eps: float = 3e-12) -> float:
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    if abs(d) < 1e-30:
        d = 1e-30
    d = 1 / d
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        if abs(d) < 1e-30:
            d = 1e-30
        c = 1 + aa / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        if abs(d) < 1e-30:
            d = 1e-30
        c = 1 + aa / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < eps:
            break
    return h


def paired_t(a: list[float], b: list[float]) -> tuple[float, float, float]:
    """配对 t 检验，返回 (t, df, 双尾 p)。"""
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    if n < 3:
        return float("nan"), 0, float("nan")
    md = st.mean(d)
    sd = st.stdev(d) if n > 1 else 0.0
    if sd == 0:
        return float("inf"), n - 1, 0.0
    t = md / (sd / math.sqrt(n))
    p = 2 * (1 - t_cdf(abs(t), n - 1))
    return t, n - 1, p


def cohens_d(a: list[float], b: list[float]) -> float:
    d = [x - y for x, y in zip(a, b)]
    sd = st.stdev(d) if len(d) > 1 else 0.0
    return st.mean(d) / sd if sd else float("inf")


def binom_two_sided(k: int, n: int, p: float = 0.5) -> float:
    """精确二项检验（双尾）。"""
    def pmf(i):
        return math.comb(n, i) * p ** i * (1 - p) ** (n - i)
    target = pmf(k)
    return min(1.0, sum(pmf(i) for i in range(n + 1) if pmf(i) <= target + 1e-12))


def bh_fdr(pvals: list[float]) -> list[float]:
    """Benjamini-Hochberg 校正，返回调整后的 p。"""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    prev = 1.0
    for rank, i in enumerate(reversed(order), start=1):
        pos = m - rank + 1
        val = min(prev, pvals[i] * m / pos)
        adj[i] = val
        prev = val
    return adj


def bootstrap_ci(vals: list[float], n_boot: int = 2000, alpha: float = 0.05,
                 seed: int = 0) -> tuple[float, float]:
    """配对差值的 bootstrap 95% 置信区间。"""
    import random
    rnd = random.Random(seed)
    n = len(vals)
    if n < 3:
        return (float("nan"), float("nan"))
    means = []
    for _ in range(n_boot):
        means.append(sum(vals[rnd.randrange(n)] for _ in range(n)) / n)
    means.sort()
    lo = means[int(alpha / 2 * n_boot)]
    hi = means[int((1 - alpha / 2) * n_boot) - 1]
    return lo, hi


def star(p: float) -> str:
    if p != p:
        return ""
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return ""


# ---------------------------------------------------------------- 主流程
DEFAULT_RUNS = [
    ("1.5B", "qwen2.5-1.5b-v4", BASE / "qwen2.5-1.5b-v4.jsonl"),
    ("7B", "qwen2.5-7b", BASE / "qwen2.5-7b.jsonl"),
]


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", nargs="+", default=[],
                    help="要分析的 tag（对应 results/baseline/<tag>.jsonl）；不传则跑默认两组")
    ap.add_argument("--label", default="", help="自定义显示名，配合单个 --tags 使用")
    args = ap.parse_args()

    print("=" * 78)
    print("统计检验：数据到底有没有说服力")
    print("=" * 78)

    # P30：早期写成 `for _ in [0]`，只取 tags[0]；传 4 个 tag 也只跑第一个，
    # 静默丢掉后面三个。多尺度对比依赖这个脚本一次跑完，必须逐个 tag 都跑。
    runs = ([(args.label or t, t, BASE / f"{t}.jsonl") for t in args.tags]
            if args.tags else DEFAULT_RUNS)
    for tag, name, path in runs:
        if not path.exists():
            print(f"[跳过] {path.name} 不存在")
            continue
        rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        per: dict[str, dict[str, float]] = {}
        for r in rows:
            if r["term"] in EXCLUDE or r.get("margin_readout") is None:
                continue
            per.setdefault(r["term"], {})[r["condition"]] = r["margin_readout"]

        # 注意：不能要求"所有术语在所有条件都有值"——那样任何一列缺几个值
        # 就会把整列丢掉（exp166-7b 上因此少算了 cond1/cond2）。
        # 改为逐个条件报告可用样本量，配对检验只在有值的子集上做。
        conds = [c for c in LBL if any(c in v for v in per.values())]
        cond_n = {c: sum(1 for v in per.values() if c in v) for c in conds}
        # 公共交集：只在"六个条件都有值"的术语上做全部统计。
        # 早期版本让每个对比各自取子集，导致不同对比的 n 不同、排名不可比
        # （审稿意见 A6-3）。
        common = [t for t in per if all(c in per[t] for c in conds)]
        if len(common) < len(per):
            print(f"  [口径] 公共交集 {len(common)} 个术语"
                  f"（总 {len(per)}，缺条件的 {len(per) - len(common)} 个被排除）")
        per = {t: per[t] for t in common}
        print(f"\n{'─' * 78}\n【{name}】有效术语 {len(per)} 个，条件 {len(conds)} 个\n{'─' * 78}")

        def paired(a_cond: str, b_cond: str) -> list[str]:
            """返回两个条件都有值的术语列表（配对样本）。"""
            return [t for t in per if a_cond in per[t] and b_cond in per[t]]

        # 1) 各条件 vs 无语境基线
        print(f"\n① 各条件 vs 无语境基线（配对 t 检验，n={len(per)}）")
        print(f"   {'条件':<18}{'均值':>8}{'差值':>9}{'d_z':>8}{'t':>8}{'p':>12}{'':>4}"
          f"   （d_z = 配对差值标准化，勿与其他 d 直接比大小）")
        raw_p, tests = [], []
        for c in conds:
            if c == "cond0_noctx":
                continue
            sub = paired(c, "cond0_noctx")
            vals = [per[t][c] for t in sub]
            base = [per[t]["cond0_noctx"] for t in sub]
            t, df, p = paired_t(vals, base)
            d = cohens_d(vals, base)
            raw_p.append(p)
            tests.append((c, st.mean(vals), st.mean(vals) - st.mean(base), d, t, p))

        # 4) FDR 校正
        adj = bh_fdr(raw_p)
        for (c, m, diff, d, t, p), pa in zip(tests, adj):
            print(f"   {LBL[c]:<18}{m:>8.2f}{diff:>+9.2f}{d:>8.2f}{t:>8.2f}{p:>12.2e}"
                  f"{star(pa):>4}")

        # 2) 胜出率 vs 50%
        print(f"\n② 偏游戏义占比（注：50% 只是两个自撰候选串的中点，是仪器属性，"
              f"不是模型属性；二项检验仅用于说明'是否偏离该中点'）")
        print(f"   {'条件':<18}{'胜出数':>7}{'比例':>9}{'p':>12}{'':>4}")
        binom_ps = []
        for c in conds:
            vals = [v[c] for v in per.values() if c in v]
            k = sum(1 for v in vals if v > 0)
            p = binom_two_sided(k, len(vals))
            binom_ps.append(p)
            print(f"   {LBL[c]:<18}{k:>5}/{len(vals):<3}{k / len(vals):>9.1%}{p:>12.2e}{star(p):>4}")

        # 3) 关键对比
        # P31：cond6_glossary_explain（术语表给"解释"而不是"译法"）是本次最有价值的
        # 尺度发现，但早期 LBL 里没有它 → conds 过滤掉它 → 四尺度对比表里缺一行。
        # 术语表解释 vs 术语表译法 的差（负值 = 解释不如直接给译法）必须进同一张表、
        # 同一公共交集，才能跨尺度比。
        print(f"\n③ 关键对比（配对 t 检验）")
        pairs = [
            ("语境强度", "cond1_default", "cond2_gaming"),
            ("纯框架", "cond4_frame_everyday", "cond5_frame_gaming"),
            ("术语表增益", "cond2_gaming", "cond3_glossary"),
            ("术语表解释", "cond2_gaming", "cond6_glossary_explain"),
            ("译法−解释", "cond6_glossary_explain", "cond3_glossary"),
        ]
        key_ps = []
        print(f"   {'对比':<14}{'从':>9}{'到':>9}{'差':>9}{'95% CI':>20}{'d_z':>8}{'p':>11}{'':>4}")
        for nm, ca, cb in pairs:
            if ca not in conds or cb not in conds:
                continue
            sub = paired(ca, cb)
            a = [per[t][ca] for t in sub]
            b = [per[t][cb] for t in sub]
            diffs = [y - x for x, y in zip(a, b)]
            t, df, p = paired_t(b, a)
            d = cohens_d(b, a)     # 这是 d_z（配对差值 sd），不再与其他 d 比大小
            lo, hi = bootstrap_ci(diffs)
            key_ps.append(p)
            print(f"   {nm:<14}{st.mean(a):>9.2f}{st.mean(b):>9.2f}"
                  f"{st.mean(diffs):>+9.2f}   [{lo:+.2f}, {hi:+.2f}]{d:>8.2f}{p:>11.2e}{star(p):>4}")

        key_adj = bh_fdr(key_ps) if key_ps else []
        print("   FDR 校正后：", ", ".join(
            f"{nm}={pa:.4f}{star(pa)}" for (nm, _, _), pa in zip(pairs, key_adj)))

        # 语义漂移类型分组：样本量提醒
        print(f"\n④ 按语义漂移类型分组的样本量（提醒：够不够做结论）")
        by_type: dict[str, list[float]] = {}
        for t, v in per.items():
            stype = next(r["shift_type"] for r in rows if r["term"] == t)
            by_type.setdefault(stype, []).append(v["cond5_frame_gaming"])
        for k, v in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
            flag = "样本太小，只能当线索" if len(v) < 15 else "可做初步结论"
            print(f"   {k:<24} n={len(v):<3} 均值={st.mean(v):>+7.2f}   {flag}")

    print(f"\n{'=' * 78}")
    print("显著性标记：* p<0.05  ** p<0.01  *** p<0.001（均以 FDR 校正后的 p 为准）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
