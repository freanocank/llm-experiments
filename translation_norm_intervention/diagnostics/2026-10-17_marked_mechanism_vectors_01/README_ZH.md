# 固定样例模块与KV记录

[English](README.md) | 中文

bank_finance_01的三次新CPU FP32前向：干净基线与L15 alpha0.5／2。完整首token logits与主批对应向量逐值一致；所有因果前缀模块／KV检查通过。本页只是一条固定技术样例，不增加独立语义样本。

| alpha | Source input-norm ratio | Residual-after-attention cosine | L15 source K max delta | L16 source K max delta |
|---|---:|---:|---:|---:|
| 0.5 | 0.999999421 | 0.989244017 | 1.33514e-05 | 1.71422 |
| 2.0 | 1.000000201 | 0.996664115 | 7.62939e-06 | 0.939776 |

紧接的归一化近似抵消缩放，注意力后的残差方向仍会改变，后续源词KV差异明显扩大。L15仍有很小的非零差异，不能声称精确尺度不变。

- [冻结计划](frozen-plan.json)与[记录代码](frozen-capture.py)。
- [汇总](summary.json)、[模块几何](module-comparisons.json)、[逐层KV差异](cache-comparisons.json)。
- `vectors/alpha_1.0.npz`、`alpha_0.5.npz`、`alpha_2.0.npz`：源词／前一位置／读出位置完整hidden向量及全部位置KV。本地附件已登记哈希，普通Git克隆不含这些数组。
