# Did training receive the same scores as the standalone check?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The scoring service reproduced the 34 diagnostic scores with zero maximum difference. A separate check used four candidates for the same source to test how rewards were combined and returned to training. Full candidate rewards stay local in `real-group-rewards.local.json`.

Use the [result](result.json) and [diagnostic scores](diagnostic-service-scores.json) to check the computation. For translation performance, see the [post-training comparisons](../metricx-queue-20260922/README.md).

## Supporting files

[check_metricx_reward.py](check_metricx_reward.py) · [grpo_client.py](grpo_client.py) · [grpo_rewards.py](grpo_rewards.py) · [manifest.json](manifest.json) · [metricx_reward_worker.py](metricx_reward_worker.py) · [metricx_rewards.py](metricx_rewards.py) · [sft_support.py](sft_support.py) · [worker.log](worker.log)

[Back to reports](../README.md)
