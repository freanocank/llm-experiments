# 用现有真实语料理解一次 LoRA 更新

本说明对应 Qwen3.5-4B MLX 4-bit 和《上古之王2》真实语料。解释的是数据怎样变成训练计算，以及一次更新改变了什么。代码是分段阅读的教学伪代码，使用真实 MLX API；训练部分尚未运行，不能当作已经验证的完整训练脚本。

2026-09-21 已实际执行的只有：读取真实候选第1条、加载本地 tokenizer、核对 token 和提示前缀、读取 safetensors 文件头。没有加载模型权重或计算模型概率／梯度。概率、梯度和学习率算例明确标为教学假设。正式 train／valid／test 仍未分配。

**先明确各部分的职责。**

| 部分 | 负责什么 |
|---|---|
| 真实语料 JSONL | 保存原文、已有译文和来源信息 |
| 数据适配代码 | 选取已审核的样本，组成 system／user／assistant 消息，应用模板，确定哪些位置计损失 |
| tokenizer | 把模板处理后的文本转为 token 编号 |
| Qwen 模型＋LoRA | 根据输入计算下一个 token 的分数 |
| 损失函数 | 根据参考译文计算预测误差 |
| MLX 自动微分 | 计算损失对可训练参数的导数，也就是梯度 |
| Adam 优化器 | 利用梯度和历史梯度统计更新可训练参数 |

LoRA 是微调方法，`mlx-lm` 是实现它的 Python 工具，`mlx_lm.lora` 是训练入口。JSONL 的读取与参数更新属于整套训练程序的不同部分。[MLX-LM 使用说明](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)

**先取一条现有句对。**

在实验目录中阅读下面的代码。它选择候选文件第1条，ID 为 `EK2-34ab1ad169a6c87e82f8`，词条 key 为 `learning_medicine_focus_desc`。这是项目现有译文，尚未经过本实验的独立参考审核。此处选它解释计算，没有给它分配正式训练用途。

```python
from pathlib import Path
from string import Template
import json
import os

ROOT = Path.cwd()  # 当前目录应为 qwen-lora-translation
CORPUS = ROOT / "data/prepared/paratranz-5600-v0.1/prose_candidates.jsonl"
MODEL_ROOT = Path(os.environ.get("LOCAL_MODEL_ROOT", str(Path.home() / "Models")))
BASE = MODEL_ROOT / "mlx/Qwen3.5-4B-MLX-4bit"

with CORPUS.open(encoding="utf-8") as stream:
    row = json.loads(next(stream))

assert row["segment_id"] == "EK2-34ab1ad169a6c87e82f8"
assert row["synthetic"] is False
print(row["source"])
print(row["target"])
print(row["split"])  # 当前为 None，尚未分集
```

这条记录包含试剂、身体和灵魂相关的说明。其 `source` 是英文，`target` 是已有中文；`context` 为 null。完整文本和逐 token 输出保存在本机 `resources/ek2_lora_teaching_example_20260921.local.json`，按本项目规则不进入 Git。下面的代码直接读现有语料，不另外制造训练句对。

**把主数据转换为训练消息。**

当前候选文件还包含键名、来源和检查标志，训练器不应把所有字段都当成需要学习的正文。输入模型的部分由提示词配置决定；来源信息仍保留在主数据和运行清单里。

```python
spec = json.loads((ROOT / "prompts/translation_v1.json").read_text())

def make_messages(record):
    user_text = Template(spec["user_template"]).substitute(
        module=record.get("module") or record["module_heuristic"],
        context=record.get("context") or "",
        source=record["source"],
    )
    return [
        {"role": "system", "content": spec["system"]},
        {"role": "user", "content": user_text},
        {"role": "assistant", "content": record["target"]},
    ]

messages = make_messages(row)
jsonl_line = json.dumps({"messages": messages}, ensure_ascii=False)
```

`jsonl_line` 就是导出文件中的一行。正式批量导出时，只对已确定属于 train 或 valid 的审核样本调用这段转换；test 的参考译文另存。这里的模块标签来自现有文件分类推断，正式数据还要复核；空语境保持空值。

**文本怎样变成 token。**

下面的 `encode_messages` 是我们自己的薄适配函数，不是 MLX-LM 内置函数。它通过真实 tokenizer API，显式关闭思考，并核查完整训练文本是否以推理时的提示为前缀。

