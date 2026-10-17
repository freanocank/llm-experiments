# 翻译中的残差模长干预：设计与实现起点

先读 `experiment_spec.md`。本包包含：

- `experiment_spec.md`：任务、提示词、干预节点、对照、评分、缓存语义、步骤与验收条件。
- `starter_cases.jsonl`：六条人工构造、尚未经指定分词器/模型验证的联调样例。
- `radial_intervention.py`：只改一个位置一次的 PyTorch 前向前 hook。
- `test_radial_intervention.py`：11 项张量/hook/代数检查。

## 运行核心检查

在安装了 PyTorch 和 pytest 的环境中：

```bash
python -m pytest -q
```

本次本地结果为 `11 passed`。这些检查不需要模型权重，不证明 Qwen 的翻译行为或完整缓存路径已测试。

## 实验状态

没有下载或运行预训练模型，没有生成实验数据或图表。完整模型加载、token 对齐、候选评分、KV 缓存分支、逐层追踪与正式数据扩展，均按规格实现并验收。当前代码只是经过检查的干预核心，不是完整实验运行器。

建议先完成六例、三层、三个缩放系数的联调；不同时扩展 Base/Instruct、模型规模、多语言与长文本。数据和模型结果必须与本包的手写目标义项分开保存。
