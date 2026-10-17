# 44对覆盖偏好：完成队列 v2

本队列为有限串行执行程序，已经退出，不是自动检测或定时任务。SFT／DPO各88步、开发200＋已暴露回归300的1000条新译文、1000个全文COMET分数及BLEU／chrF全部完成并独立核验。终点预固定，开发门槛在新回归生成前冻结，两组均未晋级；保留全部正负结果。challenge未打开，无新API、下载或发布。

协议：`../../configs/coverage_dpo_v2_20261003.json`；结果与样例：`../coverage-dpo-20261003-v2/README_ZH.md`。首版长序列核对失败、0正式更新，诊断保留；v2参考来自相同微分图辅助输出，原容差不变，实际首／最长序列和重载检查通过。

`workbook.mjs --inspect/--stage/--verify-saved/--commit`已实际执行；独立XML、保存重载六张图的视觉检查、备份原子提交及只读回读PASS。原89页166图保留，新94页172图，1000条新译文与1088个空白人工输入格。当前源表已提交，不能再用原stage命令重复追加。收据见`workbook-update-receipt.json`、`workbook-preservation-check.json`、`workbook-visual-check.json`、`workbook-postcommit-check.json`。

`state.json`是本队列的状态记录；历史PID不是运行证据，实际进程已经退出。下轮有效批次方案独立登记在docs/27，目前仅CPU推导完成，新的GPU核对／训练尚未启动。
