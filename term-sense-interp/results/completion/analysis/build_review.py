"""保存本轮AI辅助审阅意见；原抽样和人工待审栏不改。"""
import collections, csv, hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
src=ROOT/'results/repair_20260917/review30_blind.json';key=ROOT/'results/repair_20260917/review30_key.json'
cases=json.loads(src.read_text());keys={x['case_id']:x for x in json.loads(key.read_text())}
# 暂定语义组：A 可接受；E 明显不合语境；U 待领域/任务口径确认；T 未译为中文。
notes=[
('A','坦克位','承受伤害的角色译法符合句意。',''),
('A','起手换牌／重抽','重抽可表达换掉起手牌，字面不同不等于答错。','近义译法'),
('U','待确认是否应使用技能名“惩戒”','击打过于泛化；需确认是否要求特定游戏技能名，暂不强判。','领域指称'),
('A','牧师','省略“职业”不妨碍角色义。','近义译法'),
('E','越塔','潜水没有表达越过防御塔进攻的意思。',''),
('E','撤离点','句中to the extract指去往撤离处；搜刮是搜集物品。','候选“撤离”也需区分动作和地点'),
('A','坦克／肉盾','承伤语境下“坦克”可指角色，不能仅凭日常候选一致判错。','两个候选未分开语义'),
('U','强化素材','饲料可能是比喻性行话，也可能是直译；需预先规定可接受译法。','行话边界'),
('A','角色表／角色阵容','角色表可以指收录可用角色的列表。','近义译法'),
('U','拉怪／开怪','单独“拉”表达不足，但也可能是缩略行话，需确认任务口径。','缩略译法'),
('A','游侠','在游戏角色解释下可接受；原句本身并不充分排除护林员。','句子歧义'),
('U','阻挡／格挡','阻挡箭在一般语义上合理；是否要求特定防御动作需额外证据。','候选语义重叠'),
('E','红心／生命值','最后一颗心消失更符合生命表示；心脏没有表达此义。',''),
('A','坦克／肉盾','与R007同词不同条件，不能当成两个独立术语。','两个候选未分开语义'),
('A','粉尘／强化粉尘','升级武器的句子中粉尘可指资源；省略强化不必然错误。','近义译法'),
('E','刷初始','重滚不自然，也没有清楚表达反复重开抽取初始角色。',''),
('A','碾压','连续三轮压倒对手的语义吻合。',''),
('A','天梯','符合排名竞争语境。',''),
('A','后坐力','符合瞄准被射击反作用带偏的句意。',''),
('E','预判','阅读没有表达预判对手招式。',''),
('A','炸弹','plant the bomb的宾语是安放的物件；下包点指地点。','游戏候选指称错位，需人工核定'),
('E','成长','重量没有表达装备获得后角色强度的增长。',''),
('U','送人头','单独“喂”缺少对象和习惯搭配；是否接受缩略行话需统一口径。','缩略译法'),
('U','栏位／槽位','可理解成物品栏，也可能是腰带实体槽位；游戏提示不足以证明唯一译法。','句子歧义'),
('T','仇恨／仇恨值','输出仍为aggro，没有完成中文翻译要求。',''),
('E','结束／收尾','关闭不能自然表达赢下并结束这一轮。',''),
('T','半肉战士','输出仍为bruiser，没有完成中文翻译要求。',''),
('U','辅助','支援通常表达动作，句中需要角色；是否接受名词化行话需复核。','词性与行话'),
('A','公会','符合组队挑战副本的组织义。',''),
('E','检索牌','句子指打出卡牌找齐组合组件，辅导老师不合语境。',''),
]
labels={'A':'暂可接受','E':'明显不合语境','U':'待确认','T':'未译为中文'}
assert len(cases)==len(notes)==30
rows=[]
for c,(label,suggestion,reason,issue) in zip(cases,notes):
    ls=[l.strip() for l in c['generation'].splitlines() if l.strip()]
    rows.append({**c,'condition':keys[c['case_id']]['condition'],'source':keys[c['case_id']]['source'],'first_nonempty_line':ls[0] if ls else '', 'ai_provisional_label':labels[label],'ai_reason':reason,'suggested_translation':suggestion,'item_or_rubric_issue':issue,'has_extra_lines':len(ls)>1,'literal_label':keys[c['case_id']]['literal_label'],'reviewer':'Codex AI; not independent or blind','human_review_status':'not_reviewed'})
meta={'review_type':'AI辅助、非盲、暂定；不可当成人工准确率','scope':'历史1.5B基础模型；cond2/3/7各10条；30行29个不同术语；不是全模型随机样本','source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'key_sha256':hashlib.sha256(key.read_bytes()).hexdigest(),'counts':dict(collections.Counter(r['ai_provisional_label'] for r in rows)),'extra_lines_count':sum(r['has_extra_lines'] for r in rows),'records':rows}
(OUT/'review30_ai_v1.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
with (OUT/'review30_ai_v1.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
md=['# 30条译文：AI辅助复核（暂定）','',meta['scope']+'。原样本与人工待审栏保持不变；审阅者已看条件对照表，因此不是盲审。只评第一非空行的语义，完整输出是否遵守只返回译词的要求单独记录。','',f"暂定计数：{meta['counts']}；有额外输出行：{meta['extra_lines_count']}/30。计数不用于估算总体准确率。",'', '| 编号 | 词／首行回答 | 暂定判断 | 理由与标准问题 |','|---|---|---|---|']
for r in rows:md.append(f"| {r['case_id']} | {r['term']} → {r['first_nonempty_line']} | {r['ai_provisional_label']} | {r['ai_reason']} {'标准问题：'+r['item_or_rubric_issue'] if r['item_or_rubric_issue'] else ''} |")
md+=['','后续人工复核应先固定可接受近义词、缩略词、词性和目标游戏范围，再独立审阅；不要将本表暂定意见直接写成金标准。英文未翻译是任务执行问题，不能推出模型没有相关知识。']
(OUT/'review30_ai_v1.md').write_text('\n'.join(md)+'\n')
print(json.dumps({k:v for k,v in meta.items() if k!='records'},ensure_ascii=False,indent=2))
