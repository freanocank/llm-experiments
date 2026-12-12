# 训练千问翻译一句话时，LoRA 到底改了什么？

假如一条参考译文以“对试剂及其使用方式”开头，模型已经读到“对”，接下来该写什么？这篇教程就追踪“试剂”这两个字。我们先看它们如何变成一个数字，再看程序怎样给预测打分，最后看分数如何影响模型里的两个小矩阵。

只想理解原理，可以先略过代码，读第 3 至 6 节的例子。这里的模型是 Qwen3.5-4B MLX 4-bit，例句取自《上古之王 2》。

**哪些数字来自实际检查？** 2026 年 9 月 21 日，我们读了候选语料的第一条，加载分词器，核对了词元编号、提示长度和模型文件头里的矩阵尺寸。当时没有加载模型权重。后文的概率和梯度用假设数字演示，训练代码是分段伪代码。

教程沿用当时考虑的 MLX-LM 接口。第二天实际训练使用的是 MLX-VLM 0.7.1，见[首轮训练记录](08-训练记录.md)和[实际执行程序](../runs/2026-09-22_sft_01/inputs/run_ek2_sft.py)。公开仓库省略了原始双语正文，阅读例子无需先安装模型。

## 从一句话到一次更新，程序做了什么？

| 部分 | 负责什么 |
|---|---|
| 真实语料 JSONL | 保存原文、已有译文和来源信息 |
| 数据处理程序 | 选取已分配的样本，组成三条消息，标出哪些位置要计算预测误差 |
| 分词器（tokenizer） | 把文字切成模型处理的单位，每个单位叫词元（token），都有一个编号 |
| 千问和 LoRA | 根据已有文字，给每个可能接在后面的词元打分 |
| 损失函数 | 根据参考译文计算预测误差 |
| MLX 自动微分 | 计算损失对可训练参数的导数，也就是梯度 |
| Adam 优化器 | 利用梯度和历史梯度统计更新可训练参数 |

LoRA 的全称是低秩适配。它保留原模型的参数，只训练额外加上的小矩阵。`mlx-lm` 是能实现这种方法的一套工具，`mlx_lm.lora` 是其中的训练入口。[MLX-LM 使用说明](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)

## 1. 先从一条英中记录开始

这一条的编号是 `EK2-34ab1ad169a6c87e82f8`，游戏中的键名是 `learning_medicine_focus_desc`。当时还没给它分配训练或测试用途。这里拿它讲计算过程，项目原译的语义尚未经过独立审核。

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

`source` 是英文原文，`target` 是已有的简体中文译文，`context` 为空。这条说明涉及试剂、身体和灵魂。逐词元输出保存在本机的 `resources/ek2_lora_teaching_example_20260921.local.json`。

## 2. 哪些内容会送给模型？

把翻译要求放在 `system` 消息里，把模块、上下文和英文原文放在 `user` 消息里。训练时，`assistant` 消息装入项目参考译文，供程序检查模型的预测。键名、来源和检查标志保留在语料记录里，便于事后追查。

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

## 3. 为什么“试剂”两个字只有一个编号？

分词器能把常见的连续文字作为一个单位处理。下面的 `encode_messages` 是这个例子自己定义的函数。它分别给“只有题目”和“题目加答案”分词，关闭思考模式，再逐项核对两者的开头是否完全相同。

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

实际得到的两个长度是 103 和 120。前 103 个词元属于提示。余下 17 个包含参考译文和模板结尾。下表只列出译文开头，注意“试剂”整体对应编号 105082。

| 可见文本片段 | token ID | 预测它时已知的译文前缀 |
|---|---:|---|
| 对 | 95895 | 空，只有翻译要求和原文 |
| 试剂 | 105082 | 对 |
| 及其 | 101625 | 对试剂 |
| 使用 | 96402 | 对试剂及其 |
| 方式 | 96760 | 对试剂及其使用 |

模板还会加入角色标记和固定的空思考区块。这些标记帮助模型识别对话结构，训练时不把它们算进译文的预测误差。

当时查阅的 [MLX-LM 数据处理代码](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/datasets.py)没有在 `ChatDataset` 的模板调用处显式指定这两个思考开关。即使保存了同一套消息，也要再核对词元编号，才能确认训练和正式翻译看到了相同的开头。

## 4. 训练时给了答案，模型还要预测什么？

要预测“试剂”，模型只能看到翻译要求、英文和已经给出的“对”。下一个位置，程序把正确的“试剂”接在前面，让模型预测“及其”。这种训练方式叫 teacher forcing。

为了提高效率，程序可以一次送入整条参考译文。因果掩码会挡住每个位置之后的文字，所以模型预测“试剂”时看不到后面的“及其”。真正翻译新句子时，没有人会提供正确的前半句，模型要接着自己已经写出的文字往下写。

```python
# 完整序列一共120个 token，模型输入和标签错开一个位置。
inputs = full_ids[:-1]   # 完整序列的第0至118号 token
targets = full_ids[1:]   # 需要预测的第1至119号 token

# 模型输入第102号位置的输出，负责预测第103号 token：“对”。
# 模型输入第103号位置的输出，负责预测第104号 token：“试剂”。
```

