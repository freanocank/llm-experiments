# 中文提示和英文提示各试六句

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

中文提示的 6 条回答都是中文，但只有 4 条命中词表。英文提示有 3 条回答是中文。原规则没有选出合格提示。

“堤岸”和“棒”这两种说法都没列在词表里。后续开发采用中文提示，把是否符合短答格式和词义是否正确分开检查。原来的失败结果仍记为 `NO_QUALIFIED_PROFILE`。这里只用探索组的六句，没看验证组。

[逐条记录](results.jsonl) · [结果](summary.json) · [事前方案](frozen-plan.json) · [当时的代码](frozen-code.py)

[定位代码](frozen-alignment.py) · [例句](frozen-cases.jsonl) · [选择依据](profile-decision.json)

[返回排查记录](../README_ZH.md)
