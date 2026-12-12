# 24 条翻译回答里究竟重复了什么？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

先看逐条记录。译词合适、按要求停止、后文出现重复分别记录，同一条输出可能同时答对了词又重复了例题。

## 同一题，给 0、1、8 个示例分别得到了什么？

每格列出回答的开头或概述，以及**新增的词元数**。词元是模型一次写出的单位。比如「制作」在这里算一个词元，加上结束标记就是两个。1,024 表示程序截断了输出。其余数字都包括模型自己写出的结束标记。点任意一格看原题、原文和停止原因。

| 题目 | 模型 | 格式 | 无示例 | 一个示例 | 八个示例 |
|---|---|---|---|---|---|
| craft | Base | 普通文本 | [制作。 · 96](../evidence_package_20260919/records/A03/完整证据.md) | [制作，打造 · 1,024](../evidence_package_20260919/records/A02/完整证据.md) | [制作 · 1,024](../evidence_package_20260919/records/A01/完整证据.md) |
| craft | Base | 聊天 | [抄指令 · 1,024](../evidence_package_20260919/records/A06/完整证据.md) | [抄指令 · 1,024](../evidence_package_20260919/records/A05/完整证据.md) | [抄指令 · 1,024](../evidence_package_20260919/records/A04/完整证据.md) |
| craft | Instruct | 普通文本 | [制作 · 1,024](../evidence_package_20260919/records/A09/完整证据.md) | [制作 · 1,024](../evidence_package_20260919/records/A08/完整证据.md) | [制作 · 1,024](../evidence_package_20260919/records/A07/完整证据.md) |
| craft | Instruct | 聊天 | [制作 · 2](../evidence_package_20260919/records/A12/完整证据.md) | [制作 · 2](../evidence_package_20260919/records/A11/完整证据.md) | [制作 · 2](../evidence_package_20260919/records/A10/完整证据.md) |
| support | Base | 普通文本 | [支持。 · 828](../evidence_package_20260919/records/A15/完整证据.md) | [支持 · 112](../evidence_package_20260919/records/A14/完整证据.md) | [支持 · 146](../evidence_package_20260919/records/A13/完整证据.md) |
| support | Base | 聊天 | [抄指令 · 172](../evidence_package_20260919/records/A18/完整证据.md) | [带说明的「助手」 · 1,024](../evidence_package_20260919/records/A17/完整证据.md) | [抄指令 · 1,024](../evidence_package_20260919/records/A16/完整证据.md) |
| support | Instruct | 普通文本 | [支持 · 1,024](../evidence_package_20260919/records/A21/完整证据.md) | [支持 · 1,024](../evidence_package_20260919/records/A20/完整证据.md) | [辅助位 · 1,024](../evidence_package_20260919/records/A19/完整证据.md) |
| support | Instruct | 聊天 | [支持 · 2](../evidence_package_20260919/records/A24/完整证据.md) | [辅助 · 2](../evidence_package_20260919/records/A23/完整证据.md) | [支持 · 2](../evidence_package_20260919/records/A22/完整证据.md) |

**去掉示例会让模型少写吗？** 基础版用普通文本回答 *craft*，从八个示例减到零个，长度从 1,024 降到 96。换成 *support*，同样的改动却让它从 146 增加到 828。指令版在普通文本下的六次生成都写到上限。即使完全不提供例题，模型也会多写。比如无示例时，它答完「制作」又解释为什么只应输出一次，接着却反复写「制作」。

**输出只有两个词元，翻译就一定对吗？** 指令版在聊天格式下每次都只答一个词。把 *support* 放回原句 *Their support roamed mid and set up two kills.*，一个示例时的「辅助」比零个或八个示例时的「支持」更能说明游戏角色。这是针对一句话的解读，不能据此推断一个示例普遍最好。

## 多写、重复和停止分别怎么算？

- 24 条里有 18 条在首行后继续写。没有续写的六条全部来自指令版的聊天格式。
- 其中 17 条检出严格循环。规则是同一段 8 到 256 个词元的内容连续出现至少三遍，合计至少 48 个词元。第 18 条是[基础版仅用一个示例回答 support](../evidence_package_20260919/records/A14/完整证据.md)，写了 112 个词元，未达到这条判据。
- 11 条自己结束，13 条达到上限。前一组里也有先重复再结束的情况，比如[基础版不带示例回答 craft](../evidence_package_20260919/records/A03/完整证据.md)。

[第二批实验](../docs/行为实验总览.md)允许更短的重复片段，判据不同。直接比较两批检出的条数会把检测规则的差异一起算进去。

## 查回原始材料

**先读报告，再找对应原文**

[实验报告.md](实验报告.md) · [output_review.md](output_review.md)

**复核研究者的解读和重复检测方法**

[interpretation.json](interpretation.json) · [metric_algorithm_check.json](metric_algorithm_check.json)

**追查旧稿的摘录与校验记录**

[manuscript_excerpts.json](manuscript_excerpts.json) · [manuscript_validation.json](manuscript_validation.json)

**定位整理目录前的路径**

[migration.json](migration.json) · [layout_validation.json](layout_validation.json)

[返回上一级](../README_ZH.md)
