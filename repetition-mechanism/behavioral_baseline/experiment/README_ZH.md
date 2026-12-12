# 从一行结果查到完整生成

[English](README.md) | 中文

<!-- directory-readme: v1 -->

先用结果表选定模型、词、格式和示例数，再到 observations.jsonl 找同一条件的原始输出。表里的 1,024 指新增词元的上限。

## 旧交接记录里提到的文件现在在哪里？

早期交接说明保留了当时的工作路径。现在可以按以下顺序追到同一条回答。

1. 当时的资料包列了 52 条记录。A01–A24 是这次的示例数量补测，B01–B08 是更早的长回答，C01–C20 只观察了很短的开头。看[全部原文](../evidence_package_20260919/全部记录_完整输入输出.md)时先认清编号。第二批复验另用 A、B 表示不同输入格式。
2. 例如，八个示例下指令版对 *craft* 的普通文本回答是 [A07](../evidence_package_20260919/records/A07/完整证据.md)。它和早期的 [B03](../evidence_package_20260919/records/B03/完整证据.md) 逐词元相同。聊天版本是 [A10](../evidence_package_20260919/records/A10/完整证据.md)。
3. 继续查[内部状态](../../mechanism_study/analysis/README_ZH.md)时，按模型、格式、题目和示例数匹配。原始回答只能告诉我们写了什么。内部状态是后来按这些条件另外计算的。

## 查回原始材料

**比较 24 次回答，核对统计值**

[results_table.md](results_table.md) · [observations.jsonl](observations.jsonl) · [metrics.json](metrics.json)

**对照计划与当时使用的输入**

[plan.json](plan.json) · [frozen/](frozen/)

**查看准备、生成、分析三步如何实现**

[prepare.py](prepare.py) · [run.py](run.py) · [analyze.py](analyze.py)

**判断运行是否完成，核对检查项和模型释放记录**

[status.json](status.json) · [validation.json](validation.json) · [run.log](run.log) · [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)

**了解机制研究如何沿用这批回答**

[HANDOFF_TO_MECHANISM.md](HANDOFF_TO_MECHANISM.md)

[返回上一级](../README_ZH.md)
