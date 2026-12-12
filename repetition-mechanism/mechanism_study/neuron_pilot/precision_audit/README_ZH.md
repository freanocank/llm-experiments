# 为什么设定的干预强度没有实现？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

这次只重放了一种条件。第 84 步第 14 个计算块预期的微小改变量，写回 BF16 精度的数值时变成了零。因此，所有层合在一起的误差很小，也不能保证每一层都匹配。

**查重放条件和实际执行代码**

[summary.json](summary.json) · [execution_code.py](execution_code.py)

**比较逐位置总量和逐层数值**

[global_position_norms.jsonl](global_position_norms.jsonl) · [layer_position_norms.jsonl](layer_position_norms.jsonl)

[返回上一级](../README_ZH.md)
