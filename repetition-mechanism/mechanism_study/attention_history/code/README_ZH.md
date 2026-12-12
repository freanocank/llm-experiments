# 屏蔽的是哪一段历史？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

屏蔽时，原文和位置编号保持不变。程序只限制注意力可以读取的历史位置，再从同一个起点继续生成。只改部分注意力头的代码在[后续实验](../head_followup/code/README_ZH.md)。

**核对位置选择及其测试**

[routing.py](routing.py) · [test_routing.py](test_routing.py)

**从运行到分析和报告**

[run.py](run.py) · [analyze.py](analyze.py) · [build_report.py](build_report.py)

[返回研究总览](../../README_ZH.md)
