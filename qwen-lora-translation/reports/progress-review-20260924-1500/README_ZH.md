# 2026-09-24 手动进度与完整成绩回读

核查时间：2026-09-24T06:58:29.925214+00:00。同一200条开发验证、21个泄漏组；未使用最终test/challenge。

本次核对49组汇总成绩；从逐条缓存重新计算COMET均值、BLEU、chrF，并核对原文/参考/ID一致性及清单内363个文件SHA。DeepSeek十轮核对既有分析清单和十轮均值，未重新神经评分或调用API。

G完成593/1003组，真实进程与日志均已读取；已有250/500两节点，每节点200条全文，最终COMET待完成。低学习率队列真实进程存在，仍等待G退出事件，无GPU工作。

## 解读

- 当前本地COMET最高是v2全32层rank16一轮；本地BLEU/chrF最高是v1全32层rank16，来自不同版本，不能拼成一份成绩。
- v2 rank16相对DeepSeek十轮均值：COMET -0.000588776、BLEU -1.000447。相近不等于等效或超越，单训练种子且开发集已多次探索。
- 原C/D路线的已观察最高COMET均在250组，但预注册选择仍为C500/D1003；不追溯改选。F最高COMET在1003组，最高BLEU在500组。
- rank32、更多轮数、20条Luna选择式替换目前未改善两项主指标。不能据此判定所有容量或模型标注方法无效。
- G前两个节点BLEU低于强SFT起点；待完成预定节点和COMET后判断，不因中期分数修改协议。
- 下一项仅改续训学习率5e-6→1e-6，检验减小更新是否有益；待G完成并独立审计后执行。更强SFT加共享资料、针对训练池上下文/对齐的复查是后续候选，不在本次新增启动。

## 全部已核对成绩

下表保留原正式选点、额外观察节点和共享资料条件，不能横跨条件取最大值。

