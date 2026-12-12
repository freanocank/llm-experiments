# Research notes by question

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

For a short introduction, read the [LoRA walkthrough](06-LoRA逐步教学.md), the [regular test results](19-独立300条验证结果-20260927.md) and the [challenge scores](../reports/challenge100-20261012/summary.json). The walkthrough uses pseudocode. The [run records](../runs/README.md) hold the code used in the experiment.

The 49 notes below are in Chinese. They preserve what was known when each note was written. For example, [note 49](49-封存挑战集最终评测.md) describes the protocol before evaluation. DeepSeek subsequently completed ten rounds of translation. Use the [reports](../reports/README.md) to check outcomes.

## What happened after each proposal?

Some notes record plans frozen before execution. Their status reflects that moment. The results below follow the subsequent records, including failures.

| Notes | What happened | Evidence |
|---|---|---|
| 01–04 | The 370 synthetic items were retired. The experimental corpus came from paired Elder Kings 2 files. | [Corpus](../data/README.md) |
| 06–07 | The LoRA example is pseudocode. The actual six systems each saw two prompt conditions on 200 development items. | [Training inputs](../runs/2026-09-22_sft_01/inputs/config.json) · [Prompt comparison in Chinese](../reports/shared-assets-valid-20260924-presentation/README_ZH.md) |
| 14–16 | Replacing 20 training items and extending SFT at a lower learning rate did not improve both primary metrics together. | [Selection](../reports/sft-luna-selection-20260923/) · [Decision in Chinese](16-逐轮调优策略与稳定领先标准.md) |
| 17–19 | All three seeds ran. Seeds 42 and 43 had overlong outputs on the regular test, preventing a three-seed COMET mean. | [Regular scores](../reports/independent-test300-20260927/summary.json) |
| 20–23 | Both random and targeted replay stopped one repetitive output. Each method flagged six of 500 translations for format review. | [Format counts](../reports/replay-structure-review-20261117/README.md) |
| 24–34 | With 53 examples, SFT scored lower than preference training on COMET on both the development and previously seen regular sets. | [Supervised](../reports/deployment-sft-20261008/) · [Preference](../reports/deployment-error-dpo-20261008/) |
| 35–38 | We examined 64 pairs, selected 27 items for generation and added eight contrast pairs to the original 53. Repeating difficult items improved reference span probabilities on all eight. | [Screening](../reports/deployment-error-mining-round2-20261008/) · [Probabilities](../reports/error-span-diagnostic-20261009/complete.json) |
| 39–40 | Local constraints left five of eight target errors unresolved. After a fixed prefix, the desired punctuation still ranked fifth in one case. | [Fixed-prefix check](../reports/greedy-prefix-branch-diagnostic-20261009/complete.json) |
| 41–46 | Penalizing selected incorrect tokens left all three development difference intervals spanning zero. Three alternative precision settings also missed the selection criteria. | [Token experiment](../reports/error-token-ul-cpu64-v9-20261009/) · [Run history in Chinese](13-持续训练与筛选记录.md) |
| 47–48 | Of 31 reviewed texts, 14 were retained for seven updates. One repetitive output left the regular COMET mean unavailable. | [Coverage](../reports/relation-family-coverage-20261009/) · [Final evaluation](../reports/final-relation-sft-evaluation-v2-20261009/) |
| 49 | DeepSeek completed ten rounds after the protocol was written. All 1,300 translations of 100 sources received scores. Independent blind review remains incomplete. | [Challenge scores](../reports/challenge100-20261012/summary.json) · [Completion record](../reports/challenge100-queue-20261012/closure.json) |

## Choosing the data and training method

- [01 · Which comparisons use the same source texts?](01-实验设计.md)
- [02 · What materials and models did the study need?](02-素材与下载清单.md)
- [03 · How was the work initially scheduled?](03-操作顺序.md)
- [04 · Retired synthetic pilot](04-合成数据与旗舰对照.md)
- [05 · How were test items drawn from the same project?](05-真实语料与项目内测试.md)
- [06 · A worked example of tokens, loss and LoRA updates](06-LoRA逐步教学.md)
- [07 · Six systems, two prompt conditions and GRPO rewards](07-实验矩阵与GRPO方案.md)

## Training and scoring failures

