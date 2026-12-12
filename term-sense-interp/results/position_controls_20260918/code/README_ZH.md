# 两种替换位置如何比较？

[English](README.md) | 中文 · [返回上一级](../README.md)

<!-- directory-readme: v1 -->

先从准备程序和小规模检查中找出术语行的最后一个词元、完整提示的最后一个词元。再读单次执行程序，查看怎样保存和替换状态。批量程序负责把比较扩展到 20 个词。

### 准备输入与检查位置

[prepare.py](prepare.py) · [smoke.py](smoke.py)

### 单次和批量运行

[run.py](run.py) · [run_series.py](run_series.py)
