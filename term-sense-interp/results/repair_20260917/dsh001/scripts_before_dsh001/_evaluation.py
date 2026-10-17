"""Conservative text matching. These labels are not semantic accuracy."""
from __future__ import annotations

import unicodedata

EVALUATION_VERSION = "literal-v2"
LABELS = {
    "exact_gaming_candidate": "与游戏候选字面一致",
    "exact_everyday_candidate": "与日常候选字面一致",
    "ambiguous_candidates": "两候选相同，无法区分",
    "needs_review": "需要语义复核",
    "no_chinese": "未检测到中文",
    "empty": "空回答",
}


def normalize_answer(text: str) -> str:
    # Normalize width and harmless outer punctuation, never delete internal words.
    return unicodedata.normalize("NFKC", text or "").strip().strip(
        "。，,.!！?？：:；;、\"'「」『』（）() “”。"
    ).strip()


def classify_literal(generation: str, everyday: str, gaming: str) -> dict:
    lines = (generation or "").strip().splitlines()
    answer = normalize_answer(lines[0]) if lines else ""
    e, g = normalize_answer(everyday), normalize_answer(gaming)
    if not answer:
        label = "empty"
    elif answer == e == g:
        label = "ambiguous_candidates"
    elif answer == g:
        label = "exact_gaming_candidate"
    elif answer == e:
        label = "exact_everyday_candidate"
    elif not any("\u3400" <= c <= "\u9fff" or "\U00020000" <= c <= "\U0003134f" for c in answer):
        label = "no_chinese"
    else:
        label = "needs_review"
    return {
        "literal_label": label,
        "evaluation_version": EVALUATION_VERSION,
        "first_line_normalized": answer,
        "has_extra_lines": any(x.strip() for x in lines[1:]),
        "semantic_verdict": "not_reviewed",
    }
