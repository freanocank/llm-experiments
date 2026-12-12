# 知道自己走回原地，能脱困吗？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[12 页工作论文](outputs/paper.pdf) · [32 个开局逐键对照](outputs/cases.md) · [正文](paper.md) · [事前方案](inputs/plan.md) · [运行清单](run-manifest.json)

**先看 w02 和 w20。** w02 连撞八次墙，提醒北、南、西是可走的新格后，模型绕开墙，第五键到达。w20 已经接近终点，只能沿旧路北返。提示准确标出了东西两侧的新格，模型向东走了一步，就再也来不及。

这次在本地 DeepSeek Harness（dsh）内运行 Qwen3.5-4B 4 位模型。3,275 个 NLE 1.3.0 自然开局按预设条件保留 32 个。八种目标偏移各四局，初始距离四步。最多八次正交按键，未告知模型具体上限。每次独立会话看到完整坐标历史、9×9 局部文字图和目标。固定工具前缀 O1–O16，比较 O17 四个方向词。相同输入复用原提案。没有逐步调用线上服务。

## 从判断到结果

| 想核查什么 | 观察与原始记录 |
|---|---|
| 真、假提醒有没有区别 | 27 个首次重复点的选择完全一致。[主统计](outputs/statistics.json) · [真假双向替换](outputs/intervene.jsonl) · [原轨迹](outputs/base.jsonl) |
| 能否说出自己刚才来过这里 | 重复答对 27/27，无重复只答对 9/27。换回第四轮问法，两项都是 27/27。[配对](outputs/detect_report.md) · [分差](outputs/detect_margin.md) · [留组校准](outputs/calibrate.md) · [措辞与格式](outputs/detect_bridge.md) |
| 给出四方向信息会怎样 | 26 个有可走新格的触发点全部走进新格。基线、提示一次、每次重复都提示依次到达 4、5、6 局。[一次](outputs/advice_summary.json) · [每次](outputs/repeat_summary.json) · [完整提示](outputs/advice.jsonl) |
| 换入内部向量能否救回动作 | 第 24 层正向替换把颠倒条件的 0/26 提到 10/26。反向从 26/26 降到 6/26。[离线读数](outputs/cuepatch_report.md) · [逐点分数](outputs/cuepatch_calls.jsonl) |
| 接着走到最后还有用吗 | 后续由 [handoff.py](inputs/handoff.py) 把两种替换和两种对照交给 dsh 与 NLE，另走完 128 条路线。四组都只到达同样的 4 局。[逐键记录](outputs/handoff_routes.jsonl) · [汇总](outputs/handoff_summary.json) |
| 剩下几步还能到达 | 27 个点中仍有 22 个可达。其中 4 个走任何新格都来不及，只有 w20、w28 要立即折返。[接管时机](outputs/ceiling.md) · [四方向实走](outputs/ceiling_paths.jsonl) · [逐点归因](outputs/downstream.json) |
| 第四轮的疑点 | [三款模型与 24 种工具顺序](outputs/enum.md) · [跨地图读出与计数基线](outputs/probe_report.md)。这两项只重算旧数据。 |

**统计单位是开局。** 11 条主流程及补充路线和 4 条后续路线覆盖相同的 32 个开局，共 480 条、3,329 键。另有 189 条最短路和强制方向分支。翻转数字释义只比较一步。外部程序按模型排序优先未访格到达 10/32，仅限制可走格为 4/32，精确配对检验原始 p=.03125，四项 Holm 校正后 p=.125。预设四项都没有通过 .05。程序直接改选与模型自主决定分列。自然房间经过筛选，结果限于这套短程任务。没有测试长期游戏、跨会话记忆或单独移除 ASCII 的效果。

## 怎么复核

在本目录运行，保留 Python 断言。已执行以下两级复核。当前归档另有标准库脚本检查索引、逐键计数和全文件哈希。

```sh
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
python3 -B inputs/audit_archive.py
```

- [离线核验](logs/verify.log) 使用 Python 3.11 以上、NumPy、本地向量及第四轮文件。[完整核验](logs/full.log) 增加本地模型文件、分词和原生环境回放。两份向量存档均只在本机。patch_queries.jsonl 为零字节，因为真假标志第 24 层替换未改变后续路线，所有提案都已有缓存。
- [初筛中止记录](logs/seed.log) 保留了一次参考路线提前退出时触发的断言。修正筛选逻辑后在模型作答前重新锁定并从头[重筛](logs/seeds.log)。[开局和排除记录](outputs/wild_seeds.json) 包含全部候选。
- 新建同级目录从头采集可用 `bash inputs/reproduce.sh new 2026-12-13_nle_recovery_repeat01`。需要 macOS Metal、本地 dsh、Node、MLX 和 NLE。见 [配置](inputs/config.json) 和清单，可设置 MLX_PY、NLE_PY 与 LOCAL_MODEL_ROOT。目录已存在即拒绝写入。严格复跑中部分断言固定了本批计数，异环境发生漂移时可能中止。full 验证本批内部一致性，未重新采集第二批。新批结束后可在原目录用 `python3 -B inputs/audit_archive.py --compare ../2026-12-13_nle_recovery_repeat01` 对照轨迹及主要读数。
- 手写研究稿、读出分析说明及历史预检记录只归原批次。排印脚本另需 markdown-it-py、Playwright Chromium 与中文字体，请在副本中运行以保留原 PDF 哈希。

[第四轮 15 问](../2026-12-12_nle_transfer_04/outputs/guide.md) · [六篇文章与五轮实验](../../reports/README_ZH.md) · [专题首页](../../README_ZH.md)
