# 同一句坐标说明，什么时候会把模型带偏？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[9 页论文工作稿](outputs/paper.pdf) · [逐局对照页](outputs/review.html) · [可检索正文](paper.md) · [文献对照](outputs/related.md) · [主检验](outputs/primary.md) · [批次清单](run-manifest.json)

**先看第 5 至 7 页。** 本地 4 位 Qwen3.5-4B 经 dsh 为 NetHack 的 48 个筛选开局提议首步。南北目标不需要横坐标来区分走法。固定原有语序，给出的三项线索从全隐藏变成全提供后，改一个方向词引起的平均西向分差变化从 4.438 降至 3.056，换向却从 6/36 升到 36/36。两个中间档均未超过两端。只给新旧标记时有局部高点，不能直接推广到另外两种线索或训练中的数据配比。

**再看正确的两句说明。** 原顺序下，写“向东 x 增加”时 0/36 选西，等义的“向西 x 减少”却有 35/36 选西。看到前 6 局的语序差异后，追加采集 30 局先 y 后 x 的回答。单词改写从原顺序 30 局换向变为 6 局换向，恰好这 6 局都失去到达机会，4 局涉及并列。所有 24 种固定并列规则下均有 6 至 8 局损失。只留出倒序条件，原序回答已知。

## 两个可以直接检查的开局

- [逐局页](outputs/review.html) 选 c14。保留“原句与改词 · 等长”，在“地图与历史”和“全部提供”之间切换。两个条件的西向分差变化都是 3.125，前者两次都走对，后者两次都走错。
- 选 c25，给全部线索，选“先写 y 轴 · 开头”。改写后北向超过正确的南向。c25 和 c37 在所有并列规则下都失去机会。展开下方可直接检查两次送入的用户消息。四向最短总步数均由游戏引擎实走核实。

## 核对证据

| 问题 | 资料 |
|---|---|
| 为什么接着第六轮做 | [相同局面的预算和坐标复核](outputs/prior.md) · [旧批次](../2026-12-12_nle_budget_06/README_ZH.md) |
| 怎样选局和采集 | [先定方案](inputs/plan.md) · [候选及四向路线](outputs/wild_seeds.json) · [原始提示、分词、O17 分数与回执](outputs/calls.jsonl) |
| 三种线索分别怎样影响结果 | [统计与分层](outputs/primary.md) · [逐局数据](outputs/primary.json) · [独立解码与重算](logs/independent.log) |
| 坐标冲突、顺序、位置与并列 | [等义与反向](outputs/meaning.json) · [位置和语序](outputs/placement.json) · [追加预测](inputs/order_plan.md) · [后续复核](outputs/order.json) · [并列规则](outputs/ties.json) |
| 内部替换能改变什么 | [第 12、24、32 层](outputs/patch.json) · [每次操作](outputs/swaps.jsonl) · [替换实现](inputs/patch.py) |

## 复核和重跑

本目录的 inputs 保存程序、配置和方案，outputs 保存证据、统计与论文，logs 保存操作记录。主实验与删段对照 648 个不同输入，位置实验新增 144 个，措辞实验新增 96 个，后续语序实验新增 120 个，总计 1,008 个。先做了主实验，再陆续追加了探索对照，部分采集并行。开局、输入、语序对照均有各阶段的本机锁定记录。最初分词预检把两条不同轴的改词位置误设为相同，已在任何模型回答之前按轴修正，保留错误日志。主方案未公开预注册。

- 在当前目录运行 `bash inputs/reproduce.sh verify` 可从记录重算，无需模型推理。需要 Python、NumPy、第四至六轮的依赖文件和本机附件索引里的 residuals.npz。张量包含 144 个 BF16 向量，不随常规 Git 文件传输。
- `bash inputs/reproduce.sh full` 另从头筛查 8,494 个候选，验证本机权重、模板、词元和离线浏览器交互。两种检查均通过，见 [完整日志](logs/full.log)。`python3 -B inputs/audit_archive.py` 核对文件摘要和上游依赖。全部在本地完成，未调用付费服务。
- `bash inputs/reproduce.sh new 2026-12-12_nle_context_repeat01` 从零采集到尚不存在的同级目录。它要求本机 dsh、Node、MLX、Metal、NLE 1.3.0、Playwright Chromium、配置中指定的权重以及旧批次，支持 LOCAL_MODEL_ROOT、NLE_PY 和 MLX_PY。未另跑第二份全量推理。手写论文与文献说明留在原始批次。渲染脚本只在副本上运行。

本轮固定工具前缀，只测下一方向和参考路线可达性。没有完整自主通关、微调或新模型横向比较。局面筛选很严，隐藏地图后多个开局会共用同一个输入。

[专题入口](../../README_ZH.md) · [各轮研究与六篇文章](../../reports/README_ZH.md)
