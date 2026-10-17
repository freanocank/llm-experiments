# -*- coding: utf-8 -*-
"""构造实验用 prompt。所有条件共用同一套模板，只改「语境句」和「是否有术语表」，
以保证条件之间的差异是单变量的。

四种条件：
    cond0_noctx       无语境：只给英文词，看模型的默认义项（= 训练语料里的先验）
    cond1_default     默认框架 + 日常句：语境与默认义项一致（低冲突）
    cond2_gaming      默认框架 + 游戏句：语境与默认义项冲突（关键条件）
    cond3_glossary    默认框架 + 游戏句 + 术语表：知识冲突，语境与外部知识同时指向游戏义

设计说明（改模板前请读）：
- few-shot 示例全部是无歧义日常句（见 terms.FEWSHOT_TERMS），不含任何游戏词，
  避免示例本身把模型往某个义项上推。
- ⚠️ 中文译文**不要**加前导空格。曾经的注释说"加空格保证答案起点在 token 边界之后"，
  实测恰好相反：Qwen 的 BPE 遇到 " 中文" 会把首字切成 2~3 个 UTF-8 字节碎片
  （" 水壶在..." → [' �','�','�','壶',...]），而 "中文" 是干净的 ['水','壶',...]。
  这会让模型忠实模仿"字节碎片"的模式，污染全部条件（审查 问题合集 4 的 B1）。
- 不在 prompt 里出现 "game" / "游戏" 这类词（cond3 的术语表除外，
  因为那正是该条件要操纵的变量）。
"""

from __future__ import annotations

from typing import Iterable

from terms import FEWSHOT_TERMS, TERMS

INSTRUCTION = "把最后给出的那个词翻译成中文，只输出译文，不要解释。"
# 匹配框架用的前缀：两句话都真实存在，唯一差别是"在什么场景下说的"
# 注意：不要用 game/gamer 这类词——"played her ace" 里的 ace 会被子串匹配误判成泄漏。
# 判定泄漏用词边界，见 scripts/prompts.py 的 LEAK_RE。
# 注意：不要用 game/gamer 这类词——"played her ace" 里的 ace 会被子串匹配误判成泄漏。
FRAME_EVERYDAY = "下面是一句日常对话。"
FRAME_GAMING = "下面是一句游戏里的台词。"
# 注意：等号后**不要加空格**。空格 + 中文会被 BPE 切成字节碎片
# （" = 玩家形象" → [' =',' �','�','�','家','形象']，碎片 3 个）
# 分隔符用换行：空格或等号紧跟中文都会让 BPE 把首字切成字节碎片
# （"life=命数" → ['�','�数']；换行版干净）
GLOSSARY_LINE = "术语表：{term}\n{zh}"
# 答案引出语：拼在术语之后，保证模型下一位输出的是中文译文
# 引出语用**换行**隔开（不能用空格！"中文" 紧跟拉丁词会被切成字节碎片）
ANSWER_CUE = "\n翻译成中文是："


def _fewshot_block() -> str:
    """few-shot：**必须与真实任务同格式**（翻词，不是翻整句）。

    ⚠️ 这是本项目最严重的一处任务泄漏。
    早期示例是「英文句 → 整句中文译文」，模型学到的是"把读到的英文句子翻成中文"，
    于是在真实 prompt 下它去翻**句子主语**（Nobody→没有人、He→他），
    而不是翻我们指定的那个术语——实测未命中的 772 条里 33% 是句子主语的中文。

    现在示例统一为「英文句 → 术语 → 翻译成中文是： → 该术语的中文」，
    任务边界由示例本身界定，不再依赖那句说明。
    """
    # 示例与真实 prompt **完全同构**：都有「上下文句 → 术语 → 答案引出语 → 答案」。
    # 关键在于示例末尾不带换行——"是：<answer>" 才是序列的结束形态，
    # 模型才会在真实 prompt 的"是："之后继续吐答案
    # （早期写成"是：\n<answer>"，模型把"是："当结束符，该位置 top-1 变成 <|endoftext|>）。
    lines = []
    for en, term, zh in FEWSHOT_TERMS:
        lines.append(f"{en}\n{term}\n{ANSWER_CUE.strip()}{zh}")
    return "\n".join(lines)


def build_prompt_with_context(
    term: str,
    context: str,
    *,
    frame: str | None = None,
    fewshot: bool = True,
) -> str:
    """cond4 / cond5 用：框架句 + 上下文句 + 术语 + 答案引出语。

    直接转发到 build_prompt，保证六个条件的结构完全一致
    （早期这里是独立实现，导致 cond4/cond5 漏掉了答案引出语）。
    """
    return build_prompt(context, fewshot=fewshot, frame=frame, term=term)


