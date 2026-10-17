# 并列分数核验修正

2026-10-16。首次验收3448/3449通过，一项失败源于验证程序把topk列表第一项当作唯一argmax。失败记录保留于verification_v1_failed.json；冻结代码与原始推理记录未改。

patch_b22_mlp_reverse中，辅助（104650）与支援（106385）均为19.75。torch.argmax选首个最大值，即较小token ID 104650；topk对并列项的顺序与此不同。原推理按argmax选择辅助，记录一致。

校验v2比较实际选择分数与最高分，并核对并列项中最小token ID，不再假设topk首项唯一。修正只涉及验证算法，不修改任何阈值、译词或实验单位。新校验程序：../audit/validate_analyze_v2.py。
