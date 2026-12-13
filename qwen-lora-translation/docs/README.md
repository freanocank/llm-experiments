# A guide to the Elder Kings 2 translation experiments

English | [中文](README_ZH.md) · [Game translation](../README.md) / `docs/`

<!-- directory-readme: v1 -->

The 49 numbered files are research notes in Chinese. A single experiment can have separate notes on its design, execution and results. This guide follows the experiments from the first supervised run to the final challenge test. Two findings recur throughout the study. Gains on the development set did not always carry over to new passages. Training could also raise the probability of the right phrase without changing what the model wrote.

For side-by-side scores, see the [study overview](../README.md). For the settings, outputs and failures behind each comparison, see the [run records](../runs/README.md) and [reports](../reports/README.md).

## From a training example to a translation error

The [LoRA walkthrough](06-LoRA逐步教学.md) follows a Chinese phrase beginning 对试剂及其使用方式, roughly “about reagents and how to use them.” Given 对, the model has to predict the next token. The tokenizer treats 试剂 (“reagent”) as a single token. During supervised fine-tuning (SFT), the model learns to assign higher probability to the next token of the project translation. The walkthrough uses pseudocode and illustrative probabilities. The [actual training settings](../runs/2026-09-22_sft_01/inputs/config.json) are separate.

**A better fit to the reference can still leave a mistranslation intact.** In validation item 016, *take on* referred to taking the effects of a spell. Both the original and fine-tuned Qwen translated it as *casting* the spell, reversing the character’s role. The game script showed that this was a failure notification, and the project’s own Chinese reference also appeared to fit the context poorly. The [first training report](08-训练记录.md) keeps this example alongside the gains in automatic scores.

## Why the test sets matter

We used **200 development items** to select checkpoints. The [regular test](19-独立300条验证结果-20260927.md) then compared models on **300 new items**. Once we had inspected those translations, later experiments reused the same 300 items to check for regressions. The last **100 challenge items** were deliberately difficult. We selected the Qwen checkpoint before opening them.

The regular test used three random seeds for group relative policy optimization (GRPO). Each run started from the same supervised model and compared four candidate translations per source. Only seed 44 beat the ten-run DeepSeek mean on both COMET and BLEU during development. On the regular test it trailed DeepSeek on all three metrics. The [challenge scores](../reports/challenge100-20261012/summary.json) went the other way. Removing copied prompt headings narrowed Seed44’s COMET lead on the challenge from 0.01686 to 0.00983.

## What the experiments found

Some notes describe a protocol written before any results were available. Each row below links the original question to the later evidence.

