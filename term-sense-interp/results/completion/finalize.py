from pathlib import Path
import json,hashlib,datetime,collections,shutil,zipfile
ROOT=Path(__file__).resolve().parents[2]; B=ROOT/'results/completion'
OUT=Path('/home/researcher/Documents/Codex/2026-09-17/term-sense-interp-completion/outputs');OUT.mkdir(parents=True,exist_ok=True)
def read(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=json.loads((B/'status.json').read_text());v=json.loads((B/'evidence/independent_verification.json').read_text())
assert s['state']=='complete' and all(j['state']=='complete' for j in s['jobs'])
assert v['verified']==v['planned']==15 and not v['failed_verification']
old=ROOT/'results/analysis/freegen_freegen-14bi.jsonl';new=ROOT/'results/analysis/freegen_completion-14bi-missing1353-v1.jsonl'
a=read(old);b=read(new);combined=read(B/'freegen_14bi_combined_view.literal-v2.jsonl')
key=lambda r:(r['term'],r['condition'])
assert len(a)==300 and len(b)==1353 and not(set(map(key,a))&set(map(key,b)))
assert len(set(map(key,a+b)))==len(combined)==1653
by_source={str(p.relative_to(ROOT)):(p,read(p)) for p in [old,new]}
for r in combined:
 p,rows=by_source[r['source_file']]; orig=rows[r['source_line']-1]
 assert key(r)==key(orig) and r['gen']==orig['gen'] and r['source_sha256']==sha(p)
 assert r['run_identity']==('legacy_not_verified' if p==old else 'verified_run_identity')
models={}
for j in s['jobs']:
 m=json.loads((ROOT/j['output']).with_suffix('.run.json').read_text());i=m['identity'];p=Path(i['model_path'])
 for name,h in i['model_config_tokenizer_sha256'].items():assert sha(p/name)==h
 for name,stats in i['weight_file_stats'].items():
  f=p/name;st=f.stat();assert [str(f.resolve()),st.st_size,st.st_mtime_ns]==stats
 models[str(p)]={'config_tokenizer_hashes_unchanged':True,'weight_size_mtime_unchanged':True,'full_weight_byte_hash_checked':False}
hashes=json.loads((B/'evidence/historical_hashes.json').read_text());assert all(sha(ROOT/p)==h for p,h in hashes.items())
now=datetime.datetime.now().astimezone().isoformat()
accept={'accepted_at':now,'planned_jobs':15,'complete_jobs':15,'failed_jobs':0,'missing_jobs':0,'planned_result_units':sum(j['expected_keys'] for j in s['jobs']),'complete_result_units':sum(j['actual_keys'] for j in s['jobs']),'smoke_jobs_in_plan':2,'additional_initial_freegen_smoke_units':2,'historical_files_unchanged':len(hashes),'combined_view_row_provenance_verified':1653,'models':models,'human_semantic_blind_review':'not_done'}
(B/'evidence/final_acceptance.json').write_text(json.dumps(accept,ensure_ascii=False,indent=2))
# The source index binds final files, run identities, and log paths.
index=[]
for j in s['jobs']:
 p=ROOT/j['output'];mp=p.with_suffix('.run.json')
 index.append({'name':j['name'],'output':j['output'],'sha256':sha(p),'run_manifest':str(mp.relative_to(ROOT)),'run_manifest_sha256':sha(mp),'signature':j['signature'],'keys':j['actual_keys'],'log':j['log']})
(B/'evidence/final_source_index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2))
lines=['# 实验补完最终验收报告','',f'验收时间：{now}。工作目录：`{ROOT}`。','',
'**本轮计算与工程验收完成。15/15 项通过，失败 0，缺失 0。** 包含13项正式推理和2项候选计分对照测试；共35,680个结果单元（含对照测试4条），另有正式启动前14Bi烟测2条。不同实验的单元不能合计解释成样本词数。','',
'14B-Instruct缺失1353条已补齐，与旧300条交集0、并集1653。旧300条身份仍未验证，合并视图逐行标注来源，**不把新旧混成统一准确率**。本轮没有完成独立人工语义盲审，也没有建立“模型本来知道但没调用”的机制证明。','',
'## 完成清单','', '| 项目 / 新版本 | 计划单元 | 完成 | 失败 | 缺失 |','|---|---:|---:|---:|---:|']
for j in s['jobs']:lines.append(f"| {j['name']} | {j['expected_keys']} | {j['actual_keys']} | 0 | 0 |")
lines+=['','每项的确切文件、SHA-256、运行指纹和日志见 `evidence/final_source_index.json`；独立检查详情见 `evidence/independent_verification.json`。正式计分为bfloat16；两个小模型计分对照为float32，单独报告。没有量化、模型下载或新增费用。','',
'## 新旧来源与替代范围','',
'| 历史结果 | 新版本 / 处理方式 | 使用边界 |','|---|---|---|',
'| freegen_freegen-14bi.jsonl，旧300条 | 新completion-14bi-missing1353-v1的1353条；freegen_14bi_combined_view.literal-v2.jsonl提供组合视图 | 旧300条标legacy_not_verified，新1353条有完整运行身份；分层统计 |',
'| exp224-05b / exp224 / exp224-7b 的旧soft字段；wordlevel_exp224-14b整串辅助口径 | score-05b-v1、score-15b-v1、score-7b-v1、score-14b-v1 | 完整候选直接接提示词，不额外加空格；记录逐token概率。旧soft图需重新制作 |',
'| exp224-7b-cond7、exp224-14b及其cond7的big层曲线 | completion-7b-lens-v1、completion-14b-lens-v1，各1717条 | 末层重新归一化，保留逐单元自检和明确层号 |',
'| 四个尺度instruct的术语位置字段 | completion-{05b,15b,7b,14b}i-fields-v1 | 每条通过聊天模板位置验证；不是自由生成实验 |',
'| patching/exp224、exp224-7b | completion-15b-patch-v2、completion-7b-patch-v2，各8800条 | 新答案位、位移匹配控制设计；不可与旧干预结果混报 |',
'| 已保存生成文本的四份wordlevel结果 | saved_wordlevel_rejudged/*.literal-v2.jsonl，共6054条 | 仅重新贴保守标签，未重新推理；历史身份仍未验证。Yi原文件只有1350条，不宣称跨家族实验齐全 |',
'| 8565条旧自由生成的重判、item均值修复 | 复用results/repair_20260917/及其dsh002/evidence/claim_recheck.json | 不重复推理，不把字面匹配称准确率 |','',
'## 验证证据','',
'- 45项既有测试通过，日志：`logs/tests.log`。3434个候选续写的边界检查无空候选、无前缀合并。',
'- 省内存候选计分先与16_wordlevel.py的完整计分对照，float32最大差6.67572021484375e-06；正式各模型首条还检查了选定位置输出与完整输出一致。没有改变候选概率定义。',
'- 所有15项均完成预期键集合，未发现重复键、缺失键或指纹不匹配；所有候选计分均为有限数值。模型配置与分词器哈希、权重文件大小与修改时间再次核对；并未重新逐字节哈希全部权重，不把身份保护等同于独立模型真实性认证。',
'- 两组patching的自替换最大绝对变化均为0；随机/跨术语对照距离与真实移植距离比：1.5B为0.9814–1.0269，7B为0.9878–1.0167，均在5%检查阈值内。每组末层1100条保留原始记录但不进入汇总。',
'- 本轮开跑时留存的25份原始数据/历史结果文件哈希均未变；四份旧wordlevel重判亦逐份保存源哈希和来源行号。学习文档未改。','',
'## 哪些数据可重新制作博客图表','',
'| 图表 | 可用数据 | 必须说明 |','|---|---|---|',
'| 各尺度候选分数的条件比较 | summaries/candidate_scores.csv | 同模型同指标比较；soft首token、长度归一整串、未归一整串是不同指标，不能混成一个量表 |',
'| 7B/14B逐层读数曲线 | summaries/lens_curves.csv | 使用新曲线；读数是描述性探针，不是“知道”的直接证据 |',
'| 主读数及配对条件差值 | summaries/primary_readout.csv、paired_condition_differences.csv | cond6−cond7仅为条件差值，不能解释为复制贡献；实际配对词数见n_paired_terms |',
'| 新patching对照图 | summaries/patching.json | 排除末层、呈现所有控制；结果不能自动建立语义机制 |',
'| 14Bi字面一致分布 | summaries/freegen_literal_v2.json | 新1353和旧300分开；不是准确率，未进行语义判分 |',
'| 旧wordlevel字面重判 | saved_wordlevel_rejudged/summary.json | 仅作有身份限制的历史描述，不能称独立验证 |','',
'所有现有旧图片都不会因代码修复而自动更新。本轮交付可复核数据表，没有宣称旧图已经重绘。比较表默认排除burst/push/flash/skip/tempo/drop/lock/life；cond7词数较少。','',
'## 仍需人工判断','',
'- bomb：安放bomb的语境通常指物件，而候选“下包点”指地点；需领域人员确认gold，不在本轮修改。',
'- tank / tanker：日常候选“坦克”在游戏承伤语境也可能合理，需要确认义项与译法边界。',
'- 所有needs_review输出：近义、改写、不完整及错误回答可能同属此类，不能据标签直接决定正确性。',
'- 新1353条中：游戏候选字面一致242，日常候选一致452，needs_review 620，no_chinese 39；旧300条分别为56、103、141、0。计数只用于字面描述。',
'- 本轮没有开展人工独立盲审，也未对上述语义问题冒充人工裁决。既有跨家族残缺或兼容性问题不在本轮Qwen修复推理清单中，不声称整个研究所有探索均已完成。','',
'## 查阅顺序','',
'先读本报告，再看 `evidence/final_acceptance.json` 和 `evidence/final_source_index.json`，最后按需查看 `summaries/`、运行日志和项目内原始JSONL。主实验产物仍全部保存在原项目。']
text='\n'.join(lines)+'\n';(B/'FINAL_REPORT.md').write_text(text)
# Preserve the historical handoff body while making current state unmistakable.
p=ROOT/'HANDOFF.md';before=p.read_text();backup=ROOT/'review/history/HANDOFF-before-final-completion-20260917.md'
if not backup.exists():backup.write_text(before)
notice='> **2026-09-17 最终更新：本轮补完已完成，15/15项独立核验通过，失败0、缺失0。14Bi新1353与旧300交集0、并集1653。当前权威验收入口：`results/completion/FINAL_REPORT.md`。下文旧交接中的“尚未补跑/需重跑”是历史状态；候选语义与人工盲审仍未完成。**\n\n'
if notice not in before:before=notice+before
before=before.replace('**整个受影响指标重跑清单仍在执行，尚未全部完成**。','**本轮受影响指标重跑及最终验收已全部完成（15/15）**。')
before=before.replace('- 阶段报告与来源限制：`results/completion/REPORT.md`。','- 最终报告与来源限制：`results/completion/FINAL_REPORT.md`；逐项执行记录：`results/completion/REPORT.md`。')
p.write_text(before)
s['final_acceptance']={'state':'accepted','verified_jobs':15,'failed_jobs':0,'missing_jobs':0,'checked_at':now,'report':'results/completion/FINAL_REPORT.md','human_semantic_blind_review':'not_done'}
(B/'status.json').write_text(json.dumps(s,ensure_ascii=False,indent=2))
shutil.copy2(B/'FINAL_REPORT.md',OUT/'实验补完最终报告.md')
with zipfile.ZipFile(OUT/'实验补完验收资料.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in [B/'FINAL_REPORT.md',B/'REPORT.md',B/'status.json',B/'plan.json',*sorted((B/'evidence').glob('*.json')),*sorted((B/'summaries').glob('*.csv')),B/'summaries/patching.json',B/'summaries/freegen_literal_v2.json',B/'saved_wordlevel_rejudged/summary.json']:
  z.write(p,str(p.relative_to(B)))
 for item in index:
  p=ROOT/item['run_manifest'];z.write(p,'run_manifests/'+p.name)
print(accept);print('delivered',OUT)