| 报告 | 分支 | 条件/用途 | COMET | BLEU | chrF |
|---|---|---|---:|---:|---:|
| validation-2026-09-22-v2 | base | condition0 | 0.816780288 | 37.004816 | 47.935492 |
| validation-2026-09-22-v2 | sft | condition0 | 0.829413766 | 41.666115 | 52.410269 |
| validation-2026-09-22-v2 | deepseek | condition0 | 0.846567619 | 46.347290 | 55.410353 |
| sft-ablation-2026-09-22 | rank16 | condition0 | 0.825115793 | 41.301041 | 52.221150 |
| sft-ablation-2026-09-22 | lr5e6 | condition0 | 0.831572285 | 42.235333 | 52.708482 |
| sft-factorial-20260922 | rank16_lr5e6 | condition0 | 0.830028329 | 42.341738 | 52.763948 |
| sft-epochs-2026-09-22 | sft_2 | condition0 | 0.824946793 | 41.667811 | 52.063807 |
| sft-epochs-2026-09-22 | sft_3 | condition0 | 0.818833411 | 40.619361 | 51.869525 |
| sft-epochs-2026-09-22 | sft_4 | condition0 | 0.808736527 | 38.655245 | 50.581568 |
| sft-expanded-expanded_fresh-20260923 | expanded_fresh | condition0 | 0.836423878 | 43.674807 | 53.874641 |
| sft-expanded-expanded_continue-20260923 | expanded_continue | condition0 | 0.834462412 | 44.449663 | 54.472953 |
| sft-expanded-expanded_rank16-20260923 | expanded_rank16 | condition0 | 0.835614002 | 43.927513 | 54.094342 |
| sft-expanded-expanded_lr1e5-20260923 | expanded_lr1e5 | condition0 | 0.836078855 | 43.478405 | 53.891152 |
| sft-expanded-expanded_lr2p5e6-20260923 | expanded_lr2p5e6 | condition0 | 0.835063090 | 43.566174 | 53.815519 |
| sft-expanded-expanded_depth32-20260923 | expanded_depth32 | condition0 | 0.842253911 | 44.667328 | 54.708829 |
| sft-expanded-expanded_depth32_rank16-20260923 | expanded_depth32_rank16 | condition0 | 0.842234980 | 45.935870 | 55.672449 |
| sft-expanded-expanded_depth32_lore_ui-20260923 | expanded_depth32_lore_ui | condition0 | 0.841340561 | 45.262949 | 55.013435 |
| sft-v2-rank16-resumed-20260924 | expanded_depth32_lore_ui_rank16 | condition0 | 0.845685568 | 45.528584 | 55.096146 |
| sft-v2-rank32-20260924 | expanded_depth32_lore_ui_rank32 | condition0 | 0.842046954 | 45.504494 | 55.353609 |
| sft-luna-selection-20260923 | luna_selection_only | condition0 | 0.840322710 | 45.114147 | 54.984197 |
| sft-v2-rank16-epochs-20260924 | epoch_1p0 | condition0 | 0.845685568 | 45.528584 | 55.096146 |
| sft-v2-rank16-epochs-20260924 | epoch_1p25 | condition0 | 0.839349495 | 44.283849 | 54.824868 |
| sft-v2-rank16-epochs-20260924 | epoch_1p5 | condition0 | 0.839962016 | 45.086361 | 55.291206 |
| metricx-grpo-c-20260923 | C | grpo_preselected | 0.831592081 | 43.128302 | 52.761435 |
| metricx-grpo-d-20260923 | D | grpo_preselected | 0.833653233 | 43.763026 | 53.828913 |
| metricx-grpo-f-20260923 | F | grpo_preselected | 0.830526062 | 42.615420 | 53.246995 |
| metricx-checkpoint-preview-20260923-c1003 | candidate | grpo_observed_checkpoint | 0.831665326 | 43.394269 | 52.896903 |
| metricx-checkpoint-preview-20260923-c250 | candidate | grpo_observed_checkpoint | 0.832826243 | 43.577104 | 53.066847 |
| metricx-checkpoint-preview-20260923-c500 | candidate | grpo_observed_checkpoint | 0.831592081 | 43.128302 | 52.761435 |
| metricx-checkpoint-preview-20260923-c750 | candidate | grpo_observed_checkpoint | 0.831101009 | 43.159817 | 52.761330 |
| metricx-checkpoint-preview-20260923-d250 | candidate | grpo_observed_checkpoint | 0.833765649 | 43.887302 | 53.715211 |
| metricx-checkpoint-preview-20260923-d500 | candidate | grpo_observed_checkpoint | 0.833153083 | 43.417069 | 53.568924 |
| metricx-checkpoint-preview-20260923-d750 | candidate | grpo_observed_checkpoint | 0.833650540 | 43.342613 | 53.564481 |
| metricx-checkpoint-preview-20260923-f250 | candidate | grpo_observed_checkpoint | 0.828686883 | 42.239282 | 52.666486 |
| metricx-checkpoint-preview-20260923-f500 | candidate | grpo_observed_checkpoint | 0.828831275 | 43.082646 | 53.287376 |
| metricx-checkpoint-preview-20260923-f750 | candidate | grpo_observed_checkpoint | 0.829818142 | 42.696572 | 53.323621 |
| shared-assets-valid-20260924 | A0 | shared_assets_matrix | 0.816780288 | 37.004816 | 47.935492 |
| shared-assets-valid-20260924 | A1 | shared_assets_matrix | 0.825890866 | 37.574173 | 47.176739 |
| shared-assets-valid-20260924 | B0 | shared_assets_matrix | 0.829413766 | 41.666115 | 52.410269 |
| shared-assets-valid-20260924 | B1 | shared_assets_matrix | 0.829874755 | 42.563105 | 53.278491 |
| shared-assets-valid-20260924 | C0 | shared_assets_matrix | 0.831592081 | 43.128302 | 52.761435 |
| shared-assets-valid-20260924 | C1 | shared_assets_matrix | 0.831977474 | 43.690992 | 53.099910 |
| shared-assets-valid-20260924 | D0 | shared_assets_matrix | 0.833653233 | 43.763026 | 53.828913 |
| shared-assets-valid-20260924 | D1 | shared_assets_matrix | 0.833648058 | 43.974018 | 53.975146 |
| shared-assets-valid-20260924 | E0 | shared_assets_matrix | 0.847115279 | 45.992432 | 54.661941 |
| shared-assets-valid-20260924 | E1 | shared_assets_matrix | 0.843689745 | 47.367751 | 56.087656 |
| shared-assets-valid-20260924 | F0 | shared_assets_matrix | 0.830526062 | 42.615420 | 53.246995 |
| shared-assets-valid-20260924 | F1 | shared_assets_matrix | 0.830775307 | 43.124199 | 52.908914 |
| deepseek-repeat-scores-20260923 | deepseek_mean10 | ten_round_mean | 0.846274344 | 46.529031 | 55.263358 |
