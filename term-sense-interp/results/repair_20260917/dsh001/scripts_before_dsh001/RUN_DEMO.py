#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""一键体验：把整个实验从零走到结论，每一步都停下来给你看。

跑法：
    cd ~/Desktop/term-sense-interp
    .venv/bin/python scripts/RUN_DEMO.py              # 交互式，每步按回车继续
    .venv/bin/python scripts/RUN_DEMO.py --fast       # 不等回车，一口气跑完
    .venv/bin/python scripts/RUN_DEMO.py --device mps # 用 GPU（默认 cpu，最稳）
    .venv/bin/python scripts/RUN_DEMO.py --term farm  # 换一个术语，默认 snowball

八个步骤：
    0. 检查环境（模型在不在、依赖全不全）
    1. 认识模型：层在哪
    2. 看数据和 prompt：输入是什么
    3. 跑一次前向：输出是什么
    4. 算义项边际：怎么把概率变成一个数
    5. logit lens：逐层读模型"想到什么"
    6. activation patching：动手改内部，看因果
    7. 看汇总结果：48 个术语 × 6 条件
    8. 收尾：产物清单 + 怎么继续
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402

FAST = False


# ---------------------------------------------------------------- 输出小工具
def banner(step: str, title: str) -> None:
    print(f"\n\n{'█' * 74}")
    print(f"█  第 {step} 步 · {title}")
    print(f"{'█' * 74}")


def say(*args) -> None:
    print(*args, flush=True)


def pause(msg: str = "  ⏎ 按回车继续…") -> None:
    if FAST:
        print("  （--fast：跳过等待）")
        return
    try:
        input(msg)
    except (EOFError, KeyboardInterrupt):
        print("\n（退出）")
        raise SystemExit(0)


def check(label: str, ok: bool, extra: str = "") -> None:
    mark = "✅" if ok else "❌"
    say(f"  {mark} {label}{('  ' + extra) if extra else ''}")


