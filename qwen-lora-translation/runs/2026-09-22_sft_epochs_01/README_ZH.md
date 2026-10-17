# 2026-09-22_sft_epochs_01

[English](README.md) | 中文

<!-- directory-readme: v1 -->

四轮训练与200条逐轮验证已完成。第1轮重放的248个adapter张量与原B完全相同，文件哈希相同。按冻结的轮末valid loss规则选第1轮；新模型重载后loss差0、greedy一致，基座哈希未变。实际输入、输出和日志逐项哈希见run-manifest.json。

- inputs/：配置、顺序、代码与环境快照。
- outputs/：四轮结果、200条逐轮译文、各节点valid loss和技术验证。
- logs/：4,024步更新、事件、评分日志。

[结果](../../reports/sft-epochs-2026-09-22/README_ZH.md)
