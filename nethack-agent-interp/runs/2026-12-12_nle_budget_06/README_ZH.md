# 同一个路口，还剩几步？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[18 页论文修订稿](outputs/paper.pdf) · [逐局切换预算](outputs/review.html) · [正文](paper.md) · [主方案](inputs/plan.md) · [清单](run-manifest.json)

**先看论文第 8 至 10 页。** 96 个开局里，地图和坐标不变，只换一个预算数字，4B 在新格与旧格之间一次也没有切换。另一次改写把“向东 x 增加”改成“向西 x 增加”。在目标沿南北、所有 x 坐标均为零的 16 局中，模型全改选西。第二批 16 局复现，第 24 层的向量移植让其中 11 局选西。前后都保不住到达机会。东西目标只改 y 轴说明时没有出现这种变化。

**再看第 12 和 16 页。** 7B 加入外部可达标记后，两批各有 18/32 局紧时折返、宽时探索。只依赖提示条件和目标几何的旧答案表在新批预测了 126/128 个方向。第一步之后交给固定 4B 续走，即使首步总是正确，紧预算下也只能到 16/32。这是固定后续策略下的结果。不同模型没有各自玩完整局。

## 按证据查阅

| 研究层次 | 资料 |
|---|---|
| 修订第五轮“局部纠正”的说法 | [原批次](../2026-12-12_nle_recovery_05/README_ZH.md) · [逐方向复核](outputs/paired05.md) · [原始对照与区间](outputs/paired05.json) |
| 96 个脚本前缀，四项主检验 | [开局及排除记录](outputs/wild_seeds.json) · [提示、分词和回执](outputs/decisions.jsonl) · [分层与多重比较](outputs/primary.md) |
| 坐标改写与另一批 32 局的复核 | [方案](inputs/axes.md) · [逐项](outputs/axes.json) · [无关轴说明](inputs/orthogonal.md) · [替换与复核](outputs/orthogonal.json) |
| 预算能否读出与改变选择 | [干预约定](inputs/mechanism.md) · [线性读出](outputs/probe06.md) · [直接指示与交叉标记](outputs/extra_calls.jsonl) · [内部替换](outputs/swap_summary.json) |
| 本地 dsh 中的三款模型 | [第一批](outputs/replica_report.md) · [7B 追加方案](inputs/holdout_plan.md) · [第二批](outputs/holdout_report.md) |
| 256 条闭环分支 | [逐键](outputs/follow_routes.jsonl) · [首步与到达](outputs/follow_summary.json) |
| 固定后续策略，四方向逐个执行 | [设计](inputs/bridge.md) · [128 条路线](outputs/bridge_routes.jsonl) · [首步交接](outputs/bridge_summary.json) |
| 研究先例与解释范围 | [七篇原始论文对照](outputs/related.md) |

3 个模型都是本机权重，未调用外部推理服务。4B 固定 XML 前缀，比较 O17。两款 Qwen2.5 固定 JSON 前缀，比较 O18。第五轮自主前缀与本轮脚本前缀分列。96 份带目标的视图对应 95 份去目标后的局部地形。删去 b45 或 b72，数字条件仍为 0/95，可达标记为 2/95。去图条件保留历史、坐标与邻格新旧标签，无法说明日常游戏应删除地图。主比较均未通过 Holm 校正。追加评估与主比较分开，按方向成组的结果限制外推。

## 复算

在本目录保留 Python 断言。以下均已执行。

```sh
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
python3 -B inputs/audit_archive.py
```

- [离线复算](logs/verify.log) 需要 Python 3.11 以上、NumPy、第四和第五轮的依赖及本批本地向量。[本机完整复核](logs/full.log) 还复筛候选，调用 NLE 重放续走，核对模型文件和分词，并在四种窗口宽度检查交互页。复核不重复推理。独立审计从原始选择复算关键计数，核对链接和文件 SHA-256。
- 可以使用 `bash inputs/reproduce.sh new 2026-12-13_nle_budget_repeat01` 在不存在的同级目录重新采集。该模式使用本地 dsh、Node、macOS Metal、MLX、PyTorch MPS、NLE 1.3.0 与 Playwright Chromium。可设置 LOCAL_MODEL_ROOT、NLE_PY、MLX_PY、TORCH_PY。模型文件摘要见 [4B 配置](inputs/config.json) 与两款副模型的元数据。两份整层向量归入本机附件索引，共 768 条，原始 BF16 位模式。权重和向量均未上传。
- 该命令用于严格复跑，原批次 7B 结果与分组统计在追加检验中有固定断言。若计算环境改变导致输出不同，可能提前停止并保留当批记录。手写论文、文献说明和封存检查只属于本批次。没有执行新目录从零再采集。排印脚本需要中文字体、markdown-it-py 和 Playwright Chromium，应在副本上使用。

[专题入口](../../README_ZH.md) · [六轮实验和六篇文章](../../reports/README_ZH.md)
