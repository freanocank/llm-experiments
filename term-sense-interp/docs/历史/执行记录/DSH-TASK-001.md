> 历史材料：状态、数字与旧命令可能过时。当前入口为[实验导读](../../实验导读.md)；本文件保留用于追溯。

# DSH 执行任务 001：完成修复并提供可验收证据

工作目录：`/workspace/term-sense-interp`。
协作约定：Codex 负责设计和验收，DSH 负责改代码、运行和测试。每次 headless 都是新会话，以本文件和 HANDOFF.md、后续执行报告衔接。禁止更新全局 DSH 配置。

## 背景与边界

用户授权修复实验，计划写技术博客；初学者，需要高中数学水平的中文例子。HANDOFF.md 是旧快照，不能将其结论或续跑命令当作已经验证的事实。
当前已有修复在 scripts/ 和 tests/test_repair.py，必须保留，不得重置。项目没有 Git 时请自行保存本轮修改前副本并生成 unified diff。此前原始备份位于 `/home/researcher/Documents/Codex/2026-09-17/new-chat/work/repair-backup`，只读。
原始 results/baseline、results/patching、results/analysis 的历史 JSONL 禁止覆盖或追加。原始 data 不改。新测试用新 tag、新产物。不要启动下载，不要终止已有进程，不并行加载模型，不关闭 MPS 内存保护。暂不启动 14B 长跑。

已修：保守字面判分 _evaluation.py、运行身份/锁 _run_guard.py、末层归一化与一致性检查、候选分词边界、item 方差平均值、patching 控制与无效末层过滤、自由生成汇总。16 项单测曾通过，但尚缺真实模型验证。

## 本轮执行任务

1. 先核实现有任务进程和自由生成各文件真实键覆盖；现有修复汇总显示 1.5B instruct 已 1653 条，旧交接的 1300 可能过时。输出现状与缺失键，保留原文件哈希。
2. 收尾已知问题：16_wordlevel.py 的 --generate 仍使用包含字符串判定 gen_hits/gen_pick，改用 _evaluation.classify_literal 并明确不是翻译准确率；02_extract_big.py term_pos 应与 term_end 实际读取一致。清理 16、19、instruct 脚本文档中“知道但没调用”“复制贡献”“base/instruct 同格式”等无证据表述。检查相关代码明显故障，必要最小修复。删除 04_patch_hf 不必要的大型 CPU 权重副本（若确实未使用）。
3. 先单测、语法检查，再顺序真实小模型烟测（现有本地 0.5B，禁下载）：HF extractor、big extractor、instruct 普通/big、wordlevel --generate、HF patching。测试输入取原数据少量冻结记录，patching 至少两个词的 cond1/cond2，层 0/20/23（先核验配置层数）。所有输出使用独立新 tag。证据包含：最终层重建误差、实际日志/退出码、相同设置下 HF/big 输出差异、self patch 接近零、控制向量位移长度一致、原始数据哈希未变。若单项不支持或失败，如实记录并修复可修复问题；不要装环境或扩展模型范围。
4. 更新项目内 HANDOFF.md（先在 review/history 归档旧版），标出旧自由生成“准确率”和 cond6-cond7“复制比例”不可直接引用。README、notes/15、cond7_final 等旧结论入口加简短更正提示，保留历史内容。新增 notes/16-修复与学习指南.md：用“水壶不等于药水”“4 与 6 的平均是 5 不是 2.5”“换两项条件不能归因一项”的例子说明。候选 bomb=下包点 和 tank 候选重叠列入待人工审核，不擅自改 gold。不要把 AI 审阅写成人工独立盲审。
5. 产物放 results/repair_20260917/ 下新子目录 dsh001；review/执行记录/DSH-REPORT-001.md 记录完成项/文件清单/精确命令与退出码/证据路径/失败与未做项/下一轮建议。保存本轮 unified diff。原始历史结果不能因改代码就称已修复，要指出需要新版本重跑的字段。

## 验收与返回

不接受仅“PASS”：必须有实际小模型结果和检查数值。每 1 分钟左右简要输出进度。最终返回简洁中文：修改文件、验证证据、真实当前覆盖、未解决问题。重点不在跑满，而在测量可信。本轮报告完成后停止，等待 Codex 审核与后续派发。
