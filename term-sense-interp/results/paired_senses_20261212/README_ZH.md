# 游戏术语的语境选义实验

[English](README.md) | 中文

<!-- directory-readme: v1 -->

2026 年 12 月 12 日。两款基础模型已完成推理和自动检查。这里报告词表命中和模型分数，未收录逐项人评。

## 结论边界

主实验只翻译指定名词。30 词各有两对语境，两套示例，汇总时每个词权重相同。另有 20 个句子在两种条件下做整句翻译。每个模型共生成 600 条译词、40 条整句和 480 条含重复基线的干预记录。

| 词表匹配结果 | Qwen2.5-7B Base | Yi-1.5-9B Base |
| --- | ---: | ---: |
| 专业语境命中专业词表 | 78 → 88 | 71 → 81 |
| 比较语境命中专业词表 | 5 → 6 | 11 → 12 |
| 两句各命中对应词表 | 69 → 78 | 57 → 65 |
| 两种语境变化之差，百分点 | +7.5 [0.8, 14.2] | +7.5 [0.0, 15.0] |

每个计数分母为 120，箭头表示日常示例换为含两条游戏示例的版本。区间按 30 个词重抽样一万次。两模型各 9 词呈正向差异，重合 5 词。屏蔽原句对示例的读取会缩小分差，替换预先标注的线索词未稳定超过附近位置。不能把词表命中当作人评正确率。

按另一种计分规则，把三次纯字母译词（一次 BOSS、两次 bug）按未命中计，Yi 的语境差值为 5.0 个百分点，区间为 −3.3 至 13.3。Qwen 无此类回答。该分析在看过输出后增加，表中仍保留原词表结果。详见[复算数据](publication/referee_checks.json)。

## 文件与复核

- [协议](protocol.md)、[锁定哈希](freeze.json)、[勘误](audit-note.md)、[运行清单](run-manifest.json)。旧库实际 224 词，原方案文字误记 216，代码始终检查全库。
- [旧例复验](pilot.py)、[日志](pilot.log)、[原始词表及方括号线索](pairs.txt)、[120 句](sentences.jsonl)、[提示生成](design.py)、[Qwen 输入](qwen_inputs.jsonl)、[Yi 输入](yi_inputs.jsonl)。位置从 0 数，区间左闭右开。
- [推理](infer.py)、[核验](validate.py)、[Qwen 原始记录](qwen_run01/README_ZH.md)、[Yi 原始记录](yi_run01/README_ZH.md)、[Qwen 日志](qwen_run01.log)、[Yi 日志](yi_run01.log)。
- [统计脚本](analyze.py)、[汇总](estimates.json)、[逐词对照](word_contrasts.csv)、[干预对照](interventions.csv)、[事后检查](sensitivity.py)、[结果](sensitivity.json)。汇总数组依次是均值、下限和上限。

## 公开复核

在仓库根目录运行 `python3 -B .project/scripts/check_repo.py`，可核对 32 个文件的原始指纹、两个模型的记录数和逐条标识。归档的 `crosscheck.py` 与 `publication/verify.py` 依赖本地评阅或稿件文件。复算脚本可能写入结果，请在独立副本中运行。

[返回结果目录](../README_ZH.md)
