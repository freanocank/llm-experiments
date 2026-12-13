# 怎样从一局游戏找到对应的日志？

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README_ZH.md) / `data/`

<!-- directory-readme: v1 -->

[`sessions.csv`](sessions.csv) 收录 24 个会话的 25 段日志。9 月有一局中途换人，找 `20260911_093914` 就能看到交接前后的两段。最后一列是该段记录中角色到过的最深楼层。模型身份缺少依据时记作 `unknown`。

- [`raw/`](raw/README_ZH.md)　查当时的游戏画面和原始请求。
- [`derived/`](derived/README_ZH.md)　查碰壁后做了什么，或交接后走过哪几格。
- [`cases/`](cases/README_ZH.md)　对照两道镜像题的差别，核对单独保存的答案。

现有样本已用于设计实验。以后划分训练集和测试集时，同一局的改写和镜像题应分到一起。
