# -*- coding: utf-8 -*-
"""DSH-003：chat 模板术语位定位的 fail-closed 回归测试。

被测对象：`scripts/_chat_span.py`，以及 `scripts/02_extract_instruct*.py` 的接线。
历史问题：两个 instruct 提取脚本各有一份 `chat_prefix_len()`，找不到 inner token
子序列时 **返回 0**（等于假设"chat 模板没有前缀"），于是术语位读数静默错位。
本文件覆盖：唯一匹配、开头合法零偏移、无匹配、重复匹配、span 越界，
外加空序列 / 术语找不到 / 二次校验不符，以及两条真实冻结输入的实际 span。

不需要 GPU、不加载模型权重：真实 tokenizer 用例只读本地 0.5B-Instruct 的
tokenizer 文件，目录不存在时自动跳过。
"""

import ast
import json
import sys
import unittest
from pathlib import Path

S = Path(__file__).resolve().parents[1] / "scripts"
ROOT = S.parent
sys.path.insert(0, str(S))

from _chat_span import (  # noqa: E402
    STATUS_EMPTY_INNER,
    STATUS_EXPECT_MISMATCH,
    STATUS_MULTIPLE_MATCHES,
    STATUS_NO_MATCH,
    STATUS_OK,
    STATUS_SPAN_OUT_OF_RANGE,
    STATUS_TERM_NOT_FOUND,
    ChatSpanError,
    find_unique_offset,
    resolve_chat_span,
    resolve_chat_span_or_missing,
    shift_span,
)
from _terms_util import find_term_span, surface_forms  # noqa: E402

from _readout import resolve_model_path

MODEL_05B_INSTRUCT = Path(resolve_model_path("Qwen2.5-0.5B-Instruct"))
DATASET = ROOT / "data" / "processed" / "dataset.jsonl"


class FakeTokenizer:
    """最小 tokenizer 接口：文本 → 预置 id 序列；decode 用 id→字符表。"""

    def __init__(self, table=None, vocab=None):
        self.table = dict(table or {})
        self.vocab = dict(vocab or {})

    def __call__(self, text, add_special_tokens=False):
        if text not in self.table:
            raise KeyError(f"FakeTokenizer 没有预置文本：{text!r}")
        return {"input_ids": list(self.table[text])}

    def decode(self, ids):
        return "".join(self.vocab.get(i, "") for i in ids)


def old_first_match_offset(inner_ids, chat_ids):
    """旧 `chat_prefix_len()` 的行为：取第一次匹配，找不到返回 0。只用于对比。"""
    for start in range(len(chat_ids) - len(inner_ids) + 1):
        if chat_ids[start:start + len(inner_ids)] == inner_ids:
            return start
    return 0


class UniqueMatchTests(unittest.TestCase):
    """1) 唯一匹配：偏移 = 匹配位置，span 正确平移。"""

    def test_unique_match_in_the_middle(self):
        inner = [11, 12, 13]
        chat = [1, 2] + inner + [3, 4]
        tok = FakeTokenizer({"PROMPT": inner}, {11: "a", 12: "c", 13: "e"})
        cs = resolve_chat_span(tok, "PROMPT", chat, (0, 2), expect_forms=("ace",))
        self.assertTrue(cs.ok)
        self.assertEqual(cs.status, STATUS_OK)
        self.assertEqual(cs.offset, 2)
        self.assertEqual(cs.span, (2, 4))
        self.assertEqual(cs.match_count, 1)
        self.assertEqual(find_unique_offset(inner, chat), 2)
        self.assertEqual(cs.reason, "")

    def test_unique_match_or_missing_gives_same_result(self):
        tok = FakeTokenizer({"P": [11, 12, 13]}, {11: "a", 12: "c", 13: "e"})
        strict = resolve_chat_span(tok, "P", [1, 11, 12, 13, 2], (0, 2), expect_forms=("ace",))
        lenient = resolve_chat_span_or_missing(tok, "P", [1, 11, 12, 13, 2], (0, 2),
                                               expect_forms=("ace",))
        self.assertEqual(strict, lenient)


class ZeroOffsetTests(unittest.TestCase):
    """2) 开头合法零偏移：offset=0 必须是验证出来的，不是猜的。"""

    def test_zero_offset_is_verified_not_assumed(self):
        inner = [11, 12, 13]
        chat = inner + [3, 4]
        tok = FakeTokenizer({"PROMPT": inner}, {11: "a", 12: "c", 13: "e"})
        cs = resolve_chat_span(tok, "PROMPT", chat, (0, 2), expect_forms=("ace",))
        self.assertTrue(cs.ok)
        self.assertEqual(cs.offset, 0)
        self.assertEqual(cs.span, (0, 2))
        self.assertEqual(cs.match_count, 1)   # 只有一处匹配才允许 offset=0