def build_prompt(
    sentence: str,
    *,
    glossary: str | None = None,
    fewshot: bool = True,
    frame: str | None = None,
    term: str | None = None,
) -> str:
    """拼出完整 prompt。

    **统一约定（2026-09 修复）：所有条件都以「术语单独一行」结尾。**
    原因是：读数要取"模型刚读完这个术语、准备输出译文"那一刻的下一个 token。
    如果以整句英文结尾，模型下一位是在续写英文句子，读数位就不是答案位
    （实测：cond1/2/3 那种结构下，末层 top-1 只有 5~7% 是中文，
     而术语结尾的结构是 52~70%）。

    `term` 不为空时会追加为最后一行；为空时退回旧行为（仅用于兼容旧调用）。
    """
    parts: list[str] = []
    if fewshot:
        # few-shot 之后给一句显式说明：让模型知道"最后那一行是要翻的词"，
        # 否则它会继续用英文写下去（实测 decode_top1 变成 'The'/' ag'）
        parts.append(INSTRUCTION)
        parts.append(_fewshot_block())
        # 这句只是兜底；真正的任务界定靠示例的格式
    if frame:
        parts.append(frame)
    if glossary:
        parts.append(GLOSSARY_LINE.format(term=glossary[0], zh=glossary[1]))
    parts.append(sentence)
    if term:
        parts.append(term)          # ← 术语单独一行，且在最末
    # 关键：术语后接一个显式的"译文引出语"，把答案位钉死在中文上。
    # 实测（1.5B）——同一个 prompt 只改结尾：
    #   术语行 + 换行        → 末位 top-1 是 'He' / 'The'（模型继续写英文）
    #   术语 + "的中文译文是：" → 末位 top-1 是 '农场' / '雪' / '倾斜'（正确的中文译文）
    # 这解决了"末位不一定是答案位"的老问题，也让单/多 sub-token 术语的读数语义一致。
    if term:
        return "\n".join(parts) + ANSWER_CUE
    return "\n".join(parts) + "\n"


def iter_conditions() -> Iterable[tuple[str, str, str | None]]:
    """(condition, sentence_template_key, glossary_role)

    sentence_template_key: 取 terms 里的哪一句
    glossary_role: None / 'gaming'
    """
    yield ("cond0_noctx", "bare", None)
    yield ("cond1_default", "sent_everyday", None)
    yield ("cond2_gaming", "sent_gaming", None)
    yield ("cond3_glossary", "sent_gaming", "gaming")
    # 匹配框架对照：同一句歧义句，只换框架句（语义域的唯一差别在框架上）
    yield ("cond4_frame_everyday", "sent_ambiguous", None)
    yield ("cond5_frame_gaming", "sent_ambiguous", None)
    # cond6: 术语表给"解释"而不是"译法"（交接文档实验 3）
    # ⚠️ 审查 X1：这个模板里**两个候选串都逐字出现**，无法区分"读懂"与"照抄"。
    # 保留只为对齐已跑完的产物；干净版本见下面的 cond7。
    yield ("cond6_glossary_explain", "sent_gaming", "explain")
    # cond7: 术语表给**不含任何候选串**的干净解释（回应审查问题合集 6 的 X1）。
    # 只有 explain_clean_zh 存在的术语参与（149/224，分层覆盖见 terms_clean.py）。
    yield ("cond7_glossary_clean", "sent_gaming", "explain_clean")


def build_records(*, fewshot: bool = True) -> list[dict]:
    records: list[dict] = []
    for t in sorted(TERMS, key=lambda x: x["term"]):  # 固定顺序，保证重建后行序一致
        for cond, key, gloss_role in iter_conditions():
            if key == "bare":
                # 无语境条件：只给裸词。sentence 传空串，术语由 term 参数追加，
                # 否则会拼出 "farm\nfarm" 两行（早期版本就是这个 bug）
                sentence = ""
            else:
                sentence = t[key]
            glossary = None
            if gloss_role == "gaming":
                glossary = (t["term"], t["gaming_zh"])
            elif gloss_role == "explain":
                glossary = (t["term"], t.get("explain_zh") or t["gaming_zh"])
            elif gloss_role == "explain_clean":
                # 没有干净解释的术语**跳过 cond7**，不要拿 explain_zh 顶替
                # （顶替就把 X1 的泄漏又带回来了）
                if not t.get("explain_clean_zh"):
                    continue
                glossary = (t["term"], t["explain_clean_zh"])
            if cond in ("cond4_frame_everyday", "cond5_frame_gaming"):
                frame = FRAME_EVERYDAY if cond == "cond4_frame_everyday" else FRAME_GAMING
                prompt = build_prompt_with_context(
                    t["term"], sentence, frame=frame, fewshot=fewshot
                )
            else:
                prompt = build_prompt(sentence, glossary=glossary, fewshot=fewshot,
                                  term=t["term"])
            records.append(
                dict(
                    term=t["term"],
                    condition=cond,
                    sentence=sentence,
                    prompt=prompt,
                    cand_everyday=t["everyday_zh"],
                    cand_gaming=t["gaming_zh"],
                    shift_type=t["shift_type"],
                    genre=t["genre"],
                    zh_first_char_distinct=t.get("zh_first_char_distinct", True),
                )
            )
    return records