```python
def encode_messages(messages, tokenizer):
    options = dict(
        tokenize=True,
        return_dict=False,
        enable_thinking=False,
        preserve_thinking=False,
    )
    prefix_ids = tokenizer.apply_chat_template(
        messages[:-1], add_generation_prompt=True, **options
    )
    full_ids = tokenizer.apply_chat_template(
        messages, add_generation_prompt=False, **options
    )
    assert isinstance(full_ids, list)
    assert all(isinstance(i, int) for i in full_ids)
    assert full_ids[:len(prefix_ids)] == prefix_ids
    return full_ids, len(prefix_ids)

# 以下仅加载 tokenizer，未加载模型权重。
from transformers import AutoTokenizer
tokenizer = AutoTokenizer.from_pretrained(
    BASE, local_files_only=True, trust_remote_code=False
)
full_ids, prompt_len = encode_messages(messages, tokenizer)
print(prompt_len, len(full_ids))
```

本次实际结果是 `103, 120`：提示前缀103个 token，加入参考译文和模板结尾后共120个。译文开头的实际切分如下，token 不一定等于单个汉字。

| 可见文本片段 | token ID | 预测它时已知的译文前缀 |
|---|---:|---|
| 对 | 95895 | 空，只有翻译要求和原文 |
| 试剂 | 105082 | 对 |
| 及其 | 101625 | 对试剂 |
| 使用 | 96402 | 对试剂及其 |
| 方式 | 96760 | 对试剂及其使用 |

模型模板还加入角色标记和固定的空思考区块。空区块没有推理正文；我们把这些固定提示 token 一并排除在译文损失之外。

当前核对的上游 `ChatDataset` 使用聊天模板，但没有在调用处显式传入上述思考开关。因此，仅准备 messages JSONL 或设置 `mask_prompt`，不能证明模板已符合本实验；正式运行需要固定这层适配。[数据处理实现](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/datasets.py)

**训练时到底在预测什么。**

预测“试剂”时，模型看到翻译要求、英文原文和正确译文前缀“对”，目标是提高下一 token 为105082的概率。下一位置则给它正确前缀“对试剂”，目标改为“及其”。这种使用正确历史 token 的训练方式通常称为 teacher forcing。

整条参考可以一次送入计算，以便并行处理各位置。模型的因果结构限制每个位置只能使用过去的 token，预测当前答案时看不到后面的参考文本。正式翻译时没有正确译文前缀，需要使用模型自己已经生成的内容。

```python
# 完整序列一共120个 token，模型输入和标签错开一个位置。
inputs = full_ids[:-1]   # 完整序列的第0至118号 token
targets = full_ids[1:]   # 需要预测的第1至119号 token

# 模型输入第102号位置的输出，负责预测第103号 token：“对”。
# 模型输入第103号位置的输出，负责预测第104号 token：“试剂”。
```

**把概率变成一个可以优化的数。**

以下概率仅为教学假设，没有运行模型。假设在“试剂”这个位置，模型给正确 token 的概率是0.10，那么该位置的交叉熵损失为 `-ln(0.10) ≈ 2.303`；若某次更新后概率为0.60，该位置的损失为 `-ln(0.60) ≈ 0.511`。`ln` 是自然对数；这里只需先理解：正确答案的概率越高，这个损失越小。

实际训练对多个目标位置取平均，不会只盯一个术语。这个目标鼓励参考译文的表达，不负责判断所有合理异译；翻译质量仍由后续指标和人工评测判断。

下面是单样本、无补齐的实际风格伪代码。批量处理长短不一的样本时，还需额外排除补齐位置。loss mask 只是决定哪里计误差，不会遮住作为条件的英文原文。

```python
import mlx.core as mx
import mlx.nn as nn

sequence = mx.array([full_ids], dtype=mx.int32)  # [1, 120]

def translation_loss(model, sequence, prompt_len):
    inputs = sequence[:, :-1]
    targets = sequence[:, 1:]
    logits = model(inputs)  # 本例形状为 [1, 119, 248320]

    per_token = nn.losses.cross_entropy(
        logits, targets, reduction="none"
    ).astype(mx.float32)

    # target在完整序列中的位置为1..119；103起属于参考译文。
    target_positions = mx.arange(1, sequence.shape[1])
    answer_mask = target_positions >= prompt_len
    return (per_token * answer_mask[None, :]).sum() / answer_mask.sum()
```

`logits` 是词表中各候选 token 的原始分数，交叉熵函数会完成将这些分数对应到概率／损失的运算。本例计损失的位置共有17个：15个译文 token、消息结束符和模板结尾换行。模板结尾的处理也应随最终配置保存。MLX-LM 的训练器同样采用序列错位、逐 token 交叉熵和损失遮罩的做法。[训练器实现](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/trainer.py)

**LoRA 插在哪里，为什么参数会少。**