class NoMatchTests(unittest.TestCase):
    """3) 无匹配：必须 fail closed，不能返回 0。"""

    def test_no_match_marks_missing_with_reason(self):
        tok = FakeTokenizer({"PROMPT": [11, 12]}, {11: "a", 12: "c"})
        cs = resolve_chat_span_or_missing(tok, "PROMPT", [1, 2, 3, 4], (0, 1),
                                          expect_forms=("ac",))
        self.assertFalse(cs.ok)
        self.assertIsNone(cs.span)
        self.assertIsNone(cs.offset)
        self.assertEqual(cs.status, STATUS_NO_MATCH)
        self.assertIn("拒绝假设偏移 0", cs.reason)
        self.assertEqual(cs.match_count, 0)

    def test_no_match_strict_raises(self):
        tok = FakeTokenizer({"PROMPT": [11, 12]})
        with self.assertRaises(ChatSpanError) as ctx:
            resolve_chat_span(tok, "PROMPT", [1, 2, 3, 4], (0, 1))
        self.assertEqual(ctx.exception.status, STATUS_NO_MATCH)
        self.assertIn("一次都没有出现", str(ctx.exception))


class MultipleMatchTests(unittest.TestCase):
    """4) 重复匹配：不唯一，不能取第一次。"""

    def test_multiple_matches_are_rejected(self):
        inner = [11, 12]
        chat = inner + [7, 8] + inner
        tok = FakeTokenizer({"PROMPT": inner}, {11: "a", 12: "b"})
        cs = resolve_chat_span_or_missing(tok, "PROMPT", chat, (0, 1), expect_forms=("ab",))
        self.assertFalse(cs.ok)
        self.assertIsNone(cs.span)
        self.assertEqual(cs.status, STATUS_MULTIPLE_MATCHES)
        self.assertEqual(cs.match_count, 2)
        self.assertEqual(cs.matches, (0, 4))
        self.assertIn("出现 2 次", cs.reason)

    def test_multiple_matches_strict_raises_and_differs_from_old(self):
        inner, chat = [11, 12], [11, 12, 7, 11, 12]
        tok = FakeTokenizer({"PROMPT": inner}, {11: "a", 12: "b"})
        with self.assertRaises(ChatSpanError) as ctx:
            resolve_chat_span(tok, "PROMPT", chat, (0, 1))
        self.assertEqual(ctx.exception.status, STATUS_MULTIPLE_MATCHES)
        # 旧实现会静默取 0（第一次匹配）；新实现拒绝，两者不能相混。
        self.assertEqual(old_first_match_offset(inner, chat), 0)
        self.assertEqual(ctx.exception.matches, (0, 3))


class SpanRangeTests(unittest.TestCase):
    """5) span 越界：平移后必须落在 [0, len(chat))。"""

    def test_shifted_span_beyond_chat_end_is_rejected(self):
        inner = [11, 12, 13]
        chat = [9] + inner                      # len=4，offset=1
        tok = FakeTokenizer({"PROMPT": inner}, {11: "a", 12: "c", 13: "e"})
        cs = resolve_chat_span_or_missing(tok, "PROMPT", chat, (2, 3))   # → (3, 4) 越界
        self.assertFalse(cs.ok)
        self.assertIsNone(cs.span)
        self.assertEqual(cs.status, STATUS_SPAN_OUT_OF_RANGE)
        self.assertIn("越界", cs.reason)

    def test_span_none_is_rejected(self):
        with self.assertRaises(ChatSpanError) as ctx:
            shift_span(None, 0, 4)
        self.assertEqual(ctx.exception.status, STATUS_TERM_NOT_FOUND)

    def test_negative_start_is_rejected(self):
        with self.assertRaises(ChatSpanError) as ctx:
            shift_span((-1, 0), 0, 4)
        self.assertEqual(ctx.exception.status, STATUS_SPAN_OUT_OF_RANGE)

    def test_exact_boundary_is_accepted(self):
        self.assertEqual(shift_span((0, 0), 3, 4), (3, 3))
        with self.assertRaises(ChatSpanError):
            shift_span((0, 0), 4, 4)