| Notes | Finding | Evidence |
|---|---|---|
| 01–05 | We set aside the 370 synthetic examples and matched English and Chinese game files by path and key. Related storylines stayed together in the initial split. | [Corpus](../data/README.md) |
| 06–07 | Each of six systems translated the same 200 items with and without a shared glossary and style notes. With the extra guidance, DeepSeek gained 1.375 BLEU points but lost 0.00343 COMET. | [Prompt comparison in Chinese](../reports/shared-assets-valid-20260924-presentation/README_ZH.md) |
| 08–13 | On repeated passes through the first 1,006 pairs, training loss fell while validation loss rose. We therefore selected the checkpoint at the end of the first epoch. A separate scoring failure led us to replace COMET with MetricX in the training reward. | [Four epochs](../reports/sft-epochs-2026-09-22/README.md) · [Scoring limits](../reports/comet-capacity-20260922/README.md) |
| 14–16 | Neither replacing 20 training examples nor continuing SFT at a lower learning rate improved both primary metrics. | [Sample selection](../reports/sft-luna-selection-20260923/) · [Decision rule in Chinese](16-逐轮调优策略与稳定领先标准.md) |
| 17–19 | Seeds 42 and 43 both repeated text on the same regular test passage. COMET could not read either translation in full, leaving the planned three-seed mean unavailable. | [Regular scores](../reports/independent-test300-20260927/summary.json) |
| 20–23 | Both random practice and extra practice on complex variables stopped the repetition on that passage. Formatting checks flagged six of 500 translations in each version, with four flags in common. | [Format counts](../reports/replay-structure-review-20261117/README.md) |
| 24–34 | On the same 53 training examples, learning from pairs of preferred and rejected translations yielded higher COMET scores than SFT on both development and regression items. | [Supervised](../reports/deployment-sft-20261008/) · [Preference training](../reports/deployment-error-dpo-20261008/) |
| 35–38 | We screened 64 pairs, translated 27 sources and added eight difficult examples to the original 53. Practicing those eight more often increased the probability of the selected reference phrase in every case. | [Screening](../reports/deployment-error-mining-round2-20261008/) · [Probabilities](../reports/error-span-diagnostic-20261009/complete.json) |
| 39–40 | Giving key phrases extra weight left five of the eight cases unresolved. In one example the model still ranked a period fifth when the sentence should have ended. | [Next-token comparison](../reports/greedy-prefix-branch-diagnostic-20261009/complete.json) |
| 41–46 | After we penalized selected wrong tokens, the intervals for the change in each of the three development scores still included zero. None of the three alternative precision settings met the selection criteria either. | [Token penalties](../reports/error-token-ul-cpu64-v9-20261009/) · [Run history in Chinese](13-持续训练与筛选记录.md) |
| 47–48 | We retained 14 of 31 texts for seven more SFT updates. On the 300 regression items, one repetitive output again prevented a full-set COMET mean. | [Coverage](../reports/relation-family-coverage-20261009/) · [Final evaluation](../reports/final-relation-sft-evaluation-v2-20261009/) |
| 49 | After we wrote the [challenge protocol](49-封存挑战集最终评测.md), DeepSeek completed ten rounds. All 1,300 translations of 100 sources received automatic scores. Independent blinded review remains incomplete. | [Challenge scores](../reports/challenge100-20261012/summary.json) · [Completion record](../reports/challenge100-queue-20261012/closure.json) |

## Why a more likely phrase can still lose

In [note 38](38-训练错误片段概率诊断.md), we measured how likely the model was to continue each reference translation or earlier mistranslation. Each continuation followed its own preceding text. That matters because, during translation, the model must continue **what it has already written**.

[Note 40](40-同真实生成前缀的分支概率诊断.md) held the preceding text fixed. Where one sentence should have ended, the model assigned the period 7.47% probability, ranking it fifth. 已经 (“already”) still ranked first at 11.57%. A decoder that always takes the most probable token will keep writing. That distinction helps explain why better probabilities on training examples can coexist with persistent mistakes about who requests an audience or whether someone has permission to land.

## Original research notes in Chinese

### Choosing the data and training method

- [01 · Which comparisons use the same source texts?](01-实验设计.md)
- [02 · Corpus, models and scoring tools](02-素材与下载清单.md)
- [03 · From corpus preparation to evaluation](03-操作顺序.md)
- [04 · Retired synthetic pilot](04-合成数据与旗舰对照.md)
- [05 · How were test items drawn from the same project?](05-真实语料与项目内测试.md)
- [06 · A worked example of tokens, loss and LoRA updates](06-LoRA逐步教学.md)
- [07 · Six systems, two prompt conditions and GRPO rewards](07-实验矩阵与GRPO方案.md)

### Training and scoring failures

- [08 · Why a higher score failed to resolve the sense of “take on”](08-训练记录.md)
- [09 · One to four passes through the SFT data](09-纯SFT轮数对照.md)
- [10 · Four combinations of LoRA rank and learning rate](10-SFT参数对照.md)
- [11 · Numerical issues during GRPO](11-GRPO执行与数值记录.md)
- [12 · Which outputs exceeded COMET’s input limit?](12-COMET长度限制与停止记录.md)
- [13 · Eight decisions that led to Seed44](13-持续训练与筛选记录.md)

