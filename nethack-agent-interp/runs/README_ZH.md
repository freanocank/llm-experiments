# NetHack 的十二轮实验

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README_ZH.md) / `runs/`

<!-- directory-readme: v1 -->

**想看提示怎样改变第一步，先读[第 9 轮](2026-12-12_nle_confirm_09/README_ZH.md)。** 同一条规则换个说法，模型有 47/48 次换向。想看它最后走到哪一格，接着读[第 11 轮](2026-12-12_nle_arrival_11/README_ZH.md)。

第 1 至 4 轮比较路线和绕行，第 5 至 8 轮研究折返与提示，第 9 至 12 轮追踪分数、选择和实际落点。文末的字符地图预试单独编号。

## 01–04 · 目标和路线

| 问题 | 观察 | 直接查看 |
|---|---|---|
| [01 · 改对第一步，五步内能多到达几次？](2026-12-12_nle_causal_01/README_ZH.md) | 17 次首步改对，唯一新增的到达依赖并列时的选择规则。 | [论文稿](2026-12-12_nle_causal_01/outputs/paper.pdf) |
| [02 · 目标放在四个方向时会怎样？](2026-12-12_nle_factorial_02/README_ZH.md) | 48 个开局各设四个目标，外部校正把两步到达数从 78/192 提到 116/192。 | [论文稿](2026-12-12_nle_factorial_02/outputs/paper.pdf) · [逐例](2026-12-12_nle_factorial_02/outputs/review.html) |
| [03 · 必须绕行时会选哪条路？](2026-12-12_nle_detour_03/README_ZH.md) | 绕行题从 44/128 提高到 91/128，直行题从 16/64 降至 0/64。 | [论文稿](2026-12-12_nle_detour_03/outputs/paper.pdf) · [逐例](2026-12-12_nle_detour_03/outputs/review.html) |
| [04 · 地图平移以后呢？](2026-12-12_nle_transfer_04/README_ZH.md) | 同一干预在旧题答对 91/128，新图居中 64/128，平移后 54/128。 | [论文稿](2026-12-12_nle_transfer_04/outputs/paper.pdf) · [逐例](2026-12-12_nle_transfer_04/outputs/review.html) |

## 05–08 · 历史、步数和提示

| 问题 | 观察 | 直接查看 |
|---|---|---|
| [05 · 走回原地后能脱困吗？](2026-12-12_nle_recovery_05/README_ZH.md) | 提示新格后，26 次有出口的局面都走进了新格。八步内到达数只从 4/32 变为 5/32。 | [论文稿](2026-12-12_nle_recovery_05/outputs/paper.pdf) · [逐键](2026-12-12_nle_recovery_05/outputs/cases.md) |
| [06 · 只改剩余步数呢？](2026-12-12_nle_budget_06/README_ZH.md) | 96 局中，4B 没有一次因步数变化在折返和探索之间切换。 | [论文稿](2026-12-12_nle_budget_06/outputs/paper.pdf) · [逐例](2026-12-12_nle_budget_06/outputs/review.html) |
| [07 · 坐标说明放在哪里？](2026-12-12_nle_context_07/README_ZH.md) | 南北目标上，等义改写让 35/36 局换向。换向与错失到达机会分开记录。 | [论文稿](2026-12-12_nle_context_07/outputs/paper.pdf) · [逐例](2026-12-12_nle_context_07/outputs/review.html) |
| [08 · 换目标和改说明，哪个影响更大？](2026-12-12_nle_decisions_08/README_ZH.md) | 两项原定检验均未通过。另做的双目标对照提出第九轮的问题。 | [对照](2026-12-12_nle_decisions_08/outputs/observations.md) |

## 09–12 · 分数、决定和到达

| 问题 | 观察 | 直接查看 |
|---|---|---|
| [09 · 新开局也会这样吗？](2026-12-12_nle_confirm_09/README_ZH.md) | 改等义说明换向 47/48，改目标换向 5/48。另用同图换标记检查字母偏好。 | [统计](2026-12-12_nle_confirm_09/outputs/results.md) · [互换](2026-12-12_nle_confirm_09/outputs/swap.md) |
| [10 · 用旧房间的激活改新决策](2026-12-12_nle_causal_10/README_ZH.md) | 提示方向的分数优势减弱了。要求模型更常选对目标的检验未通过。 | [统计](2026-12-12_nle_causal_10/outputs/results.md) · [自由生成](2026-12-12_nle_causal_10/outputs/free.md) |
| [11 · 让模型连续走两步](2026-12-12_nle_arrival_11/README_ZH.md) | 沿用第十轮地图。第 24 层固定增量和置换对照均到达 0/48 次。 | [实走](2026-12-12_nle_arrival_11/outputs/outcomes.md) |
| [12 · 两个目标改成直角布局](2026-12-12_nle_readout_12/README_ZH.md) | 原始动作答对 106/384，事后比较两次请求的分数答对 194/384。另有 144 局实走。 | [离线](2026-12-12_nle_readout_12/outputs/readout.md) · [坐标表](2026-12-12_nle_readout_12/outputs/coord_check.md) |

## 早期测试与失败记录

[镜像](2026-12-12_qwen35_4b_mirror_01/README_ZH.md) → [正确与冲突提示](2026-12-12_qwen35_4b_cues_01/README_ZH.md) → [陷阱案例](2026-12-12_agent_trap/README_ZH.md) → [替换内部激活](2026-12-12_qwen35_4b_patch_01/README_ZH.md) → [墙壁反馈](2026-12-12_qwen35_4b_feedback_01/README_ZH.md)

早期陷阱题还有 [0.5B 分数](2026-12-12_qwen25_0p5b_trap/README_ZH.md) 和 [1.5B 数值检查失败记录](2026-12-12_qwen25_1p5b_trap/README_ZH.md)。不要合并为模型排行榜。

[六个问题与数据的关系](../reports/README_ZH.md) · [回到专题](../README_ZH.md)
