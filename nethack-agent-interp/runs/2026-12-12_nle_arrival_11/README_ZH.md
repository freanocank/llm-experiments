# 第十一轮 · 首步正确之后能否真的走到？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[结果表](outputs/outcomes.md) · [本地方案](inputs/plan.md) · [引擎记录](outputs/enacted.jsonl) · [清单](run-manifest.json)

第十轮新模板中，两个方向标记分别显示为 C、D，文件内部沿用 A、B。复用同一批 24 间房，每间两问，五种策略，共 240 局。每步用移动后的观察重新调用一次本地 dsh，首步错误也执行第二步。游戏目标是实验者放在地板上的位置，第二步结束后的引擎坐标用于判分。

**第 24 层固定增量只纠正了 2 次首步，两次都没有到达。** 增量与等范数置换最终都是 0/48，24 间全为零差，依方案记 p=1。无方位的等长句到达 15/48。在中性句下同时明确给出 C 和 D 的相对坐标，到达 41/48，17/24 间两个目标都到达。坐标表改变了信息和提示长度，不能拆开解释。此对照只作描述。

- [首步后的 96 份观察](outputs/routes.jsonl)来自真实引擎的 384 种两步分支。按固定种子离线准备状态树，用每次首步动作选择第二次观察。引擎另从头执行 240 局，逐局核对中间画面和终点，再独立重放。没有让模型看到动作的未来结果。
- [480 次 dsh 提案](outputs/episodes.jsonl)覆盖 293 个不同输入，在同房内对完全相同的问题复用确定性前向。O1–O16 是固定工具前缀，O16 干预后读取 O17。192 份与第十轮相同的首步分数和动作全部一致。首步和第二步均使用同一策略，没有持久化跨步记忆。
- `inputs/` 为方案、环境、Agent 和核验代码。`outputs/` 含原始回执与判分、本地激活向量和引擎记录。`logs/` 记录采集与验证。
- 在本批目录运行 `bash inputs/reproduce.sh verify` 免模型重算，`bash inputs/reproduce.sh full` 增加真实引擎重放、模型文件核对及分词，`python3 -B inputs/audit_archive.py` 核验归档。全量推理使用 `bash inputs/reproduce.sh new 2026-12-12_nle_arrival_repeat01` 和未占用的批次名，依赖本地第十轮向量、MLX 权重、Metal、dsh、Node 和 NLE 1.3.0。可配置 NLE_PY、MLX_PY 和 LOCAL_MODEL_ROOT。
