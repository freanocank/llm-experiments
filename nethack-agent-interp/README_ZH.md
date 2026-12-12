# NetHack Agent 如何决定下一步？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**[第十至十二轮 · 实验核对单](reports/2026-12-12_studies_10_12.md)**　[固定激活干预](runs/2026-12-12_nle_causal_10/README_ZH.md) · [两步实走](runs/2026-12-12_nle_arrival_11/README_ZH.md) · [直角目标读出](runs/2026-12-12_nle_readout_12/README_ZH.md) · [等长坐标表](runs/2026-12-12_nle_readout_12/outputs/coord_check.md)　48 个新开局，384 局两步任务。差分读出提高了带方向句的首步正确数，固定增量没有恢复实际到达。

**[第九轮 · 目标还会影响方向分数吗？](runs/2026-12-12_nle_confirm_09/README_ZH.md)**　[新开局复验](runs/2026-12-12_nle_confirm_09/outputs/results.md) · [同图互换 A/B](runs/2026-12-12_nle_confirm_09/outputs/swap.md)　24 间新房里，4B 改等义说明换向 47/48，改目标换向 5/48。两项预设检验均通过。另做同图对照，目标分差有变化，但 96 次动作只有 2 次正确。

**[第八轮 · 改目标还是改方向词？](runs/2026-12-12_nle_decisions_08/README_ZH.md)**　[实验核对表](runs/2026-12-12_nle_decisions_08/outputs/observations.md) · [预设检验](runs/2026-12-12_nle_decisions_08/outputs/primary.md) · [三模型同输入](runs/2026-12-12_nle_decisions_08/outputs/matched.md)　96 个新开局，两项预设净损失检验均未过线。其中 24 间 A/B 房间里，4B 改目标时换向 5/48 次，改无关方向词时换向 46/48 次。保留逐局回执与干预对照。

**[第七轮 · 同一句坐标说明，什么时候会把模型带偏？](runs/2026-12-12_nle_context_07/README_ZH.md)**　[9 页论文](runs/2026-12-12_nle_context_07/outputs/paper.pdf) · [逐局对照](runs/2026-12-12_nle_context_07/outputs/review.html) · [文献对照](runs/2026-12-12_nle_context_07/outputs/related.md)　48 个新开局，未见预设的中间增强。36 个南北目标中，等义改写让 35 局换向。后 30 局把 y 轴说明放在前面，单词改写只让 6 局换向，却都失去到达机会，其中 4 局涉及并列。

**[第六轮 · 同一个路口，还剩几步？](runs/2026-12-12_nle_budget_06/README_ZH.md)**　[18 页论文修订稿](runs/2026-12-12_nle_budget_06/outputs/paper.pdf) · [逐局切换预算](runs/2026-12-12_nle_budget_06/outputs/review.html) · [第五轮结果复核](runs/2026-12-12_nle_budget_06/outputs/paired05.md)　96 局里只改预算，4B 从未在折返与探索之间切换。两批各 16 个南北目标中，改写无关的 x 轴正方向说明却全部改选西。另有三模型对照、7B 复验与固定后续策略的到达测试。

**[第五轮 · 知道自己走回原地，能脱困吗？](runs/2026-12-12_nle_recovery_05/README_ZH.md)**　[12 页研究稿](runs/2026-12-12_nle_recovery_05/outputs/paper.pdf) · [32 个开局逐键对照](runs/2026-12-12_nle_recovery_05/outputs/cases.md) · [实验方案](runs/2026-12-12_nle_recovery_05/inputs/plan.md)　明确提示下一步可走的新格，26 个有出口的局面全部走进新格。八键内到达从 4/32 增至 5/32，每次重复都提示为 6/32。第 24 层替换挽回 10 次局部选择，没有新增到达。

**[第四轮 · 换一张地图，Agent 还会绕路吗？](runs/2026-12-12_nle_transfer_04/README_ZH.md)**　[15 问证据导航](runs/2026-12-12_nle_transfer_04/outputs/guide.md) · [20 页研究稿](runs/2026-12-12_nle_transfer_04/outputs/paper.pdf) · [逐题与实走](runs/2026-12-12_nle_transfer_04/outputs/review.html)　旧题方向干预答对 91/128，新图居中 64/128，平移后 54/128。追加等格数换路、工具顺序、自然房间、重复识别、交接、探索奖励和暗门预算。

**[第三轮 · 目标没动，第一步该换方向吗？](runs/2026-12-12_nle_detour_03/README_ZH.md)**　[13 页研究稿](runs/2026-12-12_nle_detour_03/outputs/paper.pdf) · [逐题与双层实走](runs/2026-12-12_nle_detour_03/outputs/review.html)　4B 绕行首步从 44/128 提高到 91/128，直行从 16/64 降到 0/64。两种策略在 8 个双层任务中都没下楼。含 3 款本地模型、组件干预、通道追试和固定观察对照。

**[第二轮 · 目标在北，模型为什么选了南？](runs/2026-12-12_nle_factorial_02/README_ZH.md)**　[逐局查阅](runs/2026-12-12_nle_factorial_02/outputs/review.html) · [12 页工作稿](runs/2026-12-12_nle_factorial_02/outputs/paper.pdf)　48 个开局，每图四个目标。外部校正后两步到达从 78/192 提升到 116/192。双标记任务单独检验读出和行动。

**[真实引擎实验](runs/2026-12-12_nle_causal_01/README_ZH.md)** · [七页研究稿](runs/2026-12-12_nle_causal_01/outputs/paper.pdf)　64 个测试开局。内部替换使 17 次首步改对，五步内多到达的唯一一局依赖并列裁决。另有 64 个只移动目标的追试开局。

**[第一轮结果](runs/2026-12-12_qwen35_4b_mirror_01/README_ZH.md)**　8 次合法，5 次方向正确，1/4 对全对，未进入交接测试。

六篇探索文章提出假设，后续实验用新开局和独立对照检验。历史结果与新样本分开计数。

[六篇文章的证据索引](reports/README_ZH.md)涵盖地图、文字提示、寻路程序、内部替换与工具反馈。新测试使用独立批次，没有改动首轮的停止条件。

先读[已有发现和局限](reports/README_ZH.md)，再看[轻量预试](configs/README_ZH.md)和[按研究顺序排列的 15 个问题](protocols/README_ZH.md)。[状态表](status.json)区分未完局、历史预试、四个文章批次与后续研究。

| 入口 | 内容 |
|---|---|
| [数据](data/README_ZH.md) | 对局索引、原始观察、派生表、待测题目 |
| [运行批次](runs/README_ZH.md) | 每次运行的输入、输出或失败原因 |
| [历史版本](frozen/README_ZH.md) | 当时的技能代码、计分方法和计划 |
| [来源清单](inventory.json) | 57 份导入文件的来源和 SHA-256 校验值 |
| [核验脚本](scripts/README_ZH.md) | 离线重算事件、核对轨迹和镜像题 |

在本目录用 Python 3.10 及以上执行 `python3 -B scripts/verify.py` 即可核验，无需加载模型。