class OtherMissingStatusTests(unittest.TestCase):
    def test_term_not_found_is_reported_without_offset(self):
        cs = resolve_chat_span(FakeTokenizer({}), "PROMPT", [1, 2, 3], None)
        self.assertFalse(cs.ok)
        self.assertEqual(cs.status, STATUS_TERM_NOT_FOUND)
        self.assertIsNone(cs.span)
        self.assertIn("find_term_span", cs.reason)

    def test_empty_inner_is_rejected(self):
        tok = FakeTokenizer({"PROMPT": []})
        cs = resolve_chat_span_or_missing(tok, "PROMPT", [1, 2, 3], (0, 1))
        self.assertEqual(cs.status, STATUS_EMPTY_INNER)
        with self.assertRaises(ChatSpanError) as ctx:
            find_unique_offset([], [1, 2, 3])
        self.assertEqual(ctx.exception.status, STATUS_EMPTY_INNER)

    def test_expect_mismatch_is_rejected(self):
        # 唯一匹配、范围合法，但平移后的片段解出来不是术语 → 说明 span0 不可信。
        tok = FakeTokenizer({"PROMPT": [11, 12]}, {11: "x", 12: "y"})
        cs = resolve_chat_span_or_missing(tok, "PROMPT", [1, 11, 12, 2], (0, 1),
                                          expect_forms=("ace",))
        self.assertFalse(cs.ok)
        self.assertEqual(cs.status, STATUS_EXPECT_MISMATCH)
        self.assertIn("不以术语表层形式", cs.reason)


class ScriptWiringTests(unittest.TestCase):
    """两个提取脚本必须共用 helper，且不再有静默 return 0 的旧函数。"""

    def test_scripts_use_shared_helper(self):
        for name in ("02_extract_instruct.py", "02_extract_instruct_big.py"):
            with self.subTest(script=name):
                src = (S / name).read_text(encoding="utf-8")
                self.assertIn("from _chat_span import", src)
                self.assertIn("resolve_chat_span_or_missing", src)
                self.assertIn("term_span_status=cs.status", src)
                self.assertIn("term_span_reason=cs.reason", src)
                self.assertIn("--strict-term-span", src)
                # 旧函数必须整个消失（不是只改返回值）；文档里提到它的历史仅作说明。
                functions = {n.name for n in ast.walk(ast.parse(src))
                             if isinstance(n, ast.FunctionDef)}
                self.assertNotIn("chat_prefix_len", functions)
                self.assertNotIn("span0[0] + _off", src)

    def test_no_silent_zero_return_in_chat_span_helper(self):
        src = (S / "_chat_span.py").read_text(encoding="utf-8")
        zero_returns = [n for n in ast.walk(ast.parse(src))
                        if isinstance(n, ast.Return) and isinstance(n.value, ast.Constant)
                        and n.value.value == 0]
        self.assertEqual(zero_returns, [], "helper 的代码里不允许出现 return 0")
        self.assertIn("拒绝假设偏移 0", src)   # 历史 bug 的说明保留在文档里


class _StrTokens:
    """把 `find_term_span` 需要的 `to_str_tokens` 接口适配到真实 tokenizer。"""

    def __init__(self, tok):
        self._tok = tok

    def to_str_tokens(self, prompt):
        ids = self._tok(prompt, add_special_tokens=False)["input_ids"]
        return [self._tok.decode([i]) for i in ids]


@unittest.skipUnless((MODEL_05B_INSTRUCT / "tokenizer_config.json").exists(),
                     "本地 Qwen2.5-0.5B-Instruct tokenizer 不存在")
