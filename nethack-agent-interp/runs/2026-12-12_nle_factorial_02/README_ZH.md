# 目标在北，模型为什么选了南？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**[逐局查阅](outputs/review.html)** · [12 页工作稿](outputs/paper.pdf) · [可编辑正文](paper.md) · [逐题表](outputs/per_goal.csv) · [逐图表](outputs/per_map.csv) · [主统计](outputs/statistics.json)

在同一张图内把目标放在北、东、南、西四个方向，按开局分组。单目标时，第 24 层的折外线性读出为 192/192，模型首步为 80/192。双标记时，保持地图不变并切换指令，读出器有 148/192 对两次都答对，模型只有 5/192 对。用 12 张开发图估计方向均分，执行前扣除，真实两步到达由 78 增至 116。此项改动属于外部程序，读出器不接管游戏。

## 建议的复核顺序

1. 打开[查阅页](outputs/review.html)，选择 t00 向北。在“原始选择”和“外部校正”之间切换。模型首选南，校正后转向北。第二步读数对应第一步之后的真实画面。
2. 在“双标记”里切换去 G 与去 X。展开任务文本可见，地图不变，指令只替换一个词元。定位标记、读出目标与提交动作分开记录。
3. 看“视窗”。偏移时，目标相对玩家与相对画面中心的方位互相垂直。对照[跨视角读出](outputs/camera_probe.json)。
4. 在“内部替换”里对比完整向量、三维读出子空间、剩余分量、同目标异图和随机扰动。干预改变的是首步方向分数，没有宣称它提高了两步到达率。

## 资料分层

| 入口 | 内容 |
|---|---|
| [inputs](inputs/) | 全部实验代码、中文实际提示构造、模型身份、[主方案](inputs/protocol.md)、三个机制与稳健性追试方案以及[视角方案](inputs/camera-plan.md) |
| [主锁](freeze.json) · [执行](execute-lock.json) · [替换](transfer-lock.json) · [探针](probe-lock.json) | 主协议在测试模型推理前本地锁定。其余脚本在各自执行前锁定，未做公开预注册 |
| [开发集抽样](robustness-lock.json) · [子空间方案](subspace-plan-lock.json)和[代码](subspace-lock.json) · [跨任务方案](binding-probe-plan-lock.json)和[代码](binding-probe-lock.json) · [视角](camera-lock.json) | 探索性分析另计。两步交叉重组与房间模板排查属于事后分析 |
| [outputs](outputs/) | 实际模型输入、方向分数、轨迹、三份本地张量、统计与报告 |
| [logs](logs/) · [清单](run-manifest.json) | 各推理阶段记录、环境版本与 SHA-256 文件指纹 |

## 从结论追溯原始行

- [开局](outputs/maps.jsonl)与[排除清单](outputs/sample_exclusions.jsonl)来自真实引擎。开发 d00–d11，测试 t00–t47。测试样本为 48 张地图，不能把 192 个目标版本视作独立地图。
- [主要输入](outputs/neutral.jsonl)以 id 和 goal 连接[紧凑图](outputs/compact.jsonl)、[自由生成](outputs/free.jsonl)和[视角追试](outputs/camera.jsonl)。[交叉提示](outputs/factorial.jsonl)再加 hint。[双标记](outputs/binding.jsonl)的 goal 是指定目标方向，同屏配对应将 X 条件的 goal 反向后与 G 条件对齐。
- [次步](outputs/steps.jsonl)按 id、goal、first 对齐。[常数](outputs/calibration.json)完全由 [dev](outputs/dev.jsonl) 计算。按 id、goal、arm 将[执行请求](outputs/commands.jsonl)连接到[真实执行](outputs/executions.jsonl)。[完整穷举](outputs/feasibility.jsonl)按 id、goal、actions 核对。
- [内部干预](outputs/transfer.jsonl)与[子空间干预](outputs/subspace.jsonl)再加 kind 字段。[单目标](outputs/probe.json)、[双标记](outputs/binding_probe.json)、[视角](outputs/camera_probe.json)给出折外预测。
- [重抽样](outputs/robustness.json)、[混合重放](outputs/decomposition.json)和[模板排查](outputs/layout_check.json)供复核。正文的主检验固定为四项。不同模板的敏感性与控制结果只作描述。

## 运行

在批次目录执行。前两条不运行语言模型。第一条需要本机三份向量、NumPy 与 SciPy。第二条额外用 NLE 1.3.0 和主模型分词器重新生成候选与实际轨迹。第三条为离线页面验收，需 Playwright Chromium。最后一条在全新同级目录重新推理，示例 ID 必须未被占用。

```bash
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
python3 -B inputs/check_review.py
bash inputs/reproduce.sh new 2026-12-12_nle_factorial_03
```

指定 MLX_PYTHON、NLE_PYTHON 和 LOCAL_MODEL_ROOT 即可切换路径。完整复跑使用本机 Metal、Node、dsh 与 [4B 权重](inputs/config.json)。另需 [01 批次](../2026-12-12_nle_causal_01/README_ZH.md)的 fixtures.jsonl 和 adjacent_maps.jsonl 完成历史去重。原次有并发阶段，复跑按顺序执行。新批次不套用旧研究稿，待审阅后另行归档。向量按 little-endian uint16 保存 bfloat16 原始位，保存在本地，不随 Git 分发。报告排版依赖 markdown-it-py、Playwright 及中文字体。
