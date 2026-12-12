# 相关工作与本研究能回答的问题

**只剩两步时，向北折返才能到达。多给两步后，先探索一格也来得及。** 在同一张地图上，怎样判断模型是理解了这项取舍，还是一直偏好某个方向？第五轮从模型自主行走中发现冲突，第六轮用脚本构造两键历史，让每个开局都有一次紧预算与一次宽预算。这样可以在同一位置分别检验模型对数字的反应、所选方向是否保留到达机会，以及它随后能否自己走到终点。

## 从 NetHack 问答到实际行动

**[1] NetPlay 的动作单位。** Dominik Jeurissen、Diego Perez-Liebana、Jeremy Gow、Duygu Cakmak、James Kwan，2024。[Playing NetHack with LLMs: Potential & Limitations as Zero-Shot Agents](https://arxiv.org/html/2403.00690v1)，第 III-B、III-C、IV-B、IV-C 节。NetPlay 让模型选择预设技能，执行中跟踪事件，并分别测试完整游戏与具体情境。这里把一次提案限制在四个正交方向，程序接管后按了哪些键也单独记录。两种设置下的单次决策覆盖不同长度的行动。

**[2] 问答与行动的差距已有直接先例。** Davide Paglieri 等，2024，2025 年修订。[BALROG: Benchmarking Agentic LLM and VLM Reasoning On Games](https://arxiv.org/html/2411.13543v2)，附录 F.2、F.5，表 16。作者比较 NetHack 知识问卷与游戏中的相应行为，未遇到相关情境的条目另记。第五轮让同一条自主坐标记录同时进入判断题和方向决策。回答正确只说明模型在该问法下能识别重复，不能代替行动成绩。八键到达率也不能换算成 BALROG 依据地牢深度及角色经验等级估算的进度。

**[3] 局部改进与游戏进度需要分别报告。** Jonathan Liu、Alex L. Zhang、Seth Karten，2026。[NetHack+: A Configurable Environment for Long-Horizon Agent Research](https://arxiv.org/html/2612.06161v1)，第 3、5.1 节，表 5。该研究对比按需提供地图与每轮更新地图，后者分别采用 ASCII 或 JSON。局部误操作减少，综合进度指标只小幅变化。第六轮在坐标和新格标志均可见时移除字符网格，所估计的是这份额外地图的作用，无法据此替两种地图格式排序。去图同时改变输入长度与可用地形信息。

## 剩余步数如何改变选择

**[4] 区分任务时限与训练截断。** Fabio Pardo、Arash Tavakoli、Vitaly Levdik、Petar Kormushev，2018。[Time Limits in Reinforcement Learning](https://proceedings.mlr.press/v80/pardo18a.html)，ICML，第 2 节。若任务目标本身受固定时限约束，只看物理位置可能混淆剩余时间不同的决策。第六轮两种预算共用相同的两键前缀，无法仅按历史长度区分。只改一位数字可测该提示的行为效应。原论文研究强化学习，不能据此推定未经训练的语言模型一定会利用倒计时。

**[5] 失败前缀从何而来影响结论。** Esmail Gumaan，2026。[Feedback That Backfires in Games: Do LLM Players Repeat the Move They Just Watched Fail?](https://arxiv.org/html/2610.30205v1)，第 3.4、5、6、12 节。作者在推箱子、四子棋和黑白棋中发现，记录一次失败后，模型再次给出该动作的概率变化取决于所测动作原本有多受偏好。人为扰动与模型自身失误可呈现不同方向。第五轮观察自主轨迹，第六轮刻意统一历史，两批应分开报告。走回旧位置有时是最短路径的一部分，也可能是有效选择。

## 内部干预能证明到哪里

**[6] 通用语言模型在博弈中已有内部干预研究。** Paraskevas V. Lekeas、Giorgos Stamatopoulos，2026。[How a Cooperative-Override Circuit Suppresses Nash Play in Large Language Models](https://arxiv.org/html/2604.27167v4)，第 5 至 7 节。作者在双人博弈中分别考察对手历史的可读性、残差方向干预及提示措辞变化。本文考察单人导航中的同图预算选择。读出历史、改变下一词的分数与成功到达分别需要证据。两类实验不能互相证明存在相同内部机制。

**[7] 激活替换的结果依赖对照和度量。** Fred Zhang、Neel Nanda，2023，2024 年修订。[Towards Best Practices of Activation Patching in Language Models: Metrics and Methods](https://arxiv.org/html/2309.16042v2)，第 3、4、6 节。作者展示了不同输入扰动和输出度量怎样影响组件定位。本文在固定工具前缀的最后一个词元 O16 双向交换整层残差，读取下一词元 O17 的方向分差和实际改选。整条向量同时携带多种信息，替换有效只支持该位置上的状态在指定对照中能改变输出，无法据此定位独立的预算计算模块。

## 论文中应保留的判别标准

| 观察量 | 支持的判断 | 仍需独立检验的内容 |
|---|---|---|
| 只换预算数字，方向分差改变 | 该输入对当前分数有影响 | 是否改选，能否在不同距离下根据同一个数字作出不同选择 |
| 同图紧时折返，宽时进新格 | 两个首步都符合任务给定的优先顺序 | 宽时折返同样能到达，不能把未探索直接记作到达失败 |
| 按下第一键后，最短路程序仍来得及到达 | 这一步保留了机会 | 模型能否在余下按键内自主到达 |
| 外部给出各方向可达标记后成绩改善 | 模型能使用外部计算的规划结果 | 能否只根据地图与数字自行算出可达性 |

这组研究把内部状态、实际按键和后续结果对应到同一开局。所测范围限于定制的短程导航，不能估计完整 NetHack 对局的胜率。上列为与问题直接相关的研究，按所引版本核对至 2026 年 12 月 12 日，未作穷尽性检索，预印本以链接版本为准。
