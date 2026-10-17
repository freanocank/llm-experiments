# Base／Instruct 主四组复验与系统提示正文交叉对照

[English](README.md) | 中文

<!-- directory-readme: v1 -->

固定批次 `system_prompt_crossover_20260919`：16 条主生成、4 项单列库解码核对。两任务、两个 Qwen2.5-7B 模型、原八示例、四种精确输入、MPS/BF16 贪心解码，最多新增 1024 token。没有修改文章，没有做内部机制实验。

先读[报告](主四组复验与交叉对照_报告.md)。原 A/B 共八条输出与两套历史记录均逐 token 一致；Instruct 在本次两任务下的空 system 与完整 system 聊天输入输出相同。格式遵循和翻译语义分开评价，语义评价为 Agent 非独立初评。

## 直接子目录

- [frozen/](frozen/) — 生成前冻结的计划、精确输入、历史记录、模型身份与哈希、旧程序及本地库源码。`models/` 只含 JSON 元数据，不含模型权重。
- [records/](records/) — 16 个逐记录目录，各有精确输入、P、输入 IDs、生成 IDs、两种完整解码和 metadata。
- [implementation_checks/](implementation_checks/) — 四项库核对、中性实际配置、逐 token 比较与 logits 差值。
- [analysis/](analysis/) — 派生的重复证据、全部配对、计数、结论和文章摘录位置。
- [code/](code/) — 输入准备、固定生成、验证、事后分析和打包脚本。生成程序拒绝覆盖已有批次。
- [analysis_code_snapshot/](analysis_code_snapshot/) — 事后分析/交付代码快照，与生成前冻结的程序分开。
- [logs/](logs/) — 准备、生成、模型实际配置、验证和仓库维护日志。

## 本目录文件

- [主四组复验与交叉对照_报告.md](主四组复验与交叉对照_报告.md) — 方法、原四组、诊断对照、16 组配对和结论边界。
- [main_results.jsonl](main_results.jsonl) — 16 条完整主记录，含输入、输出及 metadata。
- [完整输入输出.md](完整输入输出.md) — 全文展示；逐字节来源以 TXT 与 JSONL 为准。
- [正文候选案例.md](正文候选案例.md) — 仅两组候选，现有文章未改动。
- [PLAN.md](PLAN.md)、[旧实现审查.md](旧实现审查.md) — 固定协议及历史实现审查。
- [semantic_review.json](semantic_review.json)、[pair_review.json](pair_review.json) — 保留“不确定”的语义与配对初评。
- [input_validation.json](input_validation.json)、[validation.json](validation.json) — 输入及文件/协议检查，不是语义质量认证。
- [status.json](status.json)、[INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)、[run-manifest.json](run-manifest.json) — 运行完成、资源释放与来源清单。
- `package_manifest.json`、`PACKAGE_CONTENT_VALIDATION.json`、`DELIVERY_VALIDATION.json` — 文件指纹、凭据/权重筛查与 ZIP 回读验证。
- `主四组复验与交叉对照_证据包.zip` 及其 `.sha256` — 本地证据包及校验值；ZIP 不进入 Git，另入本地附件索引。
- `README.md` / `README_ZH.md` — 当前目录的中英文说明。

验证需要原本地分词器资产和已记录的 Python 环境。新推理须新建批次并取得授权，不覆盖或静默刷新冻结证据。历史 Instruct 副本的上游不可变 revision 仍未知；本轮保存了完整本地权重哈希。

[返回上一级说明](../README_ZH.md)
