# 扩大真实语料 SFT：rank16 完整优化曲线

本快照来自 `runs/2026-09-23_sft_expanded_rank16_02`，已包含全部6463次优化更新及第0／1000／2000／3000／4000／5000／6000／6463步对同一200条验证文本的参考token加权loss。第6463步loss为 **1.2654120167**，为预列7个训练后节点最低；在生成及独立COMET／BLEU评测完成前，不能据此判断翻译是否更好。

[查看训练图](training-progress.png)；`plot_data.json`、`train_steps_snapshot.jsonl`和各节点`valid_step_*.json`可复核曲线。`manifest.json`记录生成时15个原始文件的SHA256；README不在该哈希列表内。进程内存曲线不包含另一并行训练；本图生成时200条译文尚在产出。

最终test／challenge没有用于本图或选点。
