# 五种设置下，同一批 20 个词怎样变化？

[English](README.md) | 中文 · [返回上一级](../README.md)

<!-- directory-readme: v1 -->

每种设置用 20 个词。每词一句日常句，另有三句游戏句，每句游戏句配两套示例。合计 20 × (1 + 3 × 2) = 140 条观察。内部替换只选了 craft、kite、support，每种设置做 48 次。五种设置合计 700 条观察和 240 次替换。

想看聊天格式有什么影响，就对照两组指令模型的结果。想比较模型版本，就看 Qwen7B 基础模型和指令模型读普通文本时的回答。不同模型的评分尺度有差异，[报告](../FINAL_REPORT.md)分别计算每款模型换示例后的分数变化。

### 普通文本

[qwen14b_base_plain](qwen14b_base_plain/README_ZH.md) · [qwen7b_base_plain](qwen7b_base_plain/README_ZH.md) · [qwen7b_instruct_plain](qwen7b_instruct_plain/README_ZH.md) · [yi9b_base_plain](yi9b_base_plain/README_ZH.md)

### 聊天模板

[qwen7b_instruct_chat](qwen7b_instruct_chat/README_ZH.md)
