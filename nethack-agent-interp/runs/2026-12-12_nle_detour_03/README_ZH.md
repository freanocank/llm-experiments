# 目标没动，第一步该换方向吗？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[13 页研究稿](outputs/paper.pdf) · [逐题和逐局查看](outputs/review.html) · [正文](paper.md) · [测试前方案](inputs/protocol.md) · [主统计](outputs/statistics.json) · [批次清单](run-manifest.json)

## 两分钟读完

固定玩家与目标，只改四个格子，让唯一最优首步反过来。三个模型都能从中间向量中读出 128/128 个目标方向。Qwen3.5-4B 的折外读出器还答对了 103/128 个正确首步。模型自己只答对 44/128，64 对题没有一对两边都正确。两款 Qwen2.5 甚至各自始终提交同一方向。研究范围是受约束的工具动作。

**只有在指定分布里，读出器才是有效的控制器。** 用 16 个开发家族的 64 道绕行题单独训练读出器，拿它选方向向量，在方向词前的第 24 层加入向量。首步到 91/128，净增 47，直接执行读出器也完全一样。直行题从 16/64 变成 0/64。只改无关的远端通道，读出器换了 45 次答案。开发集选出的注意力头和 MLP 联合干预没有在测试集稳定胜过对照。

**最有用的反例在第 11 页。** 在同一条最短路上，干预让 16 个楼层入口处的选择从 0 题对变成 11 题对，中途 112 个位置从 52 题对降到 32 题对。双层实走中原模型和持续干预均 0/8 到达。固定顺序的访问记忆和回溯程序到达 4/8。只在每层入口干预再切回固定搜索到达 3/8。没有把干预装进日常 Skill。

建议先看逐题页的 t00，切换原始绕行、交换远端通道、直行，再到双层实走比较 4B、搜索和最短路。页面仅在本地读取内嵌记录，不调用模型。

## 证据入口

| 要查什么 | 路径 |
|---|---|
| 试题、原消息、工具、分数、最后词元 | [题目](outputs/cases.jsonl) · [开发](outputs/dev.jsonl) · [测试](outputs/test.jsonl) · [家族效应](outputs/per_family.csv) |
| 组件和路径 | [开发选点](outputs/localize_dev_summary.json) · [独立测试](outputs/localize_test_summary.json) · [下游恢复](outputs/path_effect_summary.json) |
| 读出与对照 | [1.5B](outputs/replicate_1p5b_summary.json) · [4B](outputs/replicate_4b_summary.json) · [7B](outputs/replicate_7b_summary.json) |
| 控制器与捷径 | [全部方向注入](outputs/repair.jsonl) · [远端通道](outputs/gates_summary.json) · [混合训练](outputs/mixed.json) · [输入对照](outputs/interaction.json) |
| NLE 原生轨迹 | [单层复验](outputs/replay_checks.json) · [40 局主轨迹](outputs/long.jsonl) · [访问顺序](outputs/memory_null.json) · [沿路决策](outputs/route_probe_summary.json) · [16 局入口追试](outputs/first_only.jsonl) |

[inputs](inputs/) 存程序、方案和配置。[outputs](outputs/) 存原始决策、重放、统计与查看页。[logs](logs/) 存执行记录。根目录下的锁按阶段保留哈希与时间。开发集选点规则在测试推理前固定，选点结果只来自开发集。路径恢复、远端通道、入口和其他追试按探索性解释。没有外部预注册。旧版 Kimi 轨迹与前两轮结果没有混入统计。

## 核验与复跑

在本批次目录运行。前两条不执行大模型推理。第一条须有本机 10 份 NPZ 与 NumPy。第二条额外需要 NLE、两个本地分词环境和 Playwright Chromium。第三条只在不存在的同级目录新建批次并执行推理，需要本机权重、Metal、dsh 和 Node。复跑按顺序执行，原始运行部分阶段并行。新批次的最终核验和封存单独完成。

```bash
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
bash inputs/reproduce.sh new 2026-12-12_nle_detour_replica01
```

默认模型目录为 `~/Models`，可用 `LOCAL_MODEL_ROOT` 指定。解释器可用 `MLX_PY`、`TORCH_PY` 和 `NLE_PY` 指定。全量验证通过记录见 [full.log](logs/full.log)。首次复核期间加入补充实验命令，正在运行的 shell 读到脚本修改后的半行并退出，原始记录留在 [check_interrupted.log](logs/check_interrupted.log)。随后从头验证通过，未覆盖推理数据。论文可用 `python3 -B inputs/render_paper.py` 从正文排版，封存后请在副本中重排。

[第一轮](../2026-12-12_nle_causal_01/README_ZH.md) · [第二轮](../2026-12-12_nle_factorial_02/README_ZH.md) · [六篇探索文章的证据索引](../../reports/README_ZH.md)