## 5. 怎样衡量一次预测错了多少？

下面是一组**假设数字**。假如模型最初只给“试剂”10% 的概率，后来提高到 60%，这个位置的交叉熵损失会怎样变？

| 模型给“试剂”的概率 | 计算方式 | 损失 |
|---:|---|---:|
| 0.10 | `−ln(0.10)` | 2.303 |
| 0.60 | `−ln(0.60)` | 0.511 |

`ln` 表示自然对数。加上负号以后，模型给正确答案的概率越高，损失就越小。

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

## 6. 两个小矩阵怎样替代一次大规模更新？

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

按 MLX 的行向量写法，先分别算出原来的结果和额外的改变量，再把两者相加。

```python
def lora_projection(x, frozen_projection, A, B, scale):
    original = frozen_projection(x)
    adjustment = (x @ A) @ B
    return original + scale * adjustment
```

`@` 表示矩阵乘法。两个分支在模型内部相加，下一层继续处理相加后的数字。

在已下载模型的文件头里，最后一个 block（索引31）的 `self_attn.q_proj` 逻辑权重形状为8192×2560。这表示输入2560个数、输出8192个数。物理文件使用4-bit打包，因此文件头中的存储形状更小，不改变逻辑维度。

| 本层部分 | 形状 | 参数数量 | 是否训练 |
|---|---|---:|---|
| 原投影权重 | 8192×2560 | 20,971,520 | 冻结 |
| LoRA A | 2560×8 | 20,480 | 更新 |
| LoRA B | 8×8192 | 65,536 | 更新 |
| LoRA 合计 | — | 86,016 | 更新 |

只算这一层，训练的参数从 20,971,520 个减到 86,016 个，约为原投影参数量的 0.41%。这里的 8 代表两个小矩阵之间的维度，限制了改变量的秩。模型能学多少词，不能从这个数字推出。增加秩会增加可训练参数，翻译分数是否提高要看[实际对照](10-SFT参数对照.md)。[LoRA 论文](https://arxiv.org/abs/2106.09685)

## 7. 如何让程序只更新新加的参数？

以下训练伪代码没有执行。为了看清一次计算，例子只给最后一个模块的 `q_proj` 增加 LoRA。正式首轮作用于最后 16 层，具体位置见[当时保存的模块清单](../runs/2026-09-22_sft_01/inputs/adapter_modules.json)。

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

Qwen3.5 同时使用线性注意力和完整注意力，不同层的内部结构有差别。给其他层添加 LoRA 前，先核对实际模块名和参数形状。

当前上游实现将 A 随机初始化、B 初始化为0，所以初始调整量为0。通常第一步 B 能收到梯度，而 A 要等 B 不再为0后才开始收到非零梯度。4-bit 指冻结基座的权重存储；新增 A/B 用浮点数组更新。[LoRA 层实现](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/lora.py)

## 8. 梯度告诉优化器往哪个方向调整？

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

`gradients` 给出损失对 A、B 里每个数字的导数，也就是在当前位置稍微改变这个数字，会怎样影响损失。自动微分沿着计算过程使用链式法则求导。即使原模型权重不变，前向计算和反向传播仍要经过相关层。[MLX 自动微分](https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.nn.value_and_grad.html)

先用最简单的梯度下降理解方向。下面的数值是教学假设，实际训练用的 Adam 还会考虑过去的梯度。

```python
parameter = 0.020000
gradient = -0.3
learning_rate = 0.00001
updated = parameter - learning_rate * gradient  # 0.020003
```

负梯度表示：在当前位置附近，把参数稍微增大会使损失下降。Adam 还会利用历史梯度的趋势和大小调整步长，因此实际数值更新不一定等于这条简单公式。一次更新同时改变许多 LoRA 数字，也不保证每个样本的损失都降低。[Adam 实现说明](https://ml-explore.github.io/mlx/build/html/python/optimizers/_autosummary/mlx.optimizers.Adam.html)

## 9. 从一句扩展到整批译文

下面每次读一条训练样本，省略打乱、补齐和梯度累积。撰写例子时，`training_data_directory` 仍为空，代码里的断言会先要求指定数据目录。实际批次还要记录样本顺序和随机种子。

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

验证时也计算损失，但跳过参数更新。训练中保存的模型版本叫检查点（checkpoint）。先用验证集选好检查点，再用留出的测试集翻译新句子。学过的句子损失下降，只表示模型更倾向于写出这份参考译文。

## 10. 保存后，怎样用它翻译新句子？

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

如果想看这套思路真正用在项目里，可以从[分组和样本数](../data/README_ZH.md)开始，再看[第一轮训练](08-训练记录.md)、[继续训练四轮的结果](09-纯SFT轮数对照.md)，最后核对[常规测试与挑战测试](../README_ZH.md)。

[按问题查其他研究记录](README_ZH.md)
