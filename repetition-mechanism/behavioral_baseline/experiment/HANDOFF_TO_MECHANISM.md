# 行为补测与可解释性研究的交接

更新：24 条行为补测于 2026-09-19 全部完成，八条原对照逐 token 一致。用户要求另起目录后，整批已无损迁入 `/workspace/llm-translation-lab/base-instruct-shot-ablation/experiment/`。本目录 `INFERENCE_RELEASED.json` 已为 `released=true`；所有当前数据从本目录读取。机制研究的最终目录是 `/workspace/llm-translation-lab/repetition-mechanism/`。下文保留启动时的路径记录供追溯，不再使用旧补测路径。

用户于 2026-09-19 明确分工：当前任务补做减少提示词示例组数的行为实验并完善第一篇文章；另一个独立任务研究底层原理。不要将两者混写。

## 可直接使用的目录

- 项目：`/workspace/llm-translation-lab/term-sense-interp`（已从 Desktop/term-sense-interp 迁移）。
- 文章：`/workspace/local-drafts`。
- 最新既有文章：`Base与Instruct_公众号案例展开包/Base与Instruct_公众号发布稿_案例展开版.md`；原始大稿 `会翻译，为什么还不一定按要求翻译——Base与Instruct初稿.md`。
- 8 组旧行为数据：`results/article_factorial_20260918/long_examples.jsonl`（8 条，craft/support × Base/Instruct × plain/chat）；`results/article_longgen_20260918/plan.json` 含模型身份、解码来源。
- 本次行为补测：`results/article_shots_20260919/`，0/1/8 组，单组保留 sunset，24 条全部重新生成；冻结输入、计划、输出及检查将保存在这里。
- 既有机制方法：`results/completion/interpretability/`、`results/replication_20260918/`、`results/position_controls_20260918/`。先读 `HANDOFF.md` 和 `docs/实验导读.md` 确认证据边界。
- 原对话：`6aad48fd-377c-83e9-8142-a987a0205b38`，题名《Base与Instruct区别》，可用 read_thread 读取。

## 资源协调与编辑边界

主任务 ID：`export-02`。

本机共享 MPS 和统一内存。主任务先跑 24 条行为补测；在本目录 `INFERENCE_RELEASED.json` 存在且表明 released=true 之前，机制任务仅做文献、已有数据检查、实验设计和代码准备，暂不加载模型。无需打断用户询问；可通过 send_message_to_thread 协调。不要以旧进程状态推定本轮已释放。

机制任务使用独立输出目录 `results/article_repetition_mechanism_20260919/`。不修改主任务补测目录、旧冻结数据和公众号文章。必要的项目入口更新先协调，避免同时改同一文件。

研究先区分：译词后没有结束、后续例题续写、循环形成及维持。固定模型时参数不随输入改变；变化的是激活和输出分布。不同示例组数的行为差异以实际结果为准，不预定哪组正常或复读。固定回答前缀的诊断应与自然生成分开；对齐功能位置而非绝对 token 索引。观察内部差异不能直接视为因果解释；干预应有自替换、同类来源、匹配扰动及反向对照。中间层投影不是层内独立决策；只通过让模型结束消除后续重复不能证明循环维持机制。

机制任务可在本地既有模型范围自主推进，无需下载新模型、调用付费 API 或发表内容。结果中明确区分实测、推断和未验证。
