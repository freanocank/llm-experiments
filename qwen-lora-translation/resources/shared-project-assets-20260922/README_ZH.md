# 共享项目资料（实验版）

[English](README.md) | 中文

<!-- directory-readme: v1 -->

17项候选用语与3条保守风格约定，仅根据1006条SFT训练数据整理。它是本次实验共用的约定表，不冒充项目组已审核术语表；保留语料中出现的变体。不在prompt中加入整句示例。

条件1的六个系统收到内容、顺序、长度完全一致的资料。条件0和训练prompt保持不变。未用valid／test答案制作资料。出现次数只表示表面共现，不当作术语准确率。

- [manifest.json](manifest.json) — 来源分集与文件哈希。
- [prompt_suffix.txt](prompt_suffix.txt) — 统一提供给模型的资料全文。
- `glossary.local.json` — 候选变体、依据ID和未包含所列译法的记录。
- `evidence.local.json` — 训练集依据及暂不采用的歧义词项。
- [prepare_shared_project_assets.py](prepare_shared_project_assets.py) — 冻结处理代码。

[上一级](../README_ZH.md)
