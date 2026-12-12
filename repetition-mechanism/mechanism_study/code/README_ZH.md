# 预测和替换是怎样计算的？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

先查输入和观察位置的定义，再查模型如何计算它们。要核对当时运行的版本，见[运行前保存的文件](../frozen/)。

**核对旧输出、保存输入和定义共用规则**

[audit_old.py](audit_old.py) · [freeze.py](freeze.py) · [common.py](common.py)

**查实验条件、模型运算与运行顺序**

[experiments.py](experiments.py) · [engine.py](engine.py) · [run.py](run.py)

**查共用逻辑测试和两种前缀计算的对比**

[test_common.py](test_common.py) · [compare_cached_trace.py](compare_cached_trace.py)

**由逐次结果生成分析、图和报告**

[analyze.py](analyze.py) · [plot.py](plot.py) · [build_report.py](build_report.py)

[返回上一级](../README_ZH.md)
