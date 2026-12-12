# 神经元是怎么挑选的？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

先查候选筛选与干预的实现，再查随机对照怎样校准强度。精度检查在干预后比较实际改变量。

**定位筛选、干预和运行步骤**

[components.py](components.py) · [run.py](run.py)

**复查对照与数值精度**

[test_controls.py](test_controls.py) · [audit_energy_precision.py](audit_energy_precision.py)

**查统计与报告的生成方式**

[analyze.py](analyze.py) · [build_report.py](build_report.py)

[返回上一级](../README_ZH.md)