### Do the results hold across training seeds?

- [14 · Using Luna to screen 300 translations and replace 20](14-有限语料数据工作计划.md)
- [15 · Another half epoch at a lower learning rate](15-后续实验计划-20260924.md)
- [16 · What would count as a consistent lead?](16-逐轮调优策略与稳定领先标准.md)
- [17 · Repeating GRPO with different seeds](17-GRPO随机种子复验-20260927.md)
- [18 · Three training runs and the independent test design](18-三种子结果与独立确认方案-20260927.md)
- [19 · Results and missing scores on 300 items](19-独立300条验证结果-20260927.md)

### Which examples should the model revisit?

- [20 · Revisiting examples containing variables](20-变量回放对照实验-20260927.md)
- [21 · How many examples to revisit](21-回放剂量对照-20260928.md)
- [22 · Lower learning rate, same examples](22-固定覆盖低学习率回放-20260928.md)
- [23 · Giving selected spans more weight](23-片段加权SFT试验.md)
- [24 · Learning from preferred and rejected translations with DPO](24-语义偏好DPO试验.md)
- [25 · Adding a constraint to retain project translations](25-DPO原译保持约束对照.md)
- [26 · Adding long passages and context about characters](26-长文本与角色条件偏好覆盖对照.md)
- [27 · Planning changes to batch size and gradient clipping](27-有效批次与梯度裁剪后续方案.md)
- [28 · SFT and DPO with two examples per update](28-有效批次2的SFT与DPO对照.md)
- [29 · Replaying reference translations separately from DPO](29-独立原译回放与DPO试验.md)

### Did training change the errors the model made?

- [30 · Varying the mix of difficult cases at a fixed update count](30-真实难例覆盖与固定更新预算DPO.md)
- [31 · Lowering the DPO learning rate on difficult items](31-真实难例DPO低学习率对照.md)
- [32 · Using errors from model outputs as rejected translations](32-部署式真实错误替换DPO.md)
- [33 · Supervised training on the same 53 references](33-同53原译纯SFT目标对照.md)
- [34 · Generating new mistranslations for the same 53 sources](34-同53对真实greedy负例刷新.md)
- [35 · A second batch of observed errors](35-部署错误覆盖第二批.md)
- [36 · Adding eight errors to the original 53](36-原53加八条新部署错误DPO.md)
- [37 · Varying how often the model sees each of 61 pairs](37-同61对难例重复分配.md)

### Tracing mistakes to tokens and probabilities

- [38 · How did the probability of erroneous spans change?](38-训练错误片段概率诊断.md)
- [39 · Giving key phrases in the reference extra weight](39-同61对局部原译约束小试.md)
- [40 · Comparing probabilities after the same generated prefix](40-同真实生成前缀的分支概率诊断.md)
- [41 · Discouraging incorrect tokens](41-同61对真实错误词抑制小试.md)
- [42 · Separating gradient contributions from DPO and token penalties](42-DPO与错词抑制梯度贡献诊断.md)
- [43 · Did training cover the prefixes that led to errors?](43-训练负例与末点生成前缀覆盖核查.md)
- [44 · Applying token penalties in two contexts the model actually generated](44-两处真实UL上下文刷新小试.md)

### Precision, semantic relations and the challenge set

- [45 · Changing inference precision with fixed weights](45-同一冻结模型的生成精度路径诊断.md)
- [46 · Comparing complete outputs for 27 items](46-同27条生成精度完整输出小试.md)
- [47 · How well did training cover similar semantic relations?](47-同类语义关系训练覆盖核查.md)
- [48 · Final SFT run on translations expressing those relations](48-最后一轮关系原译SFT.md)
- [49 · What was fixed before opening the challenge set?](49-封存挑战集最终评测.md)

[Back to the translation study](../README.md)
