"""Update manuscript navigation/evidence notes only; do not edit article bodies or archives."""
from pathlib import Path
import hashlib,json

REVIEW=Path(__file__).resolve().parent
BEFORE=json.loads((REVIEW/'preflight.json').read_text())['before']
ROOT=Path('/workspace/local-drafts')
contents={
'README.md':'''# local-drafts

阅读现有稿件，从[Base／Instruct 稿件与证据导航](01_Base与Instruct/README.md)进入；使用本轮实验结论，先读[主四组复验证据更新说明](01_Base与Instruct/主四组复验_证据更新说明.md)。后续单独写循环维持机制，从[重复生成专题](02_重复生成专题/README.md)开始。

| 目录或材料 | 用途 |
| --- | --- |
| [00_选题与规划](00_选题与规划/README.md) | 系列定位、选题地图和首篇编排建议 |
| [01_Base与Instruct](01_Base与Instruct/README.md) | 已整理的 Markdown／HTML 包，以及后续修订版与本轮证据入口 |
| [02_重复生成专题](02_重复生成专题/README.md) | 串起示例数量补测、系统提示正文交叉对照和内部机制研究 |
| [90_历史稿与旧资料包](90_历史稿与旧资料包/README.md) | 旧正文、重排稿和早期打包版本 |
| [附件](附件/README.md) | 早期图表、完整冻结附录、来源核查和历史制作脚本 |
| [游戏本地化完整修订包](Base与Instruct_游戏本地化完整修订包/修订与使用说明.md) | 后续游戏本地化视角的 Markdown、HTML 与使用说明 |
| [主线精简单页版](Base与Instruct_主线精简公众号版.html) | 已有后续 HTML 版本；其他两个单页版本见稿件导航 |

2026-09-19 本轮已完成 16 条主生成与四项单列实现核对：原 A/B 八条与两套历史输出均逐 token 一致；Instruct 两任务的空 system 与含 S 消息结构分别输出相同。格式、停止与译词是否合适需要分开，不能由本轮行为结果宣称 system 角色无用或已解释循环内部机制。

本次同步的是说明、证据入口与版本导航，文章正文、静态 HTML、作者留存和既有 ZIP 均保留原样；现有正文不能默认视为已纳入本轮交叉对照。Markdown 与 HTML 是静态版本，不会自动同步。“发布包”是文件名，不表示已经发布；插图占位与使用限制以各包自身说明为准。

历史附件保留原位置，旧 JSON 和冻结脚本里的绝对路径继续作为当时来源记录。首次整理记录见[2026-09-19 整理与去重记录](../exps/.project/reviews/20260919-editorial/RESULT.md)；本轮文档同步与保护核查见[文档更新记录](../exps/.project/reviews/20260919-crossover-docs/README.md)。
''',
'01_Base与Instruct/README.md':'''# Base／Instruct：稿件与证据导航

**本轮复验证据已更新，以下文章正文保持原版本。** 先读[主四组复验证据更新说明](主四组复验_证据更新说明.md)，再选择要继续编辑或阅读的稿件。

## 现有稿件版本

| 版本 | 阅读／编辑入口 | 配套说明 |
| --- | --- | --- |
| 已整理的“最新修订发布包”（历史文件名） | [Markdown](Base与Instruct_最新修订发布包/Base与Instruct_公众号最新修订稿.md)、[HTML](Base与Instruct_最新修订发布包/Base与Instruct_公众号排版版_最新修订稿.html) | [修订说明](Base与Instruct_最新修订发布包/修订说明与使用方法.md)、[ZIP](Base与Instruct_最新修订发布包.zip) |
| 后续游戏本地化完整修订包 | [Markdown](../Base与Instruct_游戏本地化完整修订包/Base与Instruct_游戏本地化完整修订稿.md)、[HTML](../Base与Instruct_游戏本地化完整修订包/Base与Instruct_游戏本地化公众号排版版.html) | [使用说明](../Base与Instruct_游戏本地化完整修订包/修订与使用说明.md)、[ZIP](../Base与Instruct_游戏本地化完整修订包.zip) |
| 逐层对照单页版 | [HTML](../Base与Instruct_逐层对照公众号版.html) | 现有独立 HTML，不假定与上面的 Markdown 逐字一致 |
| 输入格式澄清与文末总览单页版 | [HTML](../Base与Instruct_格式澄清与文末总览公众号版.html) | 现有独立 HTML，引用新结论前核对本轮证据 |
| 主线精简单页版 | [HTML](../Base与Instruct_主线精简公众号版.html) | 现有后续 HTML，保留自己的正文与排版 |

本次核对：第一个包的 6 个内容文件、第二个包的 5 个内容文件分别与各自 ZIP 逐字节一致；两包及三个独立 HTML 均未改写。版本名中的“最新”不表示它已包含后来完成的实验，也不表示已发布。

## 本轮证据

- [本地证据更新说明](主四组复验_证据更新说明.md)：方法、主要结果和文章可用边界。
- [行为总览](../../exps/repetition-mechanism/behavioral_baseline/docs/行为实验总览.md)：旧 24 条与新 16 条分批计数，四项实现检查另计。
- [完整复验报告](../../exps/repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md)：全部四组和交叉配对，不只挑改善案例。
- [仅两组正文候选](../../exps/repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/正文候选案例.md)：craft 与 support，语义是 Agent 非独立初评。

第一篇的现有主体聚焦 Base／Instruct 与实际输入。较早包中移出的 0／1／8 示例小节仍放在“作者留存”，由[重复生成专题](../02_重复生成专题/README.md)引用；本轮行为证据不自动成为循环机制证明。

返回[总入口](../README.md)。
''',
'02_重复生成专题/README.md':'''# 重复生成专题：写作材料入口

这里汇集后续单独成文的材料，尚未新增一篇完整文章。实验原件集中在 `exps/repetition-mechanism`；本文是阅读导航。

旧行为实验已经并入同一研究文件夹，分为 `behavioral_baseline/` 和 `mechanism_study/` 两个子项目，各自保留批次。2026-09-19 新增的系统提示正文交叉对照属于行为研究，没有回写进早期机制实验的冻结来源。

| 阅读顺序 | 材料 | 能回答的问题 |
| --- | --- | --- |
| 1 | [当前行为实验总览](../../exps/repetition-mechanism/behavioral_baseline/docs/行为实验总览.md) | 旧 24 条、本轮 16 条、四项实现核对的关系与结论边界 |
| 2 | [主四组复验与系统提示正文交叉对照](../../exps/repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md) | 原四组能否重现；具体 S 正文与完整消息结构怎样条件化输出 |
| 3 | [0／1／8 示例行为补测](../../exps/repetition-mechanism/behavioral_baseline/evidence_package_20260919/提示词调整与重复生成_补测材料.md) | 减少示例后，翻译、重复和停止怎样变化 |
| 4 | [较早第一篇移出的示例删减小节](../01_Base与Instruct/Base与Instruct_最新修订发布包/作者留存/后续专题_移出的示例删减小节.md) | 旧写作铺垫；不是本轮新增结果或机制研究全文 |
| 5 | [首轮机制研究报告](../../exps/repetition-mechanism/mechanism_study/REPORT.md) | 内部状态替换与 FFN 补测的局部证据和控制限制 |
| 6 | [循环为什么维持：第二轮报告](../../exps/repetition-mechanism/mechanism_study/attention_history/REPORT.md) | 读取循环历史是否维持原句、候选注意力头是否解释自然循环 |

本轮原 A/B 八条与两套历史输出逐 token 一致。Instruct 在两个任务下，空 system 与含 S 的 B 分别输出相同；这只限制对那段具体 S 正文的解释，不能说 system 角色无用。support 更短的输出是“支持”，语义初评并未改善。四个配对方向、无效及恶化结果都应保留。

第二轮机制报告记录的四个案例支持“读取循环历史参与维持具体原句”；打断原句后仍可能形成新重复，不能写成“已完整解释并解决复读”。本轮行为复验没有新增内部干预，不能用它补齐机制证明。

查本轮全文，用[16 条真实输入输出](../../exps/repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/完整输入输出.md)；查旧批，用[旧批全部记录](../../exps/repetition-mechanism/behavioral_baseline/evidence_package_20260919/全部记录_完整输入输出.md)。写作时同时读[引用与结论边界](../../exps/repetition-mechanism/behavioral_baseline/docs/引用与结论边界.md)，查目录关系用[研究索引](../../exps/.project/docs/重复生成研究索引.md)。

返回[local-drafts总入口](../README.md)。
'''
}
for name,text in contents.items():
 p=ROOT/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==BEFORE[str(p)]['sha256'],str(p)
 p.write_text(text,encoding='utf-8')
for name,addition in [
 ('附件/README.md','\n2026-09-19 新完成的系统提示正文交叉对照没有回写进这些历史附件。新报告、16 条主记录、四项实现核对和证据包，请从[本轮证据说明](../01_Base与Instruct/主四组复验_证据更新说明.md)进入。\n'),
 ('00_选题与规划/README.md','\n2026-09-19 的[主四组复验证据更新](../01_Base与Instruct/主四组复验_证据更新说明.md)可供选题和论证使用；原规划与正文保留原版本。关于“循环为什么维持”的结论仍须引用对应机制研究，不能由新行为对照代替。\n')]:
 p=ROOT/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==BEFORE[str(p)]['sha256'],str(p)
 p.write_text(p.read_text()+addition,encoding='utf-8')
(REVIEW/'changed_manuscript_guides.json').write_text(json.dumps([str(ROOT/n) for n in [*contents,'附件/README.md','00_选题与规划/README.md']],ensure_ascii=False,indent=2)+'\n')
print('Updated 5 manuscript guides; article bodies, HTML and archives untouched.')
