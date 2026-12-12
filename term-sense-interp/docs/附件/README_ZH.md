# 不加载模型，也能核对这五个例子

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

先看保存的输出，再点程序核对算法。诊断日志可能为空。

| 核对什么 | 程序 | 输出 | 诊断日志 |
|---|---|---|---|
| 224 个词为什么对应 1,717 条提示 | [01](01_查看实验材料.py) | [stdout](01_查看实验材料.stdout.txt) | [stderr](01_查看实验材料.stderr.txt) |
| 0.5B 模型的 8 条记录中，同一输入的两个位置读数有何差异 | [02](02_读取小模型实测.py) | [stdout](02_读取小模型实测.stdout.txt) | [stderr](02_读取小模型实测.stderr.txt) |
| 用手写答案测试，为什么「恢复药剂」会被标为待复核 | [03](03_试用字面评分.py) | [stdout](03_试用字面评分.stdout.txt) | [stderr](03_试用字面评分.stderr.txt) |
| 用两组共有的 79 个词复算合并平均值 | [04](04_复算平均数.py) | [stdout](04_复算平均数.stdout.txt) | [stderr](04_复算平均数.stderr.txt) |
| 中间一层实际保存了哪些数字 | [05](05_查看输入与中间态.py) | [stdout](../../results/documentation_20260917/hidden_state_demo.stdout.txt) | [stderr](../../results/documentation_20260917/hidden_state_demo.stderr.txt) |

第 05 个程序默认读取[已保存的状态](../../results/documentation_20260917/hidden_state_demo.json)。只有加上 --capture 才会加载本地 0.5B 权重，重新计算一次。
