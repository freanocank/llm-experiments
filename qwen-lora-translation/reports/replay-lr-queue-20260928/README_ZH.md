# 固定256条，学习率减半

一次有限串行队列；不是定时检测或自动跟进。两组从同一原GRPO750权重独立起跑、新Adam，256步与原数据顺序不变，学习率1.25e-6。先两组训练与独立审计，再开发200评分锁定选择，最后每组完整回归300与独立审计。计算结束状态是ARCHIVE_PENDING；仍需图表、模型辅助反例阅读和Excel留档。

完整协议见../../docs/22-固定覆盖低学习率回放-20260928.md。只有真实PID及日志增量能证明仍运行；不得重复启动、修改冻结代码或复用已存在run路径。失败保留输入、错误与恢复权重，另建版本修复。原COMET超容量政策及旧试验结论不变。没有新API、下载、数据重写或challenge读取。

补充来源核验：cached-control-source-audit.json在本轮任何译文生成前，将旧256步对照的summary、两份comparison及analysis manifest与2026-09-27原归档哈希核对一致。未改运行中的freeze或代码；最终接收新评分和留档前再次核对该文件列出的四个SHA。

收尾完成：archive-state.json与archive-manifest.json记录结果审计、图件查看与主Excel提交。state.json仍保留计算队列结束时ARCHIVE_PENDING的历史观察。两个端点均未通过开发门槛。下一实验未启动。
