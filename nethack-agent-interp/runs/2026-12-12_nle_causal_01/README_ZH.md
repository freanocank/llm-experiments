# 谁在决定下一步？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[七页研究稿](outputs/paper.pdf) · [可编辑正文](paper.md) · [冻结方案](inputs/protocol.md) · [主要统计](outputs/statistics.json) · [运行清单](run-manifest.json)

**已完成并复核。** 主问题是内部替换引发的分数变化能否传递到真实游戏结果。64 个测试开局中，错误提示下替换单个残差向量后，64 个目标分差上升，17 个首步改对。五步内到达从 17 增至 18，唯一增益 t08 来自并列处理。没有检测到可靠的到达率改善。研究只覆盖短程子任务。

## 证据与顺序

| 入口 | 内容 |
|---|---|
| [inputs](inputs/) | 引擎、Agent、本地模型、四种方向评分、干预与重放代码。见 [复跑脚本](inputs/reproduce.sh) |
| [主锁](freeze.json) · [轨迹锁](routes-lock.json) · [追试锁](adjacent-lock.json) | 主方案在测试集推理前锁定。轨迹代码运行前另锁。追试是在观察首步选择后锁定 |
| [outputs](outputs/) | 原始观测、词元、向量指纹、游戏轨迹、统计与研究稿 |
| [logs](logs/) | 各阶段的本地运行记录。两条只读校验可在命令行重新运行 |

- [开局](outputs/fixtures.jsonl) 与 [排除清单](outputs/exclusions.jsonl) 通过 [NLE 检查](outputs/engine_checks.json)。d00 至 d07 是开发题。t00 至 t63 是主测试。
- [模型提议](outputs/policy.jsonl) 以 id 和 condition 标识。[自由生成检查](outputs/free.jsonl) 只覆盖前 16 个测试开局。[第二模型](outputs/replica_summary.json) 只读相同输入，不参与游戏执行。
- [激活替换](outputs/patch.jsonl) 以 id、recipient、kind 标识。原始输出只保存向量哈希和模长，没有保存全部向量。[补充分析](outputs/patch_summary.json) 的重抽样种子与主表不同，报告以主表为准。
- 从 [逻辑条件](outputs/branches.jsonl) 的 id 和 first 查找 [实际路径](outputs/paths.jsonl)。多条件可能指向同一路径。每条路径从第二步起按 continuations 哈希关联 [后续 Agent 调用](outputs/continuations.jsonl)。[脚本控制](outputs/scripted.jsonl) 单列。
- [并列敏感性](outputs/sensitivity.json) 是事后分析。[相邻目标追试](outputs/adjacent_summary.json) 另用 64 个开局。两者均不追加主检验。

## 运行与复核

在本目录执行。首条不加载权重，需要 Python 3.11+、NumPy 与 SciPy。第二条额外使用本机 NLE 及两套分词器，重新筛选并核验所有路径。第三条只在需要完整重新推理时执行，示例 ID 必须是尚未占用的新编号。

```bash
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
bash inputs/reproduce.sh new 2026-12-12_nle_causal_02
```

解释器可通过 MLX_PYTHON、NLE_PYTHON 和 TORCH_PYTHON 指定。模型根目录使用 LOCAL_MODEL_ROOT，默认 ~/Models。完整复跑需要 Metal、Node、dsh、[主模型配置](inputs/config.json)对应权重、[第二模型](outputs/replica_summary.json)对应权重，以及同级镜像预试目录。原始运行中各阶段有并发，复跑脚本按顺序执行。新批次保留运行中状态，待独立复核与生成清单后归档。权重、虚拟环境与系统依赖不随批次分发。正文排版使用 markdown-it-py、Playwright 和本机中文字体。不要在已封存批次覆盖打印件。
