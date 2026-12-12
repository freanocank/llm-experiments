# 按研究顺序排列的 15 个问题

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**[第十至十二轮 · 实验核对单](../reports/2026-12-12_studies_10_12.md)**　[固定激活干预](../runs/2026-12-12_nle_causal_10/README_ZH.md) · [两步实走](../runs/2026-12-12_nle_arrival_11/README_ZH.md) · [直角目标读出](../runs/2026-12-12_nle_readout_12/README_ZH.md) · [等长坐标表](../runs/2026-12-12_nle_readout_12/outputs/coord_check.md)　48 个新开局，384 局两步任务。差分读出提高了带方向句的首步正确数，固定增量没有恢复实际到达。

**[第九轮 · 目标还会影响方向分数吗？](../runs/2026-12-12_nle_confirm_09/README_ZH.md)**　[新开局复验](../runs/2026-12-12_nle_confirm_09/outputs/results.md) · [同图互换 A/B](../runs/2026-12-12_nle_confirm_09/outputs/swap.md)　24 间新房里，4B 改等义说明换向 47/48，改目标换向 5/48。两项预设检验均通过。另做同图对照，目标分差有变化，但 96 次动作只有 2 次正确。

**[第八轮 · 改目标还是改方向词？](../runs/2026-12-12_nle_decisions_08/README_ZH.md)**　[实验核对表](../runs/2026-12-12_nle_decisions_08/outputs/observations.md) · [预设检验](../runs/2026-12-12_nle_decisions_08/outputs/primary.md) · [三模型同输入](../runs/2026-12-12_nle_decisions_08/outputs/matched.md)　96 个新开局，两项预设净损失检验均未过线。其中 24 间 A/B 房间里，4B 改目标时换向 5/48 次，改无关方向词时换向 46/48 次。保留逐局回执与干预对照。

**[第七轮 · 同一句坐标说明，什么时候会把模型带偏？](../runs/2026-12-12_nle_context_07/README_ZH.md)**　[9 页论文](../runs/2026-12-12_nle_context_07/outputs/paper.pdf) · [逐局对照](../runs/2026-12-12_nle_context_07/outputs/review.html) · [文献对照](../runs/2026-12-12_nle_context_07/outputs/related.md)　48 个新开局，未见预设的中间增强。36 个南北目标中，等义改写让 35 局换向。后 30 局把 y 轴说明放在前面，单词改写只让 6 局换向，却都失去到达机会，其中 4 局涉及并列。

**[第六轮 · 同一个路口，还剩几步？](../runs/2026-12-12_nle_budget_06/README_ZH.md)**　[18 页论文修订稿](../runs/2026-12-12_nle_budget_06/outputs/paper.pdf) · [逐局切换预算](../runs/2026-12-12_nle_budget_06/outputs/review.html) · [第五轮结果复核](../runs/2026-12-12_nle_budget_06/outputs/paired05.md)　96 局里只改预算，4B 从未在折返与探索之间切换。两批各 16 个南北目标中，改写无关的 x 轴正方向说明却全部改选西。另有三模型对照、7B 复验与固定后续策略的到达测试。

**[第五轮 · 知道自己走回原地，能脱困吗？](../runs/2026-12-12_nle_recovery_05/README_ZH.md)**　[12 页研究稿](../runs/2026-12-12_nle_recovery_05/outputs/paper.pdf) · [32 个开局逐键对照](../runs/2026-12-12_nle_recovery_05/outputs/cases.md) · [实验方案](../runs/2026-12-12_nle_recovery_05/inputs/plan.md)　明确提示下一步可走的新格，26 个有出口的局面全部走进新格。八键内到达从 4/32 增至 5/32，每次重复都提示为 6/32。第 24 层替换挽回 10 次局部选择，没有新增到达。

**[第四轮 · 换一张地图，Agent 还会绕路吗？](../runs/2026-12-12_nle_transfer_04/README_ZH.md)**　[15 问证据导航](../runs/2026-12-12_nle_transfer_04/outputs/guide.md) · [20 页研究稿](../runs/2026-12-12_nle_transfer_04/outputs/paper.pdf) · [逐题与实走](../runs/2026-12-12_nle_transfer_04/outputs/review.html)　旧题方向干预答对 91/128，新图居中 64/128，平移后 54/128。追加等格数换路、工具顺序、自然房间、重复识别、交接、探索奖励和暗门预算。

**[第一轮结果](../runs/2026-12-12_qwen35_4b_mirror_01/README_ZH.md)**　8 次合法，5 次方向正确，1/4 对全对，未进入交接测试。

这 15 个问题是长期选题池。首组[六篇文章](../reports/README_ZH.md)聚焦单步选择、工具线索和局部内部干预。完整的[搜索实验草案](search.md)保留供后续评估。

| 阶段 | 研究问题 |
|---|---|
| 读图 | 01 能读懂字符地图吗？ 02 镜像出口会让动作随之翻转吗？ 03 模型内部能否读出空间布局？ |
| 决策 | 04 碰壁后，什么使 Agent 从行走转向搜索？ 05 哪些层对这一切换有因果作用？ 06 能指出危险却避不开吗？ |
| 记忆 | 07 能记住陷阱位置吗？ 08 能察觉自己在兜圈吗？ 09 上次死亡的反馈会改变下一局吗？ |
| Agent 框架 | 10 技能建议改变多少决策？ 11 工具提示与地图冲突时听谁的？ 12 模型规模和运行框架如何相互影响？ 13 交接时，是哪些信息改变了路线？ |
| 泛化 | 14 干预能调节谨慎与探索的取舍吗？ 15 换地图、延长对局后效果还在吗？ |
