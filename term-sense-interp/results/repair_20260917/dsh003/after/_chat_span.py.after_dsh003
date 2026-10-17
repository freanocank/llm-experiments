# -*- coding: utf-8 -*-
"""chat 模板偏移的唯一定位 —— **全项目唯一实现**（`02_extract_instruct*.py` 共用）。

## 为什么需要它

`_terms_util.find_term_span` 只在 **prompt 文本自己的 token 坐标** 上定位术语
（它吃文本、自己分词）。真正喂给模型的是 chat 模板渲染后的序列：

    <|im_start|>system\\n…<|im_end|>\\n<|im_start|>user\\n<prompt><|im_end|>\\n<|im_start|>assistant\\n

内容前面多了一段前缀（Qwen2.5-0.5B-Instruct 实测 24 个 token）。所以文本坐标
必须整体平移，`margin_term` 才读在术语上。

历史 bug：`02_extract_instruct*.py` 里的 `chat_prefix_len()` 找不到 inner token
子序列时 **`return 0`**，等于假设"没有前缀"。偏移少 24，术语位读数落在别的
token 上，而且 **不报错、不标记**（P33 同类：读数落点错位，静默）。验收因此不通过。

## 现在的判据（fail closed，不猜偏移）

1. 把完整 prompt 文本重新分词成 `inner_ids`（`add_special_tokens=False`，
   与模板内部一致）；
2. 要求完整 `inner_ids` 在 chat ids 里 **有且仅有一处连续匹配**
   （0 处 = 找不到，>1 处 = 不唯一，两者都不可验证）；
3. 通过后把文本 span 平移 offset，并要求 `0 <= start <= end < len(chat_ids)`；
4. （可选）二次校验：平移后的 token 片段解码后仍以术语表层形式开头，
   防止 `span0` 来自另一段文本或另一次分词。

任何一步不满足都 **不得假设偏移 0**：
- `resolve_chat_span()` 抛 `ChatSpanError`（strict，直接中止）；
- `resolve_chat_span_or_missing()` 把错误转成 `status != "ok"` 的结果，
  调用方据此把 `term_start/term_end/margin_term` 标成缺失并记录 `reason`。

纯 Python：不 import torch / transformers，只要求 tokenizer 支持
`tok(text, add_special_tokens=False)["input_ids"]`，以及（用二次校验时）
`tok.decode(ids)`。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

# 定位结果的状态码。只有 STATUS_OK 允许写出 term_start/term_end/margin_term。
STATUS_OK = "ok"
STATUS_TERM_NOT_FOUND = "term_not_found"        # find_term_span 在文本里没找到术语
STATUS_EMPTY_INNER = "empty_inner"              # 文本分词为空，无从验证
STATUS_NO_MATCH = "no_match"                    # inner token 序列在 chat 序列里一次都没有
STATUS_MULTIPLE_MATCHES = "multiple_matches"    # 出现多次，不能确定该用哪一处
STATUS_SPAN_OUT_OF_RANGE = "span_out_of_range"  # 平移后越界
STATUS_EXPECT_MISMATCH = "expect_mismatch"      # 平移后解码与术语表层形式不符

STATUSES = (STATUS_OK, STATUS_TERM_NOT_FOUND, STATUS_EMPTY_INNER, STATUS_NO_MATCH,
            STATUS_MULTIPLE_MATCHES, STATUS_SPAN_OUT_OF_RANGE, STATUS_EXPECT_MISMATCH)


class ChatSpanError(RuntimeError):
    """chat 序列里无法唯一验证 inner token 序列（或平移后越界/与术语不符）。

    `status` 给调用方分类；`match_count` / `matches` 是失败时的诊断信息。
    """

    def __init__(self, message: str, *, status: str,
                 match_count: int = 0, matches: Sequence[int] = ()) -> None:
        super().__init__(message)
        self.status = status
        self.match_count = match_count
        self.matches = tuple(matches)


@dataclass(frozen=True)
class ChatSpan:
    """术语位定位结果。

    `ok` 为真时 `span` 是 chat 序列下标 `(start, end)`、`offset` 是 chat 前缀长度；
    否则 `span=None`、`offset=None`，调用方 **必须** 把术语位读数标成缺失，
    并把 `status` / `reason` 写进产物（不得退回偏移 0）。
    """

    span: tuple[int, int] | None
    status: str
    reason: str = ""
    offset: int | None = None
    match_count: int = 0
    matches: tuple[int, ...] = ()

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK and self.span is not None


def _occurrences(haystack: Sequence[int], needle: Sequence[int]) -> tuple[int, ...]:
    """needle 在 haystack 里所有连续匹配的起始位置。"""
    h = [int(x) for x in haystack]
    n = [int(x) for x in needle]
    m, total = len(n), len(h)
    if m == 0 or m > total:
        return ()
    return tuple(i for i in range(total - m + 1) if h[i:i + m] == n)


def find_unique_offset(inner_ids: Sequence[int], chat_ids: Sequence[int]) -> int:
    """返回 `inner_ids` 在 `chat_ids` 中 **唯一** 出现的位置。

    0 处或多处都抛 `ChatSpanError`：这是 fail-closed 的核心——
    宁可报错，也不假设偏移 0 / 也不取"第一次出现"碰运气。
    """
    offset, _matches = _unique_offset_or_raise(inner_ids, chat_ids)
    return offset


def _unique_offset_or_raise(inner_ids: Sequence[int],
                            chat_ids: Sequence[int]) -> tuple[int, tuple[int, ...]]:
    inner = [int(x) for x in inner_ids]
    chat = [int(x) for x in chat_ids]
    if not inner:
        raise ChatSpanError("inner token 序列为空，无法验证偏移；拒绝假设偏移 0。",
                            status=STATUS_EMPTY_INNER)
    matches = _occurrences(chat, inner)
    if not matches:
        raise ChatSpanError(
            f"inner token 序列（{len(inner)} 个 token）在 chat 序列"
            f"（{len(chat)} 个 token）里一次都没有出现，无法定位；拒绝假设偏移 0。",
            status=STATUS_NO_MATCH, match_count=0, matches=())
    if len(matches) > 1:
        head = list(matches[:5])
        more = "" if len(matches) <= 5 else f" 等 {len(matches)} 处"
        raise ChatSpanError(
            f"inner token 序列（{len(inner)} 个 token）在 chat 序列里出现 {len(matches)} 次"
            f"（位置 {head}{more}），不能唯一确定偏移；拒绝取第一次匹配。",
            status=STATUS_MULTIPLE_MATCHES, match_count=len(matches), matches=matches)
    return matches[0], matches


def shift_span(span: tuple[int, int] | None, offset: int,
               chat_len: int) -> tuple[int, int]:
    """把文本坐标 span 平移 offset，并校验落在 `[0, chat_len)` 内。"""
    if span is None:
        raise ChatSpanError("文本 span 缺失，无法平移。", status=STATUS_TERM_NOT_FOUND)
    start, end = int(span[0]) + int(offset), int(span[1]) + int(offset)
    if not (0 <= start <= end < chat_len):
        raise ChatSpanError(
            f"平移后 span=({start},{end})（offset={offset}，chat 长度={chat_len}）越界，"
            f"拒绝写出越界读数。", status=STATUS_SPAN_OUT_OF_RANGE)
    return (start, end)


def _encode(tok, text: str) -> list[int]:
    return [int(x) for x in tok(text, add_special_tokens=False)["input_ids"]]


def resolve_chat_span(tok, inner_text: str, chat_ids: Sequence[int],
                      span0: tuple[int, int] | None, *,
                      expect_forms: Iterable[str] | None = None) -> ChatSpan:
    """strict 版：任何不可验证的情况都抛 `ChatSpanError`。

    `span0` 是 `_terms_util.find_term_span` 在 prompt 文本上的 `(首, 末)` token 位置；
    为 `None` 时返回 `STATUS_TERM_NOT_FOUND`（文本里本来就没找到，不是本模块的偏移问题）。
    """
    if span0 is None:
        return ChatSpan(span=None, status=STATUS_TERM_NOT_FOUND,
                        reason="find_term_span 在 prompt 文本里没有定位到术语。")

    chat = [int(x) for x in chat_ids]
    inner_ids = _encode(tok, inner_text)
    offset, matches = _unique_offset_or_raise(inner_ids, chat)
    span = shift_span(span0, offset, len(chat))

    if expect_forms is not None:
        forms = tuple(str(f).strip().lower() for f in expect_forms if str(f).strip())
        if forms:
            decoded = tok.decode(chat[span[0]:span[1] + 1]).strip().lower()
            if not any(decoded.startswith(form) for form in forms):
                raise ChatSpanError(
                    f"平移后 span={span} 解码为 {decoded!r}，不以术语表层形式 "
                    f"{list(forms[:3])} 开头；span0 可能来自另一段文本或另一次分词。",
                    status=STATUS_EXPECT_MISMATCH,
                    match_count=len(matches), matches=matches)

    return ChatSpan(span=span, status=STATUS_OK, offset=offset,
                    match_count=len(matches), matches=matches)


def resolve_chat_span_or_missing(tok, inner_text: str, chat_ids: Sequence[int],
                                 span0: tuple[int, int] | None, *,
                                 expect_forms: Iterable[str] | None = None) -> ChatSpan:
    """非 strict 版：把 `ChatSpanError` 转成 `status != "ok"` 的结果。

    调用方必须把 `status` / `reason` 写进产物，并把术语位读数标成缺失；
    这不是"静默跳过"，原因会随行保存。
    """
    try:
        return resolve_chat_span(tok, inner_text, chat_ids, span0, expect_forms=expect_forms)
    except ChatSpanError as exc:
        return ChatSpan(span=None, status=exc.status, reason=str(exc),
                        offset=None, match_count=exc.match_count, matches=exc.matches)