- [08 · What changed during training?](08-训练记录.md)
- [09 · One to four passes through the SFT data](09-纯SFT轮数对照.md)
- [10 · Varying LoRA rank and learning rate separately](10-SFT参数对照.md)
- [11 · Numerical issues during GRPO](11-GRPO执行与数值记录.md)
- [12 · Which outputs exceeded COMET’s input limit?](12-COMET长度限制与停止记录.md)
- [13 · How were later checkpoints screened?](13-持续训练与筛选记录.md)

## Do the results hold across training seeds?

- [14 · How could a limited corpus be checked and expanded?](14-有限语料数据工作计划.md)
- [15 · Planned comparisons after expanding SFT](15-后续实验计划-20260924.md)
- [16 · What would count as a consistent lead?](16-逐轮调优策略与稳定领先标准.md)
- [17 · Repeating GRPO with different seeds](17-GRPO随机种子复验-20260927.md)
- [18 · Three training runs and the independent test design](18-三种子结果与独立确认方案-20260927.md)
- [19 · Results and missing scores on 300 items](19-独立300条验证结果-20260927.md)

## Which examples should the model revisit?

- [20 · Revisiting examples containing variables](20-变量回放对照实验-20260927.md)
- [21 · Changing the amount of replay](21-回放剂量对照-20260928.md)
- [22 · Lowering the learning rate with fixed coverage](22-固定覆盖低学习率回放-20260928.md)
- [23 · Giving selected spans more weight](23-片段加权SFT试验.md)
- [24 · Learning from preferred and rejected translations with DPO](24-语义偏好DPO试验.md)
- [25 · Adding a constraint to retain project translations](25-DPO原译保持约束对照.md)
- [26 · Covering long texts and character conditions](26-长文本与角色条件偏好覆盖对照.md)
- [27 · Planning changes to batch size and gradient clipping](27-有效批次与梯度裁剪后续方案.md)
- [28 · SFT and DPO with two examples per update](28-有效批次2的SFT与DPO对照.md)
- [29 · Replaying reference translations separately from DPO](29-独立原译回放与DPO试验.md)

## Did training change the errors the model made?

- [30 · Changing difficult examples under a fixed update budget](30-真实难例覆盖与固定更新预算DPO.md)
- [31 · Lowering the DPO learning rate on difficult items](31-真实难例DPO低学习率对照.md)
- [32 · Using errors from model outputs as rejected translations](32-部署式真实错误替换DPO.md)
- [33 · Supervised training on the same 53 references](33-同53原译纯SFT目标对照.md)
- [34 · Refreshing rejected translations for those 53 items](34-同53对真实greedy负例刷新.md)
- [35 · A second batch of observed errors](35-部署错误覆盖第二批.md)
- [36 · Adding eight errors to the original 53](36-原53加八条新部署错误DPO.md)
- [37 · Reallocating repeats among 61 pairs](37-同61对难例重复分配.md)

## Tracing mistakes to tokens and probabilities

- [38 · How did the probability of erroneous spans change?](38-训练错误片段概率诊断.md)
- [39 · Constraining local spans to follow the reference](39-同61对局部原译约束小试.md)
- [40 · Comparing probabilities after the same generated prefix](40-同真实生成前缀的分支概率诊断.md)
- [41 · Discouraging incorrect tokens](41-同61对真实错误词抑制小试.md)
- [42 · Separating gradient contributions from DPO and token penalties](42-DPO与错词抑制梯度贡献诊断.md)
- [43 · Did training cover the prefixes that led to errors?](43-训练负例与末点生成前缀覆盖核查.md)
- [44 · Updating two contexts for token penalties](44-两处真实UL上下文刷新小试.md)

## Precision, semantic relations and the challenge set

- [45 · Changing inference precision with fixed weights](45-同一冻结模型的生成精度路径诊断.md)
- [46 · Comparing complete outputs for 27 items](46-同27条生成精度完整输出小试.md)
- [47 · How well did training cover similar semantic relations?](47-同类语义关系训练覆盖核查.md)
- [48 · Final SFT run on translations expressing those relations](48-最后一轮关系原译SFT.md)
- [49 · What was fixed before opening the challenge set?](49-封存挑战集最终评测.md)

[Back to the translation study](../README.md)