文字先变成模型内部的一组数。以一个线性投影层为例，原有计算把输入向量 `x` 乘以训练好的权重，得到新的向量。LoRA 增加一条较小的计算分支，再把两条分支的结果相加。

```mermaid
flowchart LR
  X[层的输入向量 x] --> W[原投影层：权重冻结]
  X --> A[LoRA A：降到 rank 维]
  A --> B[LoRA B：映回输出维]
  B --> S[乘缩放系数]
  W --> SUM[相加]
  S --> SUM
  SUM --> Y[这一层的输出]
```

按照 MLX 使用的行向量排布，核心计算可以写成：

```python
def lora_projection(x, frozen_projection, A, B, scale):
    original = frozen_projection(x)
    adjustment = (x @ A) @ B
    return original + scale * adjustment
```

`@` 表示矩阵乘法。这里只表示一个投影层，不是把 LoRA 加在最终译文后面；模型后面的层继续处理相加后的向量。

在已下载模型的文件头里，最后一个 block（索引31）的 `self_attn.q_proj` 逻辑权重形状为8192×2560。这表示输入2560个数、输出8192个数。物理文件使用4-bit打包，因此文件头中的存储形状更小，不改变逻辑维度。

| 本层部分 | 形状 | 参数数量 | 是否训练 |
|---|---|---:|---|
| 原投影权重 | 8192×2560 | 20,971,520 | 冻结 |
| LoRA A | 2560×8 | 20,480 | 更新 |
| LoRA B | 8×8192 | 65,536 | 更新 |
| LoRA 合计 | — | 86,016 | 更新 |

