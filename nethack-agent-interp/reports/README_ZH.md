# 六篇文章与后续实验

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**[第十至十二轮 · 实验核对单](2026-12-12_studies_10_12.md)**　[固定激活干预](../runs/2026-12-12_nle_causal_10/README_ZH.md) · [两步实走](../runs/2026-12-12_nle_arrival_11/README_ZH.md) · [直角目标读出](../runs/2026-12-12_nle_readout_12/README_ZH.md) · [等长坐标表](../runs/2026-12-12_nle_readout_12/outputs/coord_check.md)　48 个新开局，384 局两步任务。差分读出提高了带方向句的首步正确数，固定增量没有恢复实际到达。

**[第九轮 · 目标还会影响方向分数吗？](../runs/2026-12-12_nle_confirm_09/README_ZH.md)**　[新开局复验](../runs/2026-12-12_nle_confirm_09/outputs/results.md) · [同图互换 A/B](../runs/2026-12-12_nle_confirm_09/outputs/swap.md)　24 间新房里，4B 改等义说明换向 47/48，改目标换向 5/48。两项预设检验均通过。另做同图对照，目标分差有变化，但 96 次动作只有 2 次正确。

**[第八轮 · 改目标还是改方向词？](../runs/2026-12-12_nle_decisions_08/README_ZH.md)**　[实验核对表](../runs/2026-12-12_nle_decisions_08/outputs/observations.md) · [预设检验](../runs/2026-12-12_nle_decisions_08/outputs/primary.md) · [三模型同输入](../runs/2026-12-12_nle_decisions_08/outputs/matched.md)　96 个新开局，两项预设净损失检验均未过线。其中 24 间 A/B 房间里，4B 改目标时换向 5/48 次，改无关方向词时换向 46/48 次。保留逐局回执与干预对照。

**[第七轮 · 同一句坐标说明，什么时候会把模型带偏？](../runs/2026-12-12_nle_context_07/README_ZH.md)**　[9 页论文](../runs/2026-12-12_nle_context_07/outputs/paper.pdf) · [逐局对照](../runs/2026-12-12_nle_context_07/outputs/review.html) · [文献对照](../runs/2026-12-12_nle_context_07/outputs/related.md)　48 个新开局，未见预设的中间增强。36 个南北目标中，等义改写让 35 局换向。后 30 局把 y 轴说明放在前面，单词改写只让 6 局换向，却都失去到达机会，其中 4 局涉及并列。

**[第六轮 · 同一个路口，还剩几步？](../runs/2026-12-12_nle_budget_06/README_ZH.md)**　[18 页论文修订稿](../runs/2026-12-12_nle_budget_06/outputs/paper.pdf) · [逐局切换预算](../runs/2026-12-12_nle_budget_06/outputs/review.html) · [第五轮结果复核](../runs/2026-12-12_nle_budget_06/outputs/paired05.md)　96 局里只改预算，4B 从未在折返与探索之间切换。两批各 16 个南北目标中，改写无关的 x 轴正方向说明却全部改选西。另有三模型对照、7B 复验与固定后续策略的到达测试。

**[第五轮 · 知道自己走回原地，能脱困吗？](../runs/2026-12-12_nle_recovery_05/README_ZH.md)**　[12 页研究稿](../runs/2026-12-12_nle_recovery_05/outputs/paper.pdf) · [32 个开局逐键对照](../runs/2026-12-12_nle_recovery_05/outputs/cases.md) · [实验方案](../runs/2026-12-12_nle_recovery_05/inputs/plan.md)　明确提示下一步可走的新格，26 个有出口的局面全部走进新格。八键内到达从 4/32 增至 5/32，每次重复都提示为 6/32。第 24 层替换挽回 10 次局部选择，没有新增到达。

**[第四轮 · 换一张地图，Agent 还会绕路吗？](../runs/2026-12-12_nle_transfer_04/README_ZH.md)**　[15 问证据导航](../runs/2026-12-12_nle_transfer_04/outputs/guide.md) · [20 页研究稿](../runs/2026-12-12_nle_transfer_04/outputs/paper.pdf) · [逐题与实走](../runs/2026-12-12_nle_transfer_04/outputs/review.html)　旧题方向干预答对 91/128，新图居中 64/128，平移后 54/128。追加等格数换路、工具顺序、自然房间、重复识别、交接、探索奖励和暗门预算。

