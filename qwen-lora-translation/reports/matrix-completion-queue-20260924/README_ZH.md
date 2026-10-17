# 补齐已定矩阵

先补 A1/B1/C1/D1/E1/F1；在同一次执行中重跑各自条件0，形成同配置配对对照。只用原200条开发验证，最终测试/挑战集不读。B仍为最初1006条SFT，C/D/F为已完成的MetricX奖励GRPO所选适配器，不换成后续最优SFT。

第二项恢复 v2 6928条、全32层 rank16 的中断试验，训练唯一变量rank8→16；从已保存的2000步及Adam状态恢复。已记录但未保存权重的2001–2321步重新计算并核对。标注校准暂后置。

尚无本轮新结果，准备/运行/评分/Excel分别记录；完整原文/译文评分，不省略超限条目。

## 留档接续入口

当前计算由独立进程队列负责，勿重复运行。评分报告完成后：

1. 用项目 `.venv-eval/bin/python` 实跑本目录 `verify_matrix.py`，核对12个条件各200条全文、哈希、BLEU/chrF/COMET重算及基础条件复现。
2. 同一环境运行 `plot_and_report_matrix.py`，生成独立presentation目录，需查看PNG；不能仅写脚本即称分析完成。
3. 本目录 `workbook_matrix_completion.mjs` 已通过语法检查和旧表 `--inspect` 渲染，**尚未执行 --stage**。它为当前37页/85图主表追加AM:AX配对译文、三页结果/逐条评价及3张原生图。使用bundled Node，堆上限12288MB。首次实际authoring前执行Spreadsheets技能的edit marker一次；之后 `--stage` → bundled Python运行本目录 `verify_workbook.py` → 查看各after.png → 全部通过再 `--commit`。旧人工J列与旧37页/85图需完整保留，原表SHA有变化则禁止覆盖，提交后再核对已验证staging SHA。
4. rank16自动训练/评分的完成状态看queue与真实run，不能以脚本存在为完成。之后用 `scripts/plot_resumed_sft_progress_20260924.py` 作新的不可变完整曲线；该版本包含继承的1000/2000步验证节点，竖线标出2000步恢复边界。
5. rank16主Excel追加尚需按最终真实分数准备，不能直接复用未完成的占位数值。保留6928步原始日志、重算321步审计、所选检查点与独立配对报告。

新图/Excel留档可在rank16计算时使用CPU，但先查内存压力，不影响有效GPU进程。冻结训练、生成、评分代码与结果一律不修改。

## 当前收尾状态

共享资料评分、独立核验、图像检查和主Excel写回均已完成，40页/88图；不要重评分或重新追加。留档收据见 `workbook-postcommit-check.json`。rank16继续由原队列运行，恢复重算321步逐项完全一致，最新步数必须读实际日志。只剩rank16后续完成、评分、独立对照与新增留档。

## 本轮已全部完成

2026-09-24：rank16恢复训练6928步、全文200条COMET/BLEU/chrF、rank8配对分析、完整曲线及Excel均完成。计算队列原result/state保留其“计算结束、留档待办”的历史状态，当前收尾结论见 `archive-completion.json`。主表43页/97图，新增AY列及v2秩三页；`rank16-workbook-postcommit-check.json`记录落盘和备份哈希。不得重跑旧队列、再次追加或自动开启新实验。
