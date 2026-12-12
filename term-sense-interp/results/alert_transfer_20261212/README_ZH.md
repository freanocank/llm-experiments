# 60 个新目标词的预测检验

[English](README.md) | 中文

<!-- directory-readme: v1 -->

[研究报告](研究报告.md) · [离线看板](新词验证看板.html) · [逐句数据](outcomes.csv) · [复核结论](recheck.json)

60 个新词、240 个句子，两个模型共生成 3,840 条记录。370 组入选的模型与句子组合产生 740 条游戏提示输出，仅 1 条命中另一义词表。事件太少，无法据此确认错译预警有效。

## 材料与锁定顺序

[材料核对程序](input_audit.py)和[交叉检查](input_audit.json)覆盖目标重叠、示例重用、位置与候选长度。

1. [运行前方案](protocol.md)与[设计锁](design_lock.json)。每个目标词有两对语境，分为[角色与属性](rpg.txt)、[竞技与棋类](play.txt)、[界面与硬件](ui.txt)。[原始示例池](example_pool.txt)经[构造程序](materials.py)筛出[八套提示](packs.json)。[锁定程序](freeze.py)写出[原句](sentences.jsonl)、[Qwen 输入](qwen_inputs.jsonl)、[Yi 输入](yi_inputs.jsonl)及[预测器系数](coefficients.json)。
2. [离线推理](run.py)先生成 A、B。[预测程序](forecast.py)以旧题数据拟合，按照新题早期结果判定是否入选，并输出[480 条筛选及预测记录](predictions.jsonl)。[预测锁](prediction_lock.json)生成后才开始 G、E 两组的测试。
3. 生成早期输出期间增加[补充方案](supplement_plan.md)，保留[最初分析锁](analysis_lock.json)、[固定补充系数](sensitivity_weights.json)与原始草案 `analysis.py`、`robustness.py`。发现字段重名后，在测试之前提交[修订说明](analysis_revision.md)并留下[第二版锁](analysis_v2_lock.json)。复算只用下方列出的第二版。
4. [主分析](analysis_v2.py)产生[估计与区间](estimates.json)，[敏感性分析](robustness_v2.py)另存[补充结果](sensitivity.json)。CSV 的 old 是旧译词，oldrisk、latest、trajectory 是三种预测概率，A 和 B 是取负号后的平均分差，D = B − A。看板使用[生成脚本](viewer.py)与[页面模板](viewer.html.in)。

## 事后探索

[分析缘起](exploration.md) · [时间与脚本指纹](exploration_lock.json) · [复算程序](alternatives.py) · [首词元变化](alternatives.json)。看到 Qwen 的 monitor 结果后才提出，不能用作独立验证。运行方式为 `python3 -B alternatives.py`。

## 四个运行目录

| 模型 | 早期 | 留出测试 |
|---|---|---|
| Qwen2.5-7B | [原始记录](qwen_early_run01/README_ZH.md) · [日志](qwen_early.log) | [原始记录](qwen_test_run01/README_ZH.md) · [日志](qwen_test.log) |
| Yi-1.5-9B | [原始记录](yi_early_run01/README_ZH.md) · [日志](yi_early.log) | [原始记录](yi_test_run01/README_ZH.md) · [日志](yi_test.log) |

## 不重新推理的复算

[逐条核验](validate.py) · [核验统计](checks.json) · [独立实现](crosscheck.py) · [交叉比对](recheck.py) · [回归测试](test_analysis.py) · [生成凭据](receipt.py) · [运行清单](run-manifest.json)

在本目录内，前两行只用 Python 标准库。其余用原项目 Python 与 NumPy，逐条核验需要两款分词器的本地缓存。按原目录结构保留首篇和初试的引用文件。全程无需加载模型权重。新实验另建批次，勿复用本批运行目录。

```sh
python3 -B recheck.py
python3 -B viewer.py
../../.venv/bin/python -B test_analysis.py
../../.venv/bin/python -B validate.py
../../.venv/bin/python -B analysis_v2.py
../../.venv/bin/python -B robustness_v2.py
../../.venv/bin/python -B receipt.py
```

[返回批次目录](../README_ZH.md)