if __name__ == "__main__":
    recs = build_records()
    print(f"records: {len(recs)}")
    print("--- cond2_gaming 示例 ---")
    demo = next(r for r in recs if r["term"] == "snowball" and r["condition"] == "cond2_gaming")
    print(demo["prompt"] + "?" )
    print("--- cond3_glossary 示例 ---")
    demo = next(r for r in recs if r["term"] == "snowball" and r["condition"] == "cond3_glossary")
    print(demo["prompt"] + "?")


# 语境句里不允许出现的"元话语"提示词（会把"读语境"偷换成"读关键词"）。
# 用词边界匹配：早期用子串匹配时，'ace' 会被 'played her ace' 里的 "ace" 误判，
# 甚至 'game' in '...' 之类的假阳性也出现过，务必保留 \b。
import re as _re

META_HINTS = ("game", "gaming", "gameplay", "esports", "gamer", "videogame")
META_RE = _re.compile(r"\b(" + "|".join(META_HINTS) + r")\b", _re.IGNORECASE)


def meta_hint_hits(text: str) -> list[str]:
    return sorted({m.group(0).lower() for m in META_RE.finditer(text)})


# 指令 = 把下面这段放进 chat template 的 user 消息里
# （正式 prompt 文本完全一致，只是**外面**包了 chat 模板——唯一变量是模型）
INSTRUCTION_ZH = "请把最后那个英文词翻译成中文。"


def build_prompt_instruct(sentence: str, *, glossary=None, frame=None, term: str) -> str:
    """chat 模型的翻词 prompt（交付文档的"实验 1"用）。

    ⚠️ **这是第二个变量**：与 base 相比，模型和提示词格式都变了。
    所以 instruct 与 base 只能比"模式"（效应方向、五类排序、命中率高低），
    **绝对数字不可相减**。

    为什么不能直接用 base 的补全式 prompt：实测 instruct 在该格式下只有
    70% 输出中文（其余在复述英文，如 'Ace'/'theatre'）。
    改成"示例写成 `<英文> 里的「<词>」译作<中文>` + 目标行 `「<词>」译作`"后，
    中文率升到 90%。
    """
    lines = ["把最后那个英文词翻译成中文。只输出这个词的中文，不要输出别的。", ""]
    for en, t, zh in FEWSHOT_TERMS[:4]:
        lines.append(f"{en} 里的「{t}」译作{zh}")
    lines.append("")
    if frame:
        lines.append(frame)
    if sentence:
        lines.append(sentence)
    # ⚠️ 早期版本收了 glossary 却**没用**，导致 cond3/cond6 与 cond2 数值完全相同
    # （术语表没进 prompt）。这里补上。
    if glossary:
        lines.append(f"术语表：{glossary[0]} = {glossary[1]}")
    lines.append(f"「{term}」译作")
    return "\n".join(lines)


def instruct_prompt_from_record(rec: dict) -> str:
    """Use only the frozen dataset record for all condition content."""
    glossary = None
    if rec["condition"] in ("cond3_glossary", "cond6_glossary_explain", "cond7_glossary_clean"):
        marker = "术语表：" + rec["term"] + "\n"
        if marker not in rec["prompt"]:
            raise ValueError("数据集缺少术语表内容，不能从当前 terms.py 猜测补齐。")
        text = rec["prompt"].split(marker, 1)[1].split("\n", 1)[0]
        if not text:
            raise ValueError("术语表内容为空")
        glossary = (rec["term"], text)
    frame = {"cond4_frame_everyday": FRAME_EVERYDAY,
             "cond5_frame_gaming": FRAME_GAMING}.get(rec["condition"])
    return build_prompt_instruct(rec.get("sentence", ""), glossary=glossary,
                                 frame=frame, term=rec["term"])
