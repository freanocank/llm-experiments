"""Synchronize current navigation and evidence guidance; preserve sealed results and article bodies."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
REVIEW = Path(__file__).resolve().parent
BEFORE = json.loads((REVIEW/'preflight.json').read_text())['before']
CHANGED = []


def write(path, text):
    path = Path(path)
    original = path.read_bytes()
    assert hashlib.sha256(original).hexdigest() == BEFORE[str(path)]['sha256'], f'Concurrent change: {path}'
    assert str(path) not in CHANGED
    path.write_text(text, encoding='utf-8')
    CHANGED.append(str(path))


def change(name, replacements):
    path = ROOT/name
    text = path.read_text()
    for old, new in replacements:
        assert text.count(old) == 1, (name, old)
        text = text.replace(old, new, 1)
    write(path, text)


change('repetition-mechanism/behavioral_baseline/README.md', [
 ('# Example Count and Output Behavior', '# Base / Instruct Input Conditions and Output Behavior'),
 ('Compares craft and support outputs across Qwen2.5-7B Base/Instruct, plain/chat input and 0/1/8 examples. Eight examples means eight different completed translation examples.', 'Two separately preserved batches compare craft/support behavior in Qwen2.5-7B Base and Instruct: the earlier 24-record 0/1/8-example ablation and the 16-record system-body/message-structure crossover, with four additional implementation checks. Start with docs/ for the current evidence overview. These counts are not independent task counts.'),
 ('## Subdirectories\n', '## Subdirectories\n\n- [docs/](docs/README.md) — Current cross-batch overview and citation boundaries.\n'),
 ('experiment/ holds the original run and source/ holds earlier controls. analysis/, figures/ and scripts/ support the earlier drafts in article/. evidence_package_20260919/ contains full record-level evidence. This subproject concerns output behavior; removing examples also changes content, length and position.', 'system_prompt_crossover_20260919/ preserves the completed 16-record replication and crossover. All eight original A/B outputs matched both historical sets; four library-prefix checks passed. Instruct produced identical outputs with empty-system and full-system chat inputs on these two tasks, but concise output did not guarantee suitable translation. Semantic assessments are non-independent Agent reviews.\n\nexperiment/ and evidence_package_20260919/ preserve the earlier 24-record example-count batch; source/ holds its historical controls. analysis/, figures/, scripts/ and article/ retain that earlier scope. New results do not retroactively change these files or expand the number of independent tasks. These are behavioral comparisons, not internal-mechanism proofs.')])
change('repetition-mechanism/behavioral_baseline/README_ZH.md', [
 ('# 示例数量与输出行为补测', '# Base／Instruct 输入条件与输出行为'),
 ('比较 Qwen2.5-7B Base／Instruct、普通文本／聊天格式和 0／1／8 组示例下 craft、support 两个案例的输出。八组是八个不同的完整翻译示例。', '这里保留两个独立批次：旧 24 条 0／1／8 示例补测，以及新 16 条系统提示正文／消息结构交叉对照，另有 4 项实现核对。两批都用 Qwen2.5-7B Base／Instruct 和 craft／support 两个任务。先进入 docs/ 阅读当前证据总览；生成条数不等于独立任务数。'),
 ('## 子目录\n', '## 子目录\n\n- [docs/](docs/README_ZH.md) — 当前跨批次总览与引用边界。\n'),
 ('experiment/ 保存原始运行；source/ 保存更早对照。analysis/、figures/、scripts/ 支持 article/ 中的较早草稿；evidence_package_20260919/ 保存逐记录完整材料。这里只讨论输出行为，减少示例同时改变内容、长度和位置。', 'system_prompt_crossover_20260919/ 保存本轮 16 条复验与交叉对照。原 A/B 八条与两套历史输出逐 token 一致，四项库前缀核对通过；Instruct 在这两个任务下的空 system 与含 S 聊天输入输出相同，但更简洁不等于译词更合适。语义评价是 Agent 非独立初评。\n\nexperiment/ 和 evidence_package_20260919/ 保留旧 24 条示例数量批次，source/ 保存其更早对照；analysis/、figures/、scripts/、article/ 仍属于旧批。新结果不回写这些历史文件，也不增加独立任务数。这里讨论输出行为，不把行为对照写成内部机制证明。')])
change('repetition-mechanism/README.md', [
 ('— 0/1/8-example ablation of output behavior.', '— Example-count ablation plus the separately frozen original-four-group replication and system-body crossover.')])
change('repetition-mechanism/README_ZH.md', [
 ('— 0／1／8 组示例与输出行为补测。', '— 示例数量补测，以及单独冻结的主四组复验与系统提示正文交叉对照。')])
change('README.md', [
 ('Two subprojects cover behavioral ablation and mechanism research.', 'Two subprojects cover input-condition behavior (including replication and system-body crossover) and mechanism research.')])
change('.project/README_ZH.md', [
 ('这里分为行为补测与机制研究两个子项目。', '这里分为输入条件的行为研究（含复验与系统提示正文交叉对照）和机制研究两个子项目。')])
for lang in ['md','_ZH.md']:
    name='README.md' if lang=='md' else 'README_ZH.md'
    old='[Return to the parent guide](../README.md)' if lang=='md' else '[返回上一级说明](../README_ZH.md)'
    note=('The new behavioral crossover is documented in [the behavioral study guide](../behavioral_baseline/README.md). Its 16 main records and four implementation checks are separate from the historical behavior copied into this study’s frozen/ directory; they are not additional mechanism-intervention samples.' if lang=='md' else '新行为交叉对照从[行为研究入口](../behavioral_baseline/README_ZH.md)阅读。它的 16 条主生成与 4 项实现核对，和本目录 frozen/ 中引用的历史行为批次分开，不算新增内部干预样本。')
    change('repetition-mechanism/mechanism_study/'+name,[(old,note+'\n\n'+old)])
    note=('These article drafts and 24-record transcripts predate the system-body crossover. Read [current evidence and citation boundaries](../docs/README.md) before reuse; the bodies and static HTML were not rewritten during this documentation update.' if lang=='md' else '这些稿件及 24 条附录早于系统提示正文交叉对照。使用时先读[当前证据与引用边界](../docs/README_ZH.md)；本次文档同步没有改写这些正文或静态 HTML。')
    change('repetition-mechanism/behavioral_baseline/article/'+name,[(old,note+'\n\n'+old)])

index=ROOT/'.project/experiments.json'; data=json.loads(index.read_text())
item=next(x for x in data['experiments'] if x['id']=='base-instruct-shot-ablation')
item['title']='Base / Instruct 输入条件与输出行为'
item['report']='repetition-mechanism/behavioral_baseline/docs/行为实验总览.md'
prefix='repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919'
item['status_sources'] += [prefix+'/status.json',prefix+'/validation.json',prefix+'/DELIVERY_VALIDATION.json']
item['scope']='两个固定任务。旧 24 条示例数量补测与新 16 条主四组复验/系统提示正文交叉对照分批报告；4 项实现核对单列。行为对照不证明内部机制，语义是 Agent 非独立初评。'
item['batches']=[{'run_id':None,'label':'0/1/8-example behavioral ablation','path':'repetition-mechanism/behavioral_baseline/experiment','main_records':24,'report':'repetition-mechanism/behavioral_baseline/evidence_package_20260919/提示词调整与重复生成_补测材料.md'}, {'run_id':'system_prompt_crossover_20260919','label':'Original four groups and system-body/message-structure crossover','path':prefix,'main_records':16,'separate_implementation_checks':4,'report':prefix+'/主四组复验与交叉对照_报告.md','relationship':'Eight A/B records rerun historical conditions; eight records add input conditions. Same two tasks, not 16 independent tasks.'}]
write(index,json.dumps(data,ensure_ascii=False,indent=2)+'\n')

change('.project/docs/实验索引.md', [
 ('| 机制研究首轮及神经元补测 |', '| 主四组复验与系统提示正文交叉对照 | [本轮报告](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md)、[行为总览](../../repetition-mechanism/behavioral_baseline/docs/行为实验总览.md) | [16 条原始生成](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/main_results.jsonl)、[验证](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/validation.json)、[4 项库核对](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/implementation_checks/results.jsonl) | 原 A/B 八条与两套历史输出逐 token 一致；空 system 仍有 system 角色；语义初评与停止分开，不作机制证明 |\n| 机制研究首轮及神经元补测 |'),
 ('上表是阅读索引，不是重算后的实验统计。本次只对既有文件建立维护入口，不调用模型或扩展研究结论。', '本页于 2026-09-19 同步已完成的交叉对照，文档更新没有新增模型调用。旧 24 条、本轮 16 条和单列的 4 项实现检查使用各自分母；八条原 A/B 是复验，不是新任务。行为研究当前入口见[总览](../../repetition-mechanism/behavioral_baseline/docs/行为实验总览.md)。')])
change('.project/docs/重复生成研究索引.md', [
 ('`behavioral_baseline/` 收齐示例数量行为补测；', '`behavioral_baseline/` 收齐示例数量补测和单独冻结的系统提示正文交叉对照；'),
 ('## 各阶段材料\n', '## 各阶段材料\n\n- [当前行为总览](../../repetition-mechanism/behavioral_baseline/docs/行为实验总览.md)：先区分旧 24 条、本轮 16 条和 4 项单列实现核对。\n- [主四组复验与系统提示正文交叉对照](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md)：原 A/B 八条与两套历史输出逐 token 一致；Instruct 两任务的空 system 与含 S 输入分别输出相同。具体 S 非必要不能推成 system 角色无用，support 的更短输出仍有语义问题。\n'),
 ('冻结副本、历史脚本和运行清单保留当时的内容与路径。', '上表只描述旧示例数量批次的来源关系；新 16 条交叉对照没有回写进这些冻结副本，不算机制研究新增样本。\n\n冻结副本、历史脚本和运行清单保留当时的内容与路径。'),
 ('local-drafts目录不属于本仓库，普通 Git 克隆不会自动取得它。', '本轮写作口径见[引用与结论边界](../../repetition-mechanism/behavioral_baseline/docs/引用与结论边界.md)，仅有[两组正文候选](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/正文候选案例.md)。公众号入口与证据说明已同步，文章正文和旧发布包保留原版。\n\nlocal-drafts目录不属于本仓库，普通 Git 克隆不会自动取得它。')])
change('.project/docs/环境与模型.md', [
 ('此解析器不是所有历史脚本都采用。', '2026-09-19 的[系统提示正文交叉对照](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/README_ZH.md)记录了实际 Python 3.12.13、PyTorch 2.14.0、Transformers 5.17.0、MPS/BF16/SDPA 配置。精确模型身份、分词器哈希及本地权重分片 SHA256 见该批 frozen/plan.json；Base 有快照 revision，Instruct 历史本地副本的上游不可变 revision 未记录。该批 frozen/models/ 仅为 JSON 元数据，不是权重目录；旧批没有完整权重哈希的限制仍保留。\n\n此解析器不是所有历史脚本都采用。')])
change('term-sense-interp/HANDOFF.md', [
 ('## 已完成\n', '## 关联行为研究更新：2026-09-19\n\n[主四组复验与系统提示正文交叉对照](../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md)已完成 16 条主生成与单列 4 项库前缀核对。原 A/B 八条与两套历史输出逐 token 一致；Instruct 在本次两个任务下的空 system 与含 S 聊天输入输出相同。support 的单译词/停止改善并不保证角色译义改善，语义判断为 Agent 非独立初评。该批是关联项目的行为证据，不并入本项目 700＋240 或位置对照计数，不含新的内部干预。使用方法见[行为总览](../repetition-mechanism/behavioral_baseline/docs/行为实验总览.md)。\n\n## 已完成\n')])
change('term-sense-interp/docs/实验导读.md', [
 ('本次文档更新日期：2026-09-18。', '本次文档更新日期：2026-09-19；新增关联行为复验入口见第4.8节，其结果不并入原机制批次。'),
 ('## 5. ', '### 4.8 关联行为复验：具体系统提示正文与消息结构\n\n**【真实记录，独立批次】**[主四组复验与交叉对照](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md)固定 craft／support、两个 Qwen2.5-7B 模型和旧八示例，比较原 P、S＋换行＋P、含空 system 的聊天结构、含 S 的聊天结构，共16条主生成。另4项库前缀核对单列；原 A/B 八条与两套历史输出逐 token 一致。\n\nInstruct 在两个任务下，空 system 与含 S 的聊天输入分别生成相同输出。但 support 从普通文本的“辅助位”加续写，变成仅“支持”并结束；按 Agent 非独立初评，格式改善与语义改善不是同一件事。这只说明该段具体 S 正文在这两个固定条件下不是对应输出的必要条件，不能说 system 角色无用或单个标记足够。没有读取或替换内部激活，不能当作循环机制证明。完整分批计数及边界见[行为总览](../../repetition-mechanism/behavioral_baseline/docs/行为实验总览.md)。\n\n## 5. ')])
change('.project/CHANGELOG.md', [
 ('# 维护记录\n', '# 维护记录\n\n## 2026-09-19 — 同步主四组复验与系统提示正文交叉对照文档\n\n- 行为研究说明扩展为旧 24 条示例数量批次与新 16 条交叉对照两条证据线，4 项实现核对单列；原 A/B 八条是重复测量，不扩大独立任务数。\n- 新增行为总览、引用与结论边界；同步中英文项目入口、机器可读批次索引、研究索引、环境来源说明及关联项目导读/交接。\n- 同步公众号材料的版本入口与本轮证据说明；文章正文、静态 HTML、旧发布包和全部封存实验记录保留原样。\n- 文档修改前保存可编辑文件快照与 967 份保护文件指纹；核查记录位于 reviews/20260919-crossover-docs/。本次文档同步没有新增推理。\n')])

roles_path=ROOT/'.project/docs/file-roles.json'; roles=json.loads(roles_path.read_text())
for row in roles['directories']:
    if row['path']=='repetition-mechanism/behavioral_baseline':
        row.update(zh='Base／Instruct 输入条件与输出行为：示例数量补测及系统提示正文交叉对照',en='Base/Instruct input conditions and output behavior: example-count ablation and system-body crossover')
roles['directories'] += [
 {'path':'repetition-mechanism/behavioral_baseline/docs','zh':'当前行为证据总览及引用边界；不新增模型推理','en':'Current behavioral evidence overview and citation boundaries; no new inference'},
 {'path':prefix,'zh':'固定八示例的主四组复验与系统提示正文交叉对照：16 条主生成，4 项实现核对单列','en':'Fixed eight-example four-group replication and system-body crossover: 16 main records and four separate implementation checks'},
 {'path':'.project/reviews/20260919-crossover-docs','zh':'本轮文档同步的来源保护、链接与内容核查','en':'Source preservation, link and content checks for crossover documentation synchronization'}]
roles['files'] = [
 {'pattern':'*/docs/行为实验总览.md','zh':'旧 24 条与新 16 条行为批次的当前总览；原始记录各自保留','en':'Current overview of the separate 24-record and 16-record behavioral batches'},
 {'pattern':'*/docs/引用与结论边界.md','zh':'本轮行为结果的引用来源、允许表述与结论限制','en':'Citation sources, supported wording and limits for this behavioral run'},
 {'pattern':prefix+'/主四组复验与交叉对照_报告.md','zh':'主四组复验、交叉对照、实现检查和全部配对的冻结报告','en':'Sealed report of four-group replication, crossover, implementation checks and all pairings'}]+roles['files']
write(roles_path,json.dumps(roles,ensure_ascii=False,indent=2)+'\n')
(REVIEW/'changed_repo_documents.json').write_text(json.dumps(CHANGED,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'updated_existing_repo_documents':len(CHANGED)},ensure_ascii=False))
