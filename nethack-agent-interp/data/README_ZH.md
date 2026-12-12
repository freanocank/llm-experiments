# 对局索引与数据分层

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[sessions.csv](sessions.csv) 按会话编号、执行段、模型、文件名、行数、状态数、起止步数和最深楼层索引 25 段日志，涉及 24 个会话编号。9 月交接前后同号分列。缺乏依据的型号保留 unknown。

- [原始记录](raw/README_ZH.md)保存游戏输出和观察快照。
- [派生数据](derived/README_ZH.md)保存按规则提取的事件和还原的序列。
- [测试材料](cases/README_ZH.md)保存输入、成对变体及独立答案。

现有样本已经看过，归入开发集。将来按整局分组，同一局的改写和镜像题始终放在同一组。