class RealTokenizerTests(unittest.TestCase):
    """真实冻结输入 + 本地 0.5B-Instruct tokenizer（只读 tokenizer，不加载权重）。"""

    @classmethod
    def setUpClass(cls):
        try:
            from transformers import AutoTokenizer
        except ImportError as exc:                       # pragma: no cover
            raise unittest.SkipTest(f"transformers 不可用：{exc}")
        from prompts import instruct_prompt_from_record
        cls.instruct_prompt_from_record = staticmethod(instruct_prompt_from_record)
        cls.tok = AutoTokenizer.from_pretrained(str(MODEL_05B_INSTRUCT), local_files_only=True)
        cls.records = [json.loads(l) for l in DATASET.read_text(encoding="utf-8").splitlines()
                       if l.strip()]

    def _chat_ids(self, prompt):
        enc = self.tok.apply_chat_template([{"role": "user", "content": prompt}],
                                           add_generation_prompt=True, tokenize=True)
        return list(enc.input_ids if hasattr(enc, "input_ids") else enc)

    def _resolve(self, rec):
        prompt = self.instruct_prompt_from_record(rec)
        ids = self._chat_ids(prompt)
        span0 = find_term_span(_StrTokens(self.tok), prompt, rec["term"])
        cs = resolve_chat_span(self.tok, prompt, ids, span0,
                               expect_forms=surface_forms(rec["term"]))
        return prompt, ids, span0, cs

    def test_two_frozen_records_have_verifiable_term_span(self):
        # 第一条 + 第一条多 sub-token 术语（span 跨多个 token），都是冻结数据集原样记录。
        multi = None
        for rec in self.records[1:]:
            prompt = self.instruct_prompt_from_record(rec)
            s0 = find_term_span(_StrTokens(self.tok), prompt, rec["term"])
            if s0 is not None and s0[1] > s0[0]:
                multi = rec
                break
        self.assertIsNotNone(multi, "数据集里找不到多 sub-token 术语，无法覆盖跨 token span")
        picked = [self.records[0], multi]
        for rec in picked:
            with self.subTest(term=rec["term"], condition=rec["condition"]):
                prompt, ids, span0, cs = self._resolve(rec)
                self.assertTrue(cs.ok, cs.reason)
                self.assertIsNotNone(span0)
                self.assertEqual(cs.match_count, 1)
                # 平移后的 span 在 chat 序列范围内，且解码仍以术语表层形式开头
                self.assertLessEqual(0, cs.span[0])
                self.assertLess(cs.span[1], len(ids))
                decoded = self.tok.decode(ids[cs.span[0]:cs.span[1] + 1]).strip().lower()
                self.assertTrue(any(decoded.startswith(f) for f in surface_forms(rec["term"])),
                                f"span 解码 {decoded!r} 不以术语开头")
                # 偏移与旧实现（first match）一致 → 正常输入不会被改值
                inner_ids = list(self.tok(prompt, add_special_tokens=False)["input_ids"])
                self.assertEqual(cs.offset, old_first_match_offset(inner_ids, ids))
                self.assertEqual(inner_ids, ids[cs.offset:cs.offset + len(inner_ids)])
        # 两条里至少一条真的跨多个 token，否则"跨 token span"没被覆盖
        spans = [self._resolve(r)[3].span for r in picked]
        self.assertTrue(any(s[1] > s[0] for s in spans), f"两条 span 都是单 token：{spans}")

    def test_sample_offsets_unchanged_against_old_implementation(self):
        sample = self.records[::70]
        self.assertGreaterEqual(len(sample), 20)
        checked = 0
        for rec in sample:
            prompt, ids, _span0, cs = self._resolve(rec)
            self.assertTrue(cs.ok, f"{rec['term']}/{rec['condition']}: {cs.reason}")
            inner_ids = list(self.tok(prompt, add_special_tokens=False)["input_ids"])
            self.assertEqual(cs.offset, old_first_match_offset(inner_ids, ids),
                             f"{rec['term']}/{rec['condition']} 偏移与旧实现不同")
            checked += 1
        self.assertEqual(checked, len(sample))

    def test_prior_recorded_spans_are_reproduced(self):
        """DSH001 烟测产物是用旧代码跑出来的；新代码必须给出同样的 term_start/term_end。"""
        smoke_ds = (ROOT / "results" / "repair_20260917" / "dsh001" / "smoke"
                    / "dataset_smoke.jsonl")
        smoke_out = (ROOT / "results" / "repair_20260917" / "dsh001" / "artifacts"
                     / "dsh001_smoke_15bi.jsonl")
        if not (smoke_ds.exists() and smoke_out.exists()):        # pragma: no cover
            raise unittest.SkipTest("DSH001 烟测产物不存在")
        recs = {(r["term"], r["condition"]): r
                for r in (json.loads(l) for l in smoke_ds.read_text(encoding="utf-8").splitlines()
                          if l.strip())}
        prior = [json.loads(l) for l in smoke_out.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertGreaterEqual(len(prior), 2)
        for row in prior:
            rec = recs[(row["term"], row["condition"])]
            _prompt, ids, _span0, cs = self._resolve(rec)
            with self.subTest(term=row["term"], condition=row["condition"]):
                self.assertTrue(cs.ok, cs.reason)
                self.assertEqual(cs.span, (row["term_start"], row["term_end"]))
                self.assertEqual(len(ids), row["prompt_len"])


if __name__ == "__main__":
    unittest.main()