# ---------------------------------------------------------------- 主流程
def main() -> int:
    global FAST
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true", help="不等待回车")
    ap.add_argument("--term", default="snowball")
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--device", default="cpu", choices=["cpu", "mps", "auto"])
    ap.add_argument("--tag", default="qwen2.5-1.5b-v3", help="读哪一轮的汇总结果")
    ap.add_argument("--limit-patch", type=int, default=6, help="patching 演示用几个术语")
    args = ap.parse_args()
    FAST = args.fast

    t_start = time.time()
    say("=" * 74)
    say("  多义游戏术语的义项机制 · 一键体验")
    say("  目标：搞清楚模型翻错一个游戏术语时，是「不知道」还是「知道但没调用」")
    say("=" * 74)

    # ---------------------------------------------------------- 第 0 步
    banner("0", "检查环境")
    ds_file = ROOT / "data" / "processed" / "dataset.jsonl"
    check("数据集存在", ds_file.exists(), str(ds_file.relative_to(ROOT)))
    if not ds_file.exists():
        say("\n  数据集不存在，先跑：.venv/bin/python scripts/01_build_dataset.py")
        return 1
    ds = [json.loads(l) for l in ds_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    check("实验单元数", len(ds) >= 288, f"{len(ds)} 条（= 48 术语 × 6 条件）")
    agg_file = ROOT / "results" / "baseline" / f"{args.tag}_onsetsummary.json"
    check("已有汇总结果可读", agg_file.exists(), args.tag)

    dev = args.device
    if dev == "auto":
        dev = "mps" if torch.backends.mps.is_available() else "cpu"
    say(f"\n  运行设备: {dev}（cpu 最稳；mps 更快）")
    say(f"  演示术语: {args.term}")
    pause()

    # ---------------------------------------------------------- 第 1 步
    banner("1", "认识模型：所谓『层』是什么")
    say("  一个 transformer 模型就是一摞一模一样的积木，每块叫一个 block（层）。")
    say("  每块积木都会把它的输出写回一条贯穿全身的向量——叫『残差流』。")
    say("  我们要读、要改的就是这条残差流。")
    say("")
    say("  正在加载模型（第一次会慢，之后有缓存）…")
    from transformer_lens import HookedTransformer
    from _lens import make_lens
    from _terms_util import find_term_index

    model = HookedTransformer.from_pretrained(
        args.model, device=dev, dtype=torch.float32,
        fold_ln=True, center_unembed=False, center_writing_weights=False,
        default_prepend_bos=False,
    )
    model.eval()
    tok = model.tokenizer
    n_layers = model.cfg.n_layers
    lens = make_lens(model)

    say(f"\n  {args.model}")
    say(f"    层数 n_layers = {n_layers}    ← 编号 0 到 {n_layers - 1}")
    say(f"    宽度 d_model  = {model.cfg.d_model}")
    say(f"    词表 d_vocab  = {model.cfg.d_vocab}")
    say(f"    注意力头      = {model.cfg.n_heads} 个/层")
    say("\n  每一层暴露一个『接口』（hook 点），名字长这样:")
    for l in (0, 1, n_layers - 1):
        say(f"    blocks.{l}.hook_resid_post      ← 第 {l} 层写回残差流之后的那一刻")
    say("\n  读 = 用 run_with_cache 把这些接口的输出抓下来")
    say("  改 = 用 add_hook 在这些接口上替换掉其中的数值")
    say("  这两件事就是整个可解释性实验的全部操作。")

    # 自校验
    say("\n  先做一次正确性自校验（很重要，读数对不对全靠它）:")
    probe = ds[0]["prompt"]
    p_ids = model.to_tokens(probe)
    model.reset_hooks()
    with torch.no_grad():
        true_logits, cache = model.run_with_cache(
            p_ids, names_filter=lambda n: n == f"blocks.{n_layers - 1}.hook_resid_post")
    model.reset_hooks()
    recon = lens(cache[f"blocks.{n_layers - 1}.hook_resid_post"][0, -1])
    err = (recon - true_logits[0, -1].float()).abs().max().item()
    check("末层 logit lens 能还原模型自身输出", err < 1e-2, f"max|Δ| = {err:.2e}")
    if err >= 1e-2:
        say("  自校验没过，后面的读数不要信，先修 _lens.py")
        return 1
    pause()

    # ---------------------------------------------------------- 第 2 步
    banner("2", "看数据和 prompt：输入到底是什么")
    by_key = {(d["term"], d["condition"]): d for d in ds}
    rec = by_key[(args.term, "cond2_gaming")]
    say(f"  数据集: data/processed/dataset.jsonl（每行一个实验单元）")
    say(f"  这次用术语 = {args.term!r}，条件 = cond2_gaming（游戏语境句）")
    say(f"\n  真正喂给模型的东西就是**一个字符串**。它的结尾长这样：")
    say("  " + "-" * 68)
    for ln in rec["prompt"].split("\n")[-3:]:
        say(f"    {ln}")
    say("  " + "-" * 68)
    say("\n  为什么结尾必须是这个术语？因为我们要读的是『下一个 token』的概率，")
    say("  术语在最后一位，下一个 token 才是译文。这是之前踩过的坑：")
    say("  如果 prompt 以句子结尾，模型下一位就是在续写那句话，跟在翻译术语无关。")

    strs = model.to_str_tokens(rec["prompt"])
    say(f"\n  模型把它切成 {len(strs)} 个 token，最后 8 个是:")
    say("    " + " | ".join(repr(s) for s in strs[-8:]))
    say("\n  两个候选译文（我们自己指定的参照）:")
    say(f"    日常义: {rec['cand_everyday']!r}")
    say(f"    游戏义: {rec['cand_gaming']!r}")
    pause()

    # ---------------------------------------------------------- 第 3 + 4 步
    banner("3-4", "跑一次前向，把概率变成『义项边际』")
    id_len = len(model.to_tokens(rec["prompt"])[0])
    first_lp: dict[str, float] = {}
    for role, cand in (("everyday", rec["cand_everyday"]), ("gaming", rec["cand_gaming"])):
        full = rec["prompt"] + " " + cand
        c_ids = tok(cand, add_special_tokens=False)["input_ids"]
        with torch.no_grad():
            lg = model(full, return_type="logits")
        lp = torch.log_softmax(lg[0, id_len - 1].float(), dim=-1)[c_ids[0]].item()
        first_lp[role] = lp
        say(f"  {role:<9} 首 token = {tok.decode([c_ids[0]])!r:<6}  log-prob = {lp:+.4f}")
    raw = first_lp["gaming"] - first_lp["everyday"]
    say(f"\n  原始差（游戏义 − 日常义）= {raw:+.4f}")

    neut_file = ROOT / "results" / "baseline" / f"{args.tag}_neutral.json"
    margin = None
    if neut_file.exists():
        neut = json.loads(neut_file.read_text(encoding="utf-8"))[args.term]
        margin = (first_lp["gaming"] - neut["g_first"]) - (first_lp["everyday"] - neut["e_first"])
        say(f"  裸词基线: 日常 {neut['e_first']:+.4f} / 游戏 {neut['g_first']:+.4f}")
        say(f"\n  校正后义项边际 margin = {margin:+.4f}")
        say("  为什么要减基线：『滚雪球式扩大优势』这种说法在中文里天生就比『雪球』罕见，")
        say("  不减掉的话，负数里混的是词频，不是模型的偏好。")
    say(f"\n  正负号约定：margin > 0 → 偏游戏义；< 0 → 偏日常义；≈ 0 → 拿不定主意")
    if margin is not None:
        verdict = "偏游戏义" if margin > 0.2 else ("偏日常义" if margin < -0.2 else "拿不定主意")
        say(f"  这一条（{args.term} + 游戏语境句）→ **{verdict}**")
    pause()

    # ---------------------------------------------------------- 第 5 步
    banner("5", "logit lens：逐层读模型『每一刻想到什么』")
    say("  做法：把第 L 层的残差流提前用最后一层的归一化+输出投影解码一次，")
    say("  就得到『如果现在就让模型说话，它会说什么』。")
    e0 = tok(rec["cand_everyday"], add_special_tokens=False)["input_ids"][0]
    g0 = tok(rec["cand_gaming"], add_special_tokens=False)["input_ids"][0]
    want = {f"blocks.{l}.hook_resid_post" for l in range(n_layers)}
    model.reset_hooks()
    with torch.no_grad():
        _, cache = model.run_with_cache(model.to_tokens(rec["prompt"]), names_filter=lambda n: n in want)
    model.reset_hooks()
    say(f"\n  {'层':>4}  {'日常义首字':>10}  {'游戏义首字':>10}  {'差':>8}   示意")
    curve = []
    for l in range(n_layers):
        ll = lens(cache[f"blocks.{l}.hook_resid_post"][0, -1])
        d = (ll[g0] - ll[e0]).item()
        curve.append(d)
        if l % 4 == 0 or l == n_layers - 1:
            bar = ("█" * min(20, int(abs(d) * 2))).rjust(20)
            side = "游戏" if d > 0 else "日常"
            say(f"  {l:>4}  {ll[e0].item():>10.2f}  {ll[g0].item():>10.2f}  {d:>8.2f}   "
                f"{bar} {side}")
    say("\n  读法：这条曲线说明模型的倾向在层与层之间怎么变。")
    say(f"  最后一层（{n_layers - 1}）的值就是它最终的选择。")
    say("  如果中间某一层明显偏向游戏义、最后又掉回日常义，那就是")
    say("  『知道但没调用』的候选证据——但注意，这只是相关，不是因果。")
    pause()

    # ---------------------------------------------------------- 第 6 步
    banner("6", "activation patching：动手改内部，看因果")
    say("  光看曲线只能说『相关』。要证明因果，得**动手把游戏句的内部激活移植进日常句**。")
    say("  同时必须做对照：移植一个随机向量、移植另一个术语的激活。")
    say("  只有当『真移植』明显强于这两个对照时，才能说这是因果效应。\n")
    say(f"  {'术语':<10} {'层':>4}  {'真移植':>9}  {'随机对照':>10}  {'结论':>10}")
    say("  " + "-" * 58)

    terms_demo = [d["term"] for d in ds if d["condition"] == "cond2_gaming"][: args.limit_patch]
    patch_layers = [8, 16, 24]
    gen = torch.Generator().manual_seed(0)
    summary = {"real": [], "rand": []}
    for term in terms_demo:
        rg = by_key[(term, "cond2_gaming")]
        re_ = by_key[(term, "cond1_default")]
        pg, pe = rg["prompt"], re_["prompt"]
        pos_g = find_term_index(model, pg, term)
        pos_e = find_term_index(model, pe, term)
        if pos_g is None or pos_e is None:
            continue
        e_id = tok(re_["cand_everyday"], add_special_tokens=False)["input_ids"][0]
        g_id = tok(re_["cand_gaming"], add_special_tokens=False)["input_ids"][0]
        if e_id == g_id:
            continue
        e_len = len(model.to_tokens(pe)[0])
        want2 = {f"blocks.{L}.hook_resid_post" for L in patch_layers}
        model.reset_hooks()
        with torch.no_grad():
            _, cg = model.run_with_cache(pg, names_filter=lambda n: n in want2)
            _, ce = model.run_with_cache(pe, names_filter=lambda n: n in want2)
        model.reset_hooks()
        base = (lens(ce[f"blocks.{patch_layers[-1]}.hook_resid_post"][0, -1])[g_id]
                - lens(ce[f"blocks.{patch_layers[-1]}.hook_resid_post"][0, -1])[e_id]).item()

        for L in patch_layers:
            src_vec = cg[f"blocks.{L}.hook_resid_post"][0, pos_g]
            # 同范数的随机向量：在 CPU 上按固定种子生成再搬过去
            # （MPS 的 torch.Generator 不支持 mps 设备类型，直接传 CPU generator 会报错）
            _r = torch.randn(src_vec.shape, generator=gen, dtype=torch.float32).to(src_vec.device)
            rnd_vec = (_r / _r.norm() * src_vec.float().norm()).to(src_vec.dtype)
            shifts = {}
            for name, vec in (("real", src_vec), ("rand", rnd_vec)):
                cap = {}

                def hook(resid, hook, vec=vec, pos=pos_e):
                    r = resid.clone()
                    r[0, pos] = vec.to(r.dtype)
                    cap["out"] = r
                    return r

                model.reset_hooks()
                model.add_hook(f"blocks.{L}.hook_resid_post", hook)
                with torch.no_grad():
                    model(pe, return_type="logits")
                model.reset_hooks()
                ll = lens(cap["out"][0, -1])
                shifts[name] = (ll[g_id] - ll[e_id]).item() - base
                summary[name].append(shifts[name])
            concl = "真效应✓" if shifts["real"] > shifts["rand"] + 0.2 else "分不开"
            say(f"  {term:<10} {L:>4}  {shifts['real']:>+9.2f}  {shifts['rand']:>+10.2f}  {concl:>10}")

    if summary["real"]:
        import statistics as st
        mr, mg = st.mean(summary["real"]), st.mean(summary["rand"])
        say("  " + "-" * 58)
        say(f"  平均: 真移植 {mr:+.2f} nats，随机对照 {mg:+.2f} nats → 差 {mr - mg:+.2f}")
        if mr - mg > 0.2:
            say("  ✅ 真移植明显强于随机对照：说明搬过去的是『义项信息』，不是随便动一下。")
        else:
            say("  ⚠️ 两者分不开：当前设置下还不能下因果结论（1.5B 本来就弱）。")
    pause()

    # ---------------------------------------------------------- 第 7 步
    banner("7", "看全景：48 个术语 × 6 个条件的汇总")
    if agg_file.exists():
        agg = json.loads(agg_file.read_text(encoding="utf-8"))
        label = {
            "cond0_noctx": "无语境（裸词）", "cond1_default": "日常语境句",
            "cond2_gaming": "游戏语境句", "cond3_glossary": "游戏句+术语表",
            "cond4_frame_everyday": "歧义句+日常框架", "cond5_frame_gaming": "歧义句+游戏框架",
        }
        say(f"  {'条件':<20}{'均值':>9}{'游戏义胜出率':>14}")
        say("  " + "-" * 45)
        for c, lab in label.items():
            s = agg["by_condition"].get(c)
            if s and s.get("n"):
                say(f"  {lab:<20}{s['mean']:>+9.2f}{s['share_gaming']:>14.1%}")
        say("\n  关键对比:")
        for name, d in agg.get("contrasts", {}).items():
            if "delta" in d:
                say(f"    {name:<22} {d['delta']:+.2f} nats")
            elif "n_positive" in d:
                say(f"    {name:<22} {d['n_positive']}/{d['n']} 个术语方向一致"
                    f"（均值 {d['mean_delta']:+.2f}）")
        say("\n  经验法则：<0.2 nats 当噪声，0.2~0.5 需更多证据，>0.5 才算实打实。")
    else:
        say("  还没跑过 03/05 分析脚本，跳过这一节。")
    pause()

    # ---------------------------------------------------------- 第 8 步
    banner("8", "收尾：产物在哪，怎么继续")
    say("  这次体验涉及的文件:")
    for p, desc in (
        ("scripts/terms.py", "48 个术语 + 手写语境句（要改数据改这里）"),
        ("scripts/prompts.py", "6 种条件的 prompt 模板"),
        ("scripts/01_build_dataset.py", "生成数据集（秒级，不需要模型）"),
        ("scripts/02_extract.py", "跑模型：义项边际 + 逐层 logit lens"),
        ("scripts/02b_neutral.py", "补裸词基线，用于校正词频"),
        ("scripts/05_onset_analysis.py", "最终口径的汇总分析"),
        ("scripts/04_patch.py", "因果干预（含两个对照）"),
        ("scripts/demo_layers.py", "单条数据的详细打印（本脚本的精简版）"),
    ):
        say(f"    {p:<34} {desc}")
    say(f"\n  总耗时 {time.time() - t_start:.0f} 秒。")
    say("\n  想自己往下推，按这个顺序:")
    say("    1) .venv/bin/python scripts/01_build_dataset.py      改完词表先重建数据")
    say("    2) .venv/bin/python scripts/02_extract.py --limit 8   小规模验证")
    say("    3) .venv/bin/python scripts/02_extract.py --tag 我的轮次   全量")
    say("    4) .venv/bin/python scripts/02b_neutral.py --tag 我的轮次")
    say("    5) .venv/bin/python scripts/05_onset_analysis.py --tag 我的轮次")
    say("\n  再往上（真正的研究结论）还差: 中后层 patching 出干净结果、7B 跨尺度复现。")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\n\n（被中断）")
        raise SystemExit(130)
