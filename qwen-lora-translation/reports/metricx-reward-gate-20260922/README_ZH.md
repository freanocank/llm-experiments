# 训练程序收到的分数和独立评分一致吗？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

同一批 34 项诊断输入通过评分服务重新计算后，与先前结果的最大差值为零。另取同一原文的四个候选，检查各项奖励能否合成并交给训练程序。完整候选及其奖励保留在本机的 `real-group-rewards.local.json`。

[运行结果](result.json)和[诊断分数](diagnostic-service-scores.json)能核对计算过程。译文有没有变好，要看[实际训练后的比较](../metricx-queue-20260922/README_ZH.md)。

## 相关文件

[check_metricx_reward.py](check_metricx_reward.py) · [grpo_client.py](grpo_client.py) · [grpo_rewards.py](grpo_rewards.py) · [manifest.json](manifest.json) · [metricx_reward_worker.py](metricx_reward_worker.py) · [metricx_rewards.py](metricx_rewards.py) · [sft_support.py](sft_support.py) · [worker.log](worker.log)

[返回报告索引](../README_ZH.md)
