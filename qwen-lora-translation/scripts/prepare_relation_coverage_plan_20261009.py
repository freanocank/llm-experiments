"""Preregister a bounded, CPU-only coverage audit before searching texts."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib
ROOT=Path(__file__).resolve().parents[1]
Q=ROOT/'reports/relation-family-coverage-20261009'
Q.mkdir(exist_ok=False)
files=[
 'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/train_sft.jsonl',
 'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl',
 'data/prepared/ek2-deployment-errors-round2-v2-20261008/preference-pairs.json',
 'data/prepared/ek2-real-v0.1/ids/valid.jsonl',
 'data/prepared/ek2-real-v0.1/ids/test.jsonl',
 'data/prepared/ek2-real-v0.1/ids/challenge.jsonl',
 'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/valid.jsonl',
 'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl',
 'reports/deployment-error-mining-20261008/source-candidates.json',
 'reports/deployment-error-mining-round2-20261008/source-candidates.json',
 'reports/training-error-mining-20261004/source-candidates.json',
 'reports/training-error-mining-round2-20261004/source-candidates.json',
 'reports/semantic-preference-mining-20260928/review-round1.json',
 'reports/semantic-preference-mining-20260928/review-round2.json',
 'reports/semantic-preference-mining-20260928/review-round3.json',
 'reports/coverage-preference-mining-20261003/review-round1.json',
 'reports/coverage-preference-mining-20261003/review-round2.json',
 'reports/precision-free-generation-20261009/decision-after-review.json',
 'reports/precision-free-generation-20261009/workbook-postcommit-check.json',
]
families=[
 {'key':'permission_prohibition','pattern':r'\b(?:not|never|cannot|can\x27t|may not|must not)\b.{0,40}\b(?:allow\w*|permit\w*|enter|land|leave)\b|\b(?:forbid\w*|prohibit\w*)\b','caveat':'许可/禁止线索不保证词条确实含该关系。'},
 {'key':'passive_agent','pattern':r'\b(?:stopped|prevented|defeated|captured|killed|attacked|sacrificed|forced)\b.{0,50}\bby\b','caveat':'by也可能时间或方式，必须读全文。'},
 {'key':'audience_request','pattern':r'\b(?:audience|petition\w*)\b','caveat':'audience也可能观众，并非全是求见。'},
 {'key':'mortal_scope','pattern':r'\bmortal(?:s|kind)?\b','caveat':'mortal可作形容词或不同设定概念，不能自动等同凡人纠错。'},
 {'key':'seal_instrument','pattern':r'\bseals?\b','caveat':'seal可为动物、封印或印章，不能以命中当正确工具关系。'},
 {'key':'dynamic_proposition','pattern':r'\b(?:that|if|unless|because)\s+\[[^\]\r\n]+\]','caveat':'动态字段后可能仍有谓语，需核实未知展开的边界，不能推断实际UI。'},
]
doc=ROOT/'docs/47-同类语义关系训练覆盖核查.md'
doc.write_text('''# 同类语义关系训练覆盖核查

2026-10-09。docs/46完整生成显示，精度变化带来16/27文本变化，却同时破坏狼熊关系及祭司字段；此前刷新负例、局部正向/抑制项与上下文仍未产生稳定收益。下一问题转为：已有训练材料是否覆盖相同语义关系，还是仅包含少量孤立失败例？这是假设，不先宣布数据不足是原因。

本阶段只做CPU覆盖盘点和有界语义复核，不训练、不生成、不评分。只读取已冻结训练侧SFT6928与GRPO1003两个canonical文件，以及原61偏好对和已审阅候选的身份。不要读取包含全部项目文本的annotations或challenge正文。开发200、已暴露300的身份及规范原文用于隔离，challenge只读ID/组元数据。

预先固定六类英文线索：许可/禁止，被动施受关系，求见/请愿，mortal范围，seal工具，动态命题。完整正则在plan.json，按各训练来源报告原始命中条目和独立组、重叠及既有偏好覆盖。正则只是检索，不是语义标签，数字不称标注准确率或数据质量。

从SFT/GRPO并集以固定SHA顺序、每组至多一条、每类至多6条（总上限36）提取完整原文和未改写项目译文供阅读；排除原61、旧检索及已复核来源的ID/组/规范原文。不足不补造或放宽。所选仍是历史训练侧材料，不叫全新未见数据，更不是评测样本。保留所有命中和未选择原因，记录来源哈希。

独立CPU核查来源哈希、数量、全字段原样、分组唯一和评测隔离后，实际逐条读全量候选，记录真匹配/误命中、原译能否支持关系、版本或UI疑点。助手判断不是人工金标，不改写目标。只有至少8条可靠原译、至少3类且每类至少2独立组，才考虑单独登记后续训练干预；这不是自动开训门槛。未达标保留负结果，不能为凑数把近义风格当错误、重复旧五条或把模型输出当金标。

训练方法、起点和预算在覆盖证据之后另行登记，不先盲加轮数或强度。已有开发及回归均非独立确认，DeepSeek缓存和历史生成设置保持。完成盘点与语义阅读后再留档图表与人工评价列；准备、CPU核查、语义复核、训练四种状态分别记录。
''')
sources=[{'path':str((ROOT/f).resolve()),'sha256':hashlib.sha256((ROOT/f).read_bytes()).hexdigest()} for f in files+[str(doc.relative_to(ROOT))]]
plan={'status':'REGISTERED_BEFORE_RETRIEVAL','utc':datetime.now(timezone.utc).isoformat(),'hypothesis':'Check source relation coverage before deciding another local training intervention; sparse coverage is unproven.',
 'train_files':files[:2],'preference_file':files[2],'protected_id_files':files[3:6],'exposed_body_files':files[6:8],
 'prior_review_files':files[8:17],'families':families,'selection_seed':'relation-family-coverage-20261009','per_family_cap':6,'max_candidates':36,
 'selection':'Fixed family order, SHA of seed + segment_id within family; globally one leakage group, exclude prior reviewed IDs/groups/NFKC source. No replacement for shortages.',
 'gate_for_considering_future_training':{'retained_real_pairs':8,'families':3,'independent_groups_each_family':2},
 'sources':sources,'model_loads':0,'GPU_calls':0,'new_translations':0,'training_updates':0,'COMET_calls':0,'API_calls':0,'challenge_body_read':False}
(Q/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
(Q/'state.json').write_text(json.dumps({'status':'REGISTERED_RETRIEVAL_NOT_RUN','utc':plan['utc'],'pid':None,'candidate_reviewed':0,'training_updates':0},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'plan':str(Q/'plan.json'),'sha256':hashlib.sha256((Q/'plan.json').read_bytes()).hexdigest()}))
