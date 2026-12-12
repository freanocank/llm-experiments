# 换一张地图，Agent 还会绕路吗？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[20 页研究稿](outputs/paper.pdf) · [按 15 个问题找证据](outputs/guide.md) · [逐题与实走](outputs/review.html) · [正文](paper.md) · [批次清单](run-manifest.json)

## 两分钟读完

**模型能照着写入的方向走，但方向本身可能选错。** 把第三轮的监督读出器冻结，用它从 4B 的第 24 层选择方向向量。对旧绕行题，干预后仍答对 91/128。新题居中时答对 64/128，整体平移一格为 54/128。256 次都成功让模型服从预测。去掉同一读出器的三维分量后，排除最高分并列，只剩 1/239 次改选。四项主比较经校正均未通过 .05，不能证明稳定的通用规划机制。

**先看第 7、8 页。** 新图允许按左右两侧的地板数量拿到满分。追加一批每行每列计数不变的九步地图，32 对必须换路的题目里，干预后仅有 1 对两边都答对。可以在逐题页选「等格数换路」，对比 b00_01 两张图的真实分数。

**再看第 10 至 17 页。** 调换工具选项就能改变提案，三款模型的敏感度不同。八个筛选出的自然出生房间里，只有坐标和坐标加地图都到达 2/8。给定七个坐标，模型能认出重复位置。把坑位交接改成反向，安全动作从 16/16 降到 0/16。在坑内提高奖励，分差变化却没有改选。三次抵墙提高了搜索分差，暗门发现数还受实际按键分配影响。

本轮研究限于本地 dsh、冻结权重、人工任务和短程原生房间。历史模型没有按相同协议重跑。没有发布或改写日常 Skill。未使用付费模型接口。

## 证据与边界

| 模块 | 协议、数据与结果 |
|---|---|
| 32 个新布局家族 | [本地方案](inputs/transfer_plan.md) · [锁](transfer-lock.json) · [提案与干预](outputs/transfer.jsonl) · [主统计 v2](outputs/statistics_v2.json) · [分家族](outputs/family.csv) · [1,024 条路径](outputs/native.jsonl) |
| 旧题复测与计数捷径 | [复测](outputs/retest_summary.json) · [裁剪与计数](outputs/radius04.json) · [严格换路](outputs/checker_summary.json) · [512 条路径](outputs/checker_native.jsonl) |
| 三款本地模型 | [迁移与折外比较](outputs/replication.json) · [自由调用和反转](outputs/interface.json) · [24 种方向顺序](outputs/order.json) |
| 自然房间与历史 | [闭环、地图和参考轨迹](outputs/wild_results.md) · [重复位置识别](outputs/loop_report.md) |
| 文字、危险与奖励 | [坑位与交接](outputs/memory_report.md) · [真实终局](outputs/memory_end_report.md) · [探索奖励](outputs/tradeoff_report.md) |
| 搜索 | [线索和内部替换](outputs/search_report.md) · [相同按键上限](outputs/search_budget.md) |

原始统计 statistics.json 曾在平移图的补充配对诊断中误用居中图配偶，保留仅供溯源。v2 核对配偶画面、家族和变体，radius04.py 独立复算四个主比较。工具枚举全排列的原始日志里 tools 在写盘前恢复成默认顺序，实际顺序保存在 order、rendered 和 input_ids 中。使用 order_audit.py 检验。新采集时在恢复前写盘。搜索预检中止和重复路线追试进度文字的说明在对应报告内。

## 本地核验与严格复跑

在本批次目录执行。先查归档，再选择是否重走引擎。验证不产生新的模型答案。

```bash
python3 -B inputs/audit_archive.py
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
```

- 归档检查只需 Python 标准库。verify 还要 NumPy、同级第三轮目录中的锁定材料与本批次的八份本地张量。请保留 Python 断言。完整复核记录见 [full.log](logs/full.log)。
- full 增加 NLE 1.3.0、分词器、本机模型文件校验及 Playwright Chromium 离线页面检查。机器环境与哈希见清单、[模型配置](inputs/config.json)及副模型元数据。需要时设置 NLE_PY、MLX_PY、TORCH_PY 和 LOCAL_MODEL_ROOT。默认模型根目录为 ~/Models。
- 从头复跑会加载三款模型，使用 macOS Metal、PyTorch MPS、Node 和本地 dsh。命令如 `bash inputs/reproduce.sh new 2026-12-13_nle_transfer_repeat01`，只在新建同级目录采集，已有同名目录会拒绝。该模式要求严格重现，少数派生报告还会检查原来的计数。权重、运行时或评分漂移可能令它中止，保留当批记录。原稿、手工导航与历史预检记录只归原批次。
- 研究稿由 paper.md 与 inputs/render_paper.py 排印，另需 markdown-it-py、Playwright Chromium 和中文字体。重新排印会改变 PDF 摘要，请在副本上操作。

[第三轮](../2026-12-12_nle_detour_03/README_ZH.md) · [专题首页](../../README_ZH.md) · [六篇文章和全部实验](../../reports/README_ZH.md)
