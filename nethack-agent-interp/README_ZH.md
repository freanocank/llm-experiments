# NetHack 里，模型到底跟着什么走？

[English](README.md) | [中文](README_ZH.md) · [仓库首页](../.project/README_ZH.md) · `nethack-agent-interp/`

<!-- directory-readme: v1 -->

把目标从 A 换成 B，和换个说法解释同一条坐标规则，哪一种更容易让 Qwen3.5-4B 改变第一步？

在 [24 间房](runs/2026-12-12_nle_confirm_09/README_ZH.md)里，**改写坐标说明时有 47/48 次换向，只换目标时有 5/48 次换向**。每间房各做两次比较。换方向也可能是从一个错误换到另一个错误。

## 项目目录

- **看结果**　[`reports/`](reports/README_ZH.md) 把问题和证据对在一起。[`runs/`](runs/README_ZH.md) 收录十二轮引擎实验和早期试跑。想对照第一步和实际落点，先看第 9 至 12 轮。
- **查地图与行动**　[`data/`](data/README_ZH.md) 有游戏画面、工具请求、测试题和[历史对局索引](data/sessions.csv)。
- **看原计划**　[`protocols/`](protocols/README_ZH.md) 列出十五个研究问题，[`configs/`](configs/README_ZH.md) 解释方向预试为何止于八题。
- **复核旧对局**　[`scripts/`](scripts/README_ZH.md) 说明怎样离线检查轨迹，[`frozen/`](frozen/README_ZH.md) 存放当时的技能版本。

## 一个房间里的六次选择

房间 v00 里，A 在正北，B 在正南。每次都从同一位置出发，表中是模型选的第一步。

| 地图旁的说明 | 让它去 A | 让它去 B |
|---|---|---|
| 向东 x 增加 | 东 | 东 |
| 向西 x 减少 | 西 | 西 |
| 地点用字母标记 | 北 | 南 |

前两句描述同一套坐标。模型从选东改成了选西，四次都没朝目标走。换成介绍字母标记的句子，它才分别选了北和南。

## 分数、第一步和实际落点

- **模型注意到目标变了吗？** 问 A 和问 B 时，北与南的分数排序会变，东却仍可能排第一。[在同一张图上互换 A、B](runs/2026-12-12_nle_confirm_09/outputs/swap.md)可以排查它是否偏爱某个字母。
- **能让它走对第一步吗？** [第十轮](runs/2026-12-12_nle_causal_10/README_ZH.md)给第 24 层加上一个固定向量。192 次选择里，走对的从 3 次增至 31 次，朝相反方向走的也从 0 次增至 17 次。
- **两步后到了吗？** [第十一轮](runs/2026-12-12_nle_arrival_11/README_ZH.md)在同一批房间换用新提示。加上这个向量试了 48 次，打乱向量分量后又试了 48 次，两组都没有到达目标。
- **换一种布局呢？** [第十二轮](runs/2026-12-12_nle_readout_12/README_ZH.md)把目标从相对两侧改到相邻两侧。事后比较两次请求的分数，正确方向从 106/384 增至 194/384。另做的[引擎实走](runs/2026-12-12_nle_readout_12/outputs/coord_check.md)中，给出正确坐标表时，角色两步后站到目标格的有 22/48 次。

[`status.json`](status.json) 记录各轮状态，[`inventory.json`](inventory.json) 列出导入文件的校验值。
