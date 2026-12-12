# Five examples you can check without model weights

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

For the quickest check, open the output column. The numbered links lead to the code that produced each result. An empty diagnostic log means there was nothing to report on that channel.

| What to check | Code | Output | Diagnostics |
|---|---|---|---|
| How 224 terms produced 1,717 prompts | [01](01_查看实验材料.py) | [stdout](01_查看实验材料.stdout.txt) | [stderr](01_查看实验材料.stderr.txt) |
| Why the same input gives different scores at two positions (0.5B, eight rows) | [02](02_读取小模型实测.py) | [stdout](02_读取小模型实测.stdout.txt) | [stderr](02_读取小模型实测.stderr.txt) |
| Why a made-up answer like 恢复药剂 (“recovery potion”) goes to review even if a synonym fits | [03](03_试用字面评分.py) | [stdout](03_试用字面评分.stdout.txt) | [stderr](03_试用字面评分.stderr.txt) |
| How to combine two means over the 79 shared terms | [04](04_复算平均数.py) | [stdout](04_复算平均数.stdout.txt) | [stderr](04_复算平均数.stderr.txt) |
| What numbers were saved at an intermediate layer | [05](05_查看输入与中间态.py) | [stdout](../../results/documentation_20260917/hidden_state_demo.stdout.txt) | [stderr](../../results/documentation_20260917/hidden_state_demo.stderr.txt) |

Example 05 reads the [saved state](../../results/documentation_20260917/hidden_state_demo.json) by default. The `--capture` option loads the local 0.5B model and writes new demonstration files.
