# 纯 SFT 轮数对照

2026-09-22，按用户追加要求，将已完成的SFT记为第1轮，另比较2／3／4个完整epoch，不加入GRPO。

| 系统 | 完整遍历次数 | 累计更新数 | 训练语料 |
|---|---:|---:|---|
| SFT-1／原矩阵B | 1 | 1,006 | 同一份1,006条真实train_sft |
| SFT-2 | 2 | 2,012 | 相同 |
| SFT-3 | 3 | 3,018 | 相同 |
| SFT-4 | 4 | 4,024 | 相同 |

模型、rank8、最后16层、LoRA scale20、batch1、学习率1e-5及非思考prompt保持一致。每轮重新打乱相同训练集，使用一个seed42随机生成器。每轮保留adapter和Adam状态，记录loss、梯度、token、耗时、Metal内存及200条valid的COMET／BLEU／chrF。所有轮次都报告，包括退步结果。

原批次未保存Adam状态，不能把“重置优化器后再训练”冒充连续训练。因此新批次从同一基座重放第1轮，要求第1轮adapter张量与原批次逐项相等，再连续训练2–4轮。这部分重复计算单列为重放开销，不是新增训练数据。第1轮相同时复用已完成的200条B译文及分数。

各轮固定使用轮末checkpoint。选择规则为四个轮末checkpoint中valid assistant-token加权loss最低者，完全相同时选较早轮次。COMET和BLEU报告但不用于本轮调参。test／challenge不参与选择。

原六系统矩阵中的B仍为第1轮，C／D仍从相同的原B出发，避免把训练轮数与GRPO混为一个变量。多轮纯SFT是单独的扩展矩阵。共享资料条件尚未执行。

此表检验重复学习相同语料的效果。它尚不是与GRPO在新增训练语料、生成token数和计算量上全部匹配的算法对照；不能单凭“轮数相同”声称训练预算相同。

冻结设置：[sft_epochs_20260922.json](../configs/sft_epochs_20260922.json)。工作簿入口：[Excel记录](../reports/workbook-2026-09-22/README_ZH.md)。运行脚本：[run_sft_epochs.py](../scripts/run_sft_epochs.py)。当前结果以对应run-manifest及日志为准。

已完成四轮，按冻结规则选中第1轮，详见[结果与限制](../reports/sft-epochs-2026-09-22/README_ZH.md)。四轮训练loss持续降低，但验证loss上升，COMET与BLEU没有得到额外改善。后续若使用更新的数据，从第1轮及对应Adam状态另起批次，原始结果保留；旧数据续训与旧／新混合应保持其他设置和训练token预算可比。混合比例仍是待检验方案，尚未开始新的训练。当前有9,255条规则初筛通过、属于储备分组的候选，不含已留出的valid／test／challenge及GRPO分组。

2026-09-22参数讨论，**候选方案，未执行**：优先核对原文／译文版本与语义、清理错配，并从储备分组补充真实事件、对话、选项和结果提示。当前证据显示训练拟合增强而验证退步，不能据此认定rank8容量不足，也不能保证4B在项目新文本上超过DeepSeek。先从相同第1轮及Adam状态比较旧语料续训与旧／新混合，匹配训练目标token预算，固定rank8、最后16层、scale20、batch1、lr1e-5及推理输入；再固定选定训练集单独比较lr1e-5与5e-6。新批次开始前固定验证频率、停止规则和选择标准，避免自动再跑四轮。以上数值是小范围试验点，非已验证最优值。

实际实现已沿调用链核对：`run_ek2_sft.py::attach_adapter` → `mlx_vlm.trainer.adapter_utils.linear_to_lora_layers` → `mlx_vlm.trainer.lora_layers.LoRALinear`，前向为`y = base(x) + scale * ((x @ A) @ B)`，因此本项目的scale20是直接乘20，不是alpha20；按alpha/r记法，rank8时对应alpha160，仅指缩放公式。不能直接修改已有adapter的scale并假定起点模型不变。后续rank8／16或最后16／32层应另做容量对照，从相同基座、数据和预算分别训练；如要迁移已有adapter，必须明确迁移方法并验证前向一致。微batch1＋梯度累积4可作为后续稳定性试验，但当前循环尚未实现；需要声明梯度归一化方式、token预算及更新次数，不能视为与batch1完全相同。任何新增脚本上下文都应单列输入条件，并向DeepSeek提供相同可用信息。最终结论仍使用留出的test和盲评，不把已查看的valid难例加入训练。
