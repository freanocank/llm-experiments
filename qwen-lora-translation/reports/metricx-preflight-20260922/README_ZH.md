# 换用 MetricX 能读完长译文吗？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

2026 年 9 月 22 日。为检查超长输入，我们构造了一份重复译文。单是译文就有 543 个 COMET 词元。换用 MetricX 的分词器，原文、译文、参考和结束标记合计 786 个词元，评分器完整读入。两种分词方法不同，不能直接拿长度相减。

[运行结果](runtime-result.json)保留 34 项检查。在 8 组训练文本上，删掉一半、重复三遍、换成无关译文三类改动各有 8/8 的评分变差。原始 CPU 代码和修正解码器输入设备的版本得分相同，CPU 和 MPS 的最大差值为 0.000001907。BF16 权重转为 FP32 计算，MPS 驱动分配约 5.36 GB。

这能检验明显错误以及输入是否被截短。之前丢失的超长候选无法还原，也不能由此保证所有语义错误都能识别。下一步做了[奖励计算检查](../metricx-reward-gate-20260922/README_ZH.md)。逐条诊断文本和分数只存本机。

## 相关文件

[check_metricx_coverage.py](check_metricx_coverage.py) · [check_metricx_runtime.py](check_metricx_runtime.py) · [coverage.json](coverage.json) · [device-parity.json](device-parity.json) · [device_patch.json](device_patch.json) · [metricx_models_device.py](metricx_models_device.py) · [metricx_models_official.py](metricx_models_official.py) · [runtime-started.json](runtime-started.json) · [verification-manifest.json](verification-manifest.json)

[返回报告索引](../README_ZH.md)
