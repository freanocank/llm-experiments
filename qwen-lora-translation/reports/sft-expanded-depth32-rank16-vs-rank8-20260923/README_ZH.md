# 全 32 层 rank16 与 rank8：配对对照

两组都从相同基座独立开始，用相同 6463 条真实译文和训练顺序，仅把 LoRA rank 从 8 改到 16；可训练参数从 16232448 增为 32464896。各自在预定检查点中按最低完整验证 loss 选适配器，并以相同 200 条源文／参考、prompt 和解码设置生成译文。

| rank16 减去 | COMET 差 | BLEU 差 | chrF 差 |
|---|---:|---:|---:|
| rank8 | −0.000019 | +1.268542 | +0.963620 |
| DeepSeek Flash 原单轮 | −0.004333 | −0.411420 | +0.262096 |

配对 21 组、2000 次 bootstrap 的 95%描述区间：对 rank8，COMET [−0.004143, +0.003631]、BLEU [+0.330946, +2.100047]、chrF [+0.214028, +1.798571]。BLEU／chrF 更接近项目参考译文；COMET 没有显示同方向提升。DeepSeek 原单轮仅是该配对分析的冻结缓存；新增十轮均值见[十轮报告](../deepseek-repeat-scores-20260923/README_ZH.md)，不能将十轮波动当作十份独立测试集。

`comparison.local.json`保留逐条译文，`summary.json`和`bootstrap_deltas.json`记录方法与区间，`manifest.json`封存来源及文件哈希。开发集已多次被查看，区间未经多重比较校正；最终 test／challenge 未用。