这是一个真实层的维度算例，不是全模型 LoRA 的总参数量。rank=8 限制这一层改变量的秩，不是只能学习8个词。增加 rank 会增加可训练参数和表达能力，但是否改善翻译需要验证。[LoRA 论文](https://arxiv.org/abs/2106.09685)

**如何在代码里冻结原模型并挂上 LoRA。**

以下从这里开始属于未运行的训练伪代码，需要先安装并验证独立 MLX-LM 环境。为看清一次计算，这个教学例子只给最后一个 block 的 `q_proj` 加 LoRA；正式方案仍是考察最后16个 block，并另外确定和记录具体模块。教学示例没有改动正式配置。

```python
from mlx_lm import load
from mlx_lm.tuner.lora import LoRALinear
from mlx.utils import tree_flatten

model, tokenizer = load(str(BASE))
model.freeze()  # 已有参数不参与优化器更新

block = model.layers[31]
block.self_attn.q_proj = LoRALinear.from_base(
    block.self_attn.q_proj, r=8, scale=20.0, dropout=0.0
)

trainable = dict(tree_flatten(model.trainable_parameters()))
assert trainable
assert all(name.endswith((".lora_a", ".lora_b")) for name in trainable)
assert sum(array.size for array in trainable.values()) == 86016
```

实际安装后的模块路径和参数列表还需读取确认。Qwen3.5 混用线性注意力和完整注意力，各 block 的模块不完全相同，不能把本例的 `q_proj` 路径机械套到每个 block。

当前上游实现将 A 随机初始化、B 初始化为0，所以初始调整量为0。通常第一步 B 能收到梯度，而 A 要等 B 不再为0后才开始收到非零梯度。4-bit 指冻结基座的权重存储；新增 A/B 用浮点数组更新。[LoRA 层实现](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/lora.py)

**一次更新真正执行的代码很短。**

```python
import mlx.optimizers as optim

model.train()
optimizer = optim.Adam(learning_rate=1e-5)
loss_and_grad = nn.value_and_grad(model, translation_loss)

full_ids, prompt_len = encode_messages(messages, tokenizer)
sequence = mx.array([full_ids], dtype=mx.int32)

# 前向计算损失，再用自动微分取得可训练参数的梯度。
loss, gradients = loss_and_grad(model, sequence, prompt_len)

# Adam依据梯度及其历史统计更新A/B；原权重仍冻结。
optimizer.update(model, gradients)

# MLX采用延迟计算，这里要求完成上述计算。
mx.eval(loss, model.parameters(), optimizer.state)
print(float(loss))  # 这是本次更新所用的更新前损失
```

`gradients` 的结构对应可训练参数，包含 A/B 中每个数字的导数。这里不会对每个数字分别尝试加一点减一点；自动微分利用整条计算图的链式法则计算导数。冻结权重不等于跳过模型运算，计算梯度仍需要经过相关层的计算路径。[MLX 自动微分](https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.nn.value_and_grad.html)

先用最简单的梯度下降理解方向。以下数字是假设值，不是本机梯度，也不是 Adam 的完整公式：

```python
parameter = 0.020000
gradient = -0.3
learning_rate = 0.00001
updated = parameter - learning_rate * gradient  # 0.020003
```

负梯度表示：在当前位置附近，把参数稍微增大会使损失下降。Adam 还会利用历史梯度的趋势和大小调整步长，因此实际数值更新不一定等于这条简单公式。一次更新同时改变许多 LoRA 数字，也不保证每个样本的损失都降低。[Adam 实现说明](https://ml-explore.github.io/mlx/build/html/python/optimizers/_autosummary/mlx.optimizers.Adam.html)

**从一次更新扩展到正式训练。**

正式训练会反复从已经分好的真实训练集读取不同样本。下面省略打乱、批量补齐和梯度累积，以 batch=1 展示核心；生产运行要保留这些设置和随机种子。`training_data_directory` 当前为 null，下面的断言会在正式导出前阻止继续。

```python
settings = json.loads((ROOT / "configs/experiment.json").read_text())
data_dir = settings["data"]["training_data_directory"]
assert data_dir is not None, "先审核真实语料、按组分集，再导出训练文件"

with (ROOT / data_dir / "train.jsonl").open() as stream:
    train_items = [json.loads(line) for line in stream if line.strip()]

for item in train_items:  # 示意一遍数据；正式运行还应固定打乱顺序
    full_ids, prompt_len = encode_messages(item["messages"], tokenizer)
    seq = mx.array([full_ids], dtype=mx.int32)
    loss, gradients = loss_and_grad(model, seq, prompt_len)
    optimizer.update(model, gradients)
    mx.eval(loss, model.parameters(), optimizer.state)
```

validation 使用同样的损失定义来观察变化，但不调用优化器更新参数。checkpoint 和参数选择只依据 train／valid，test 留到所有选择结束后。某句的训练损失下降，只说明模型更倾向该句参考，不能单独证明能翻好新文本。

**训练后保存什么，翻译时怎么加载。**

下面仍是与“只训练最后一层 q_proj”配套的教学保存例子，未创建这个 adapter 目录。真实实验应保存实际模块列表、基座 revision、数据 ID、提示与 tokenizer 哈希、软件版本、日志和验证选择记录。若要中断后精确恢复，还需优化器状态、随机状态和数据顺序，只有 adapter 权重并不够。

```python
RUN = ROOT / "adapters/teaching-only-example"
RUN.mkdir(parents=True, exist_ok=False)
mx.save_safetensors(
    str(RUN / "adapters.safetensors"),
    dict(tree_flatten(model.trainable_parameters())),
)
adapter_config = {
    "fine_tune_type": "lora",
    "num_layers": 1,
    "lora_parameters": {
        "rank": 8, "scale": 20.0, "dropout": 0.0,
        "keys": ["self_attn.q_proj"],
    },
}
(RUN / "adapter_config.json").write_text(
    json.dumps(adapter_config, indent=2) + "\n"
)

# 随后加载同一个基座和配套adapter；这段未执行。
tuned_model, tokenizer = load(str(BASE), adapter_path=str(RUN))
tuned_model.eval()
```

保存的是 A/B 和配套信息；基座保持在统一模型目录。MLX-LM 会依据 adapter 配置重新建立模块，再加载对应权重。[适配器加载实现](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/utils.py)

翻译时，只把 system 和 user 消息送入模板。下面仍用同一条演示句说明调用方式，不能用它证明对新句子的质量提升；正式对比要换成已隔离的 test 输入。

```python
from mlx_lm import generate
from mlx_lm.sample_utils import make_sampler

prompt_text = tokenizer.apply_chat_template(
    messages[:-1],  # 不含参考译文
    tokenize=False,
    add_generation_prompt=True,
    enable_thinking=False,
    preserve_thinking=False,
)
translation = generate(
    tuned_model, tokenizer,
    prompt=prompt_text,
    max_tokens=512,
    sampler=make_sampler(temp=0.0),
    verbose=False,
)
```

原版和 LoRA 使用同一模板、原文、解码参数与停止规则。COMET、术语、格式和人工评测在生成完成后进行，它们不参与上面的交叉熵训练。

本实验实际操作顺序是：审核真实候选并分组 → 冻结真实 train／valid／test → 导出 JSONL 并核对模板和长度 → 验证模型加载及适配器模块 → 用真实 train 子集做10–20步技术检查 → 正式训练并在 valid 选模型 → 最终同一 test 上比较原版、LoRA 和 DeepSeek。当前已完成的 tokenizer 教学样例，不替代上述正式数据与训练检查。