**[第三轮 · 目标没动，第一步该换方向吗？](../runs/2026-12-12_nle_detour_03/README_ZH.md)**　[13 页研究稿](../runs/2026-12-12_nle_detour_03/outputs/paper.pdf) · [逐题与双层实走](../runs/2026-12-12_nle_detour_03/outputs/review.html)　4B 绕行首步从 44/128 提高到 91/128，直行从 16/64 降到 0/64。两种策略在 8 个双层任务中都没下楼。含 3 款本地模型、组件干预、通道追试和固定观察对照。

**[第二轮 · 目标在北，模型为什么选了南？](../runs/2026-12-12_nle_factorial_02/README_ZH.md)**　[逐局查阅](../runs/2026-12-12_nle_factorial_02/outputs/review.html) · [12 页工作稿](../runs/2026-12-12_nle_factorial_02/outputs/paper.pdf)　48 个开局，每图四个目标。外部校正后两步到达从 78/192 提升到 116/192。双标记任务单独检验读出和行动。

**[真实引擎实验](../runs/2026-12-12_nle_causal_01/README_ZH.md)** · [七页研究稿](../runs/2026-12-12_nle_causal_01/outputs/paper.pdf)　64 个测试开局。内部替换使 17 次首步改对，五步内多到达的唯一一局依赖并列裁决。另有 64 个只移动目标的追试开局。

## 六篇探索文章

| 篇 | 研究问题与证据 | 结果与边界 |
|---|---|---|
| 01 | [地图翻转后会换方向吗？](../runs/2026-12-12_qwen35_4b_mirror_01/README_ZH.md) | 5/8 题正确，1/4 对两边全对。按原门槛停下，未看四份交接情境。 |
| 02 | [写出可通行方向有用吗？](../runs/2026-12-12_qwen35_4b_cues_01/README_ZH.md) | 同八张图加正确方向后 8/8。只有方向没有图也可以照填。 |
| 03 | [方向提示和地图冲突时选谁？](../runs/2026-12-12_qwen35_4b_cues_01/README_ZH.md) | 8 张图 × 3 个错方向 × 2 个位置，全跟错误方向。与第 2 篇共用 80 条，未告知冲突优先级。 |
| 04 | [谁绕开了捕兽夹？](../data/derived/replay-1031.json) · [单帧动作](../runs/2026-12-12_agent_trap/answers.jsonl) | 实局只发了目的地。保留地图符号，仅移除程序的危险记录，重放的第一步由东北变成正东。 |
| 05 | [替换换行处的激活，方向会跟着变吗？](../runs/2026-12-12_qwen35_4b_patch_01/README_ZH.md) | 第 24 层 8 次分差移动，3 次改选，1 次改成镜像图正确方向。另两次改选的基线有并列。 |
| 06 | [拦住错误提议，能多走对几步？](../runs/2026-12-12_qwen35_4b_feedback_01/README_ZH.md) | 16 张新图有 8 次首答正确。原先指向墙的 6 次收到明确反馈后全部换方向，0 次改对。 |

第 1、2、3、6 篇用本机 4B 模型和独立 dsh Agent 做字符地图题。第 4 篇使用另一次 Codex 实局的记录和离线单帧动作。第 5 篇固定首轮的工具调用前缀，读取模型内部的单次前向结果。不可把这些记录相加计算胜率。

## 历史记录

**12 月截点**　[轨迹](../data/raw/trace-1031.jsonl)截至游戏时间 1031，第 4 层，生命 44/46，尚未结束。307 条技能请求不能换算成模型调用次数。动作日志另用技能步数计数。

**撞墙后会搜索吗？**　[事件表](../data/derived/collisions.csv)中，技能只列出一个方向时，9 次受阻后有 7 次紧接搜索。列出多个方向时，16 次里有 1 次。25 次事件来自同一局的 24 个位置，方向列表还可能包含障碍。该差异支持提出[下一步问题](../protocols/search.md)，无法确定 Agent 依据哪条线索做决定。

**9 月接手**　[交接初段](../data/derived/handoff-batches.jsonl)覆盖游戏时间 3013 到 3100，涉及 29 批提交、36 条命令、58 行行动日志。接手方继承了前面的进度和路线提示，无法据此给模型排名。

**旧预试**　明确标注陷阱的一组里，[0.5B 的 A/B 分数](../runs/2026-12-12_qwen25_0p5b_trap/scores.json)在定位题上答对 16/16，避险题上 16 次都偏向 A，答对 8/16，镜像两题同时答对 0/8。题目来自同一场景的文字改写。1.5B 数值检查失败。上述结果均不足以定位内部机制。
