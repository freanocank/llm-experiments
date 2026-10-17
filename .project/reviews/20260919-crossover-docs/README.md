# 主四组复验文档同步记录

日期：2026-09-19。用户要求更新相关文档。本次只读取已完成结果，更新说明、索引和公众号材料证据入口；没有模型调用或文章正文改写。

## 更新范围

- 项目双语 README、行为研究入口、机器可读批次索引、实验/研究索引与环境来源说明。
- [行为总览](../../../repetition-mechanism/behavioral_baseline/docs/行为实验总览.md)和[引用边界](../../../repetition-mechanism/behavioral_baseline/docs/引用与结论边界.md)，旧 24 条、新 16 条、4 项实现核对分开计数。
- 关联项目的交接与导读；公众号目录的五个阅读入口及本轮证据说明。后续稿件版本已列出，正文不默认包含新复验。
- 注意力头后续批次总索引的过时“仍在运行”说明，已用实际 complete 状态、本批 PASS 与原始记录哈希核对后更正。

## 保护与核查

修改前对 24 份现有文档保存本地快照，记录 967 份保护文件的字节数与 SHA256。保护集包括旧冻结证据、新交叉对照完整批次、公众号正文、HTML、作者留存和原 ZIP；不刷新旧指纹。

[validation.json](validation.json)记录逐文件保护、文档链接和 24／16／4 计数核查；[preflight.json](preflight.json)保存修改前指纹；`changed_repo_documents.json` 与 `changed_manuscript_guides.json`记录文档范围。文档更新脚本只用于记录这次操作，带修改前指纹检查，不应当作重复覆盖工具。

[仓库检查](repository_check.json)另保留全仓状态。根目录既有 `repetition-mechanism.zip` 触发根目录规范提示，属于本轮之前已有的唯一错误；未移动或改写它。文档与证据校验通过不表示该目录提示已消失，也不等于翻译语义通过独立审核。
