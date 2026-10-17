"""Record root's completed full-text review, without editing scientific outputs."""
from pathlib import Path
import json, hashlib
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'reports/deployment-round2-v2-20261008'
DIAG = ROOT/'reports/deployment-round2-greedy-diagnostic-v2-20261008'
MINE = ROOT/'reports/deployment-error-mining-round2-20261008'
def read(p): return json.loads(p.read_text())
def rows(p): return [json.loads(s) for s in p.read_text().splitlines()]
def item(p): return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(p,x):
    assert not p.exists(), p
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')

CASE_NOTES = '''两版全文相同；保持原文海湾至内海的顺序，参考反转顺序。专名写法不同不单独认定错误。
两版相同；保留石榴和无花果，参考只写果园。分数低不能据此认定具体果实错译。
两版相同；把backlog具体化成积压文件，原文未指文件，需要使用场景，不当本轮新退化。
两版相同；海岸与专名译法/参考词序差异，不单凭相似度定错。
两版相同，魔法天赋与跨领域能力保留。
两版相同，pull their weight译为封臣出力有原文依据。
两版相同；cripple译削弱可能弱化程度，接收者调用保留，无本轮变化。
两版相同；把something解释为好事含正面推断，需上下文核实。
两版相同；专名/组织称谓不同，不据此独立判实质错误。
原版泥泞不堪变为恶毒的淤泥；treacherous在泥地语境指危险难行，新译道德化拟人不当。两版仍保留泥地吸扯靴底，参考省去该细节。
两版相同；拨款承诺保留。
主要变化大人变为我的领主，COMET上升不代表难点修复。两版国库coffers限定仍漏，脱离控制杆和城市运作的表达仍不清楚。
两版相同；省医生代词调用但已有医生作明确主语，自动字面缺失不能直接等同角色遗漏。
两版相同；[war|E]链接丢失、用宣战字面替代，客观标记问题仍在。
两版均用[yagrum.GetWomanMan]替换[ finder.InsultNoun ]对应原调用，变量根错误未修；只改称呼和词序，COMET微升不能证明修复。
部族与领袖关系大体保留，新译年长没有保留oldest最高级；小幅变化不作整体结论。
终结换为结束，COMET大降约0.091，但都是end的可行表达；不能把该降幅等同严重错译。
仅删句末标点；两版[faith|E]都漏，邪恶限定从信仰滑向人物的问题仍在，分数微升未修复。
原译以氏族最突出，变为教团追随氏族；原文明示氏族追随教派，新译关系倒置。两版lycanthrope表达也有问题。
两版完全相同；与其为敌不如建立正式关系引入敌对对照，需界面上下文，不称本轮新修复。
吮吸/轰鸣和干涸等措辞调整，均保留土地吸水不及和小溪形成；分数升未见独立实质纠错证据。
只把黑沼扩为黑沼泽，更贴参考术语；不以此证明语义能力提升。
两版相同；葬礼、遗骸最终安息信息保留。
两版相同；Cathay具体形态被泛化为卡吉特，泰格拉语与沙行者词源关系不清，月相保留；原参考自身也有扩写。
两版相同，洞数任意与动态代词保留。
新译把冲向敌人前线简化冲锋陷阵，并删较小同胞的体型限定；COMET反升，须保留具体漏译。
两版相同，派人寻找奶酪巨人保留。
两版相同，宁费时间不费金钱含义保留。
新译召集一些他们语序变差，some范围更显式但自然度退化；不夸大为角色倒置。
两版相同，人情和称呼调用保留。
新译在幽灵海被培育不通顺，across所指彼岸地理两版都未清楚表达。原参考austere译残忍也不能作可靠真值。
将换成会，COMET大降约0.081；假装行为和动态trait均保留，不能据此判重大语义退化。
两版相同；强调必将服役被译成愿意效劳，把强制服役变意愿，原参考也有创译，不作本轮新变化。
两版相同；shock可指震惊或电击，需要法术/界面上下文，参考电击不自动等于唯一正确。
两版相同；比赛轮数3漏掉，数字问题未修。
两版相同；[self_replication|E]链接漏掉，但克隆字面意义仍在；保留标记问题，未出现先前SFT大规模重复。
两版均用clone调用替换self_replication，造成clone调用重复；只调整被笼罩/其中，核心标记错误未修。
两版相同，赶人和白费时间表达保留。
首领改领袖，属于近义措辞；外交关系与残部调用保留。
两版相同；shouldn't的应该/职责预期弱化成是否实际处理，情态问题仍在。
两版相同；没有30%的表达不够清晰，比少于30%更易歧义，需要阈值说明，非新变化。
两版相同；奥法与外交两个技能图标都丢失，全文保留，不删除该例。
两版相同；最后claim权利宣称被弱化成争夺，仍未补足；尾部段落标记也未保留。
两版相同；奥法与谋略两个图标都丢失。
两版相同；学者说服你免费帮忙与原文相容，谁提供服务仍需实际事件上下文，不额外推翻原文。
狡诈和勇气变为诡计和胆识；意思接近，COMET降约0.034不等于相应严重错译。
派人去找专家变请专家来，更直接呈现send for的召来意义；两版都基本可用，分数增幅不等于从错到对。
新译删除仿佛、明确人物在宫殿群中显得渺小，更顺畅；源文的实际宏大关系比旧版假设语气清楚。
两版均把跪倒在地写成跪在自身所有格面前，并把希望我饶命的我误换自身调用；新译增加一个调用仍没修角色。保留新极端案例，不因变量齐全认正确。'''.splitlines()

DIAG_NOTES = '''非入选错误；宗教flock译羊群可为比喻，不凭字面判错。开头勇敢者被写成会有胆大的人略弱，但角色/改信与团结关系保留。
仍错：asked an audience with me继续译为邀请我参加会见，求见方向仍反转。
非入选错误；投泥球的习俗、原因和泥手线索保留；语序直译但未见明确新实质错误。
非入选错误；家族树隐喻非常直译，High Elven的高精灵限定弱化为精灵，专名黑桤木不独立作偏好依据。
具体修复：新译明确狼被熊阻止，原G750省掉的事件关系恢复；不等于全文最佳译文。
非入选错误；亲密行为及公开后丑闻的假设保留。
非入选错误；拒绝进食、违抗神意与死后惩罚问句保留。
非入选错误；失败、痛苦尴尬与目标未在场保留。
非入选错误；句子语序不自然，但持刀攻击者、被救者和我冲上前的角色保留。
具体修复：动态FemaleMale后的侍女改为仆人，不再硬编码女性；伸向手比slipping into握手略弱，未称全文无误。
非入选错误；皮革交易和对方收益保留，代词他的不是当前严格角色判错依据。
非入选错误；继承人死亡、我需再选和我死后继任顺序保留。
仍错：WorldDeadline完整未来句后仍添已经到来；另把Leave it to宗教职位译成留给自己，漏AltPriestTermPlural调用并变承接者。
非入选错误；农奴逃离、剧团、占卜师引导求学的事件链保留，姓名术语差异不独立作错译。
仍错且表面改变：seal与智慧是排除障碍的工具，新译变雇主封存的东西可由智慧解决，印章工具和双重否定关系仍错。
仍错：mortal soldiers继续缩为人类士兵，排除其他有死种族。
仍错：not allowed to land仍译没来得及靠岸；skeleton crew仍为残兵败将，somehow维持误为不知如何维持，未见修复。
非入选错误；沙漠异象、昼夜差别和不小心就难出去的条件保留。
具体目标修复但不能归因本轮新学会：完整Molag Bal神名出现，原G750本就有名、旧44DPO才漏。新输出仍把与信徒相遇的人变成信徒的路被牺牲，另有实质角色错误。
非入选错误；购买材料、幼体制作与高价主体关系保留，滑液皂等术语差异不单独判错；末句代价比价格更含糊。
非入选错误；洞穴精灵、红牛形态、保护人及攻击小偷关系保留。
非入选错误；险恶地貌与只有傻瓜或专家尝试的限定保留。
非入选错误；亚历山大/阿莱西亚专名不凭相似度单独定错，guidance被弱化为帮助，帝国全部实力的强调弱化，保留观察不临时添加偏好。
非入选错误；统一后选择繁荣或扩张两条道路保留。
非入选错误；自己的领地、领主政制和求助对象保留。
非入选错误；摆脱帝国与不再同胞为敌的否定保留。
非入选错误；绿约禁农和其他获取资源方式保留，masters熟练程度弱化，非当前明确角色错误。'''.splitlines()

def main():
    now=datetime.now(timezone.utc).isoformat()
    cases=read(REPORT/'selected-cases.json')['rows']; assert len(CASE_NOTES)==len(cases)==49
    review=[]
    adverse={10,19,26,29,31,49}; modest={47,48}; sensitivity={17,32,46}
    for i,(r,n) in enumerate(zip(cases,CASE_NOTES),1):
        same=r['translations']['deployment53_dpo']==r['translations']['deployment61_dpo']
        category='原53与新61相同' if same else '实际退化或遗漏' if i in adverse else '表达略有改善' if i in modest else '近义改写与评分敏感' if i in sensitivity else '措辞变化或旧问题未修'
        review.append({'case_index':i,'segment_id':r['segment_id'],'split':r['split'],'observation_type':category,'observation_zh':n,'full_source_reference_original53_and_new61_actually_read':True,'old_and_new_identical':same,'human_gold':False})
    save(REPORT/'case-review.json',{'utc':now,'status':'ALL49_FULL_SOURCE_REFERENCE_ORIGINAL53_AND_NEW61_ACTUALLY_READ','scope':'NONRANDOM_POSTHOC_EXPLORATORY_NOT_POPULATION_ERROR_RATE','other_systems':'Full cached outputs retained in selected-cases; no claim of rereading every other system in this pass.','source':item(REPORT/'selected-cases.json'),'rows':review})
    outputs=rows(DIAG/'generated-candidates.jsonl'); assert len(outputs)==len(DIAG_NOTES)==27
    selected={r['segment_id']:r for r in read(MINE/'accepted-candidates.json')}
    ds=[]
    for i,(r,n) in enumerate(zip(outputs,DIAG_NOTES),1):
        chosen=r['segment_id'] in selected
        decision='SPECIFIC_SELECTED_ERROR_ABSENT' if i in {5,10,19} else 'SPECIFIC_SELECTED_ERROR_PERSISTS' if chosen else 'NOT_SELECTED_ERROR_DIAGNOSTIC'
        ds.append({'diagnostic_index':i,'segment_id':r['segment_id'],'review_index':r['review_index'],'selected_into_new8':chosen,'decision':decision,'reason_zh':n,'remaining_error_or_uncertainty':n,'full_source_reference_and_new_output_actually_read':True,'human_gold':False})
    assert sum(r['selected_into_new8'] for r in ds)==8
    assert sum(r['decision']=='SPECIFIC_SELECTED_ERROR_ABSENT' for r in ds)==3
    save(DIAG/'semantic-review.json',{'utc':now,'status':'ALL27_FULL_SOURCE_REFERENCE_NEW61_READ_NOT_HUMAN_GOLD','scope':'POSTHOC_TRAINING_SIDE_NOT_INDEPENDENT_ACCURACY','sources':[item(DIAG/'generated-candidates.jsonl'),item(MINE/'source-candidates.json'),item(MINE/'accepted-candidates.json')],'specific_selected_error_absent':3,'specific_selected_error_persists':5,'warning':'Name restoration is relative to selected44DPO negative; G750 already preserved that name. These counts are not 3 new learning gains or general accuracy.','rows':ds})
    fm=read(REPORT/'figure-source-manifest.json')
    for x in fm['sources']:
        assert item(Path(x['path']))['sha256']==x['sha256']
    pngs=sorted(REPORT.glob('deployment-round2-*.png'));assert len(pngs)==3
    save(REPORT/'figure-visual-check.json',{'utc':now,'status':'PASS','actually_viewed_images':[item(p) for p in pngs],'checks':['Three PNGs actually displayed and inspected','Metrics and intervals match frozen summary','Descriptive uncertainty and reused evaluation boundaries labeled','Training loss not compared to quality score','Memory uses GiB and 48GiB capacity context','Unequal token and data budgets declared'],'source_manifest':item(REPORT/'figure-source-manifest.json')})
    p=ROOT/'status.json';st=read(p);st['stage']='DEPLOYMENT_ROUND2_V2_FULL500_REVIEW_COMPLETE_EXCEL_PENDING';st['updated_date']='2026-10-09'
    x=st['deployment_round2_v2'];x.update(status='COMPLETE500_AUDIT_REVIEW_CHARTS_PASS_EXCEL_PENDING',queue_pid=None,training_pid=None,GPU_updates=44,observed_training_updates=44,actual_examples_seen=88,actual_new_outputs=500,actual_new_COMET_scores=500,scientific_audit='PASS',dev_gate='NO_ENDPOINT_PASSES_DEV_GATE',goal_achieved=False,last_verified_utc=now,case_review=49,diagnostic_full_review=27,new8_specific_error_absent=3,new8_specific_error_persists=5)
    s=read(REPORT/'summary.json');x['scores']={split:{m:v['metrics'][m]['deployment61_dpo'] for m in ['COMET','BLEU','chrF']} for split,v in s['splits'].items()}
    p.write_text(json.dumps(st,ensure_ascii=False,indent=2)+'\n')
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:
        f.write(f'\n\n## {now} 第二批61对完整500结果与全文复核\n\n44更新88曝光/7961原译7788负例token、全500及缓存独立审计PASS，实际科学进程已退出。开发0.847385/46.214324/55.676902；回归0.835238/46.996905/57.936832。相对原53的回归三项点值降低，全部配对区间跨零，开发BLEU低G750，预定门槛未过，不晋级。原53和DeepSeek十轮不重跑，challenge封存。\n\n49例完整原文/项目参考/原53与新61实际读完，其余系统全文保留但不声称本轮全重新阅读。发现教派追随氏族倒置、较小同胞和前线信息流失，也有终结换结束、将换会引发大COMET降幅，不能把分数绝对变化当语义严重度。3套静态图已实际显示检查。\n\n同27训练侧原生greedy实际全部EOS、无cap/空译，全文已读。8个入选错误中3个特定错误消失、5个仍有；其中神名原G750已经正确，只是负例生成器旧44DPO漏名，不能算本轮3个新学会。求见方向、未来末日、印章工具、凡人与人类、禁靠岸仍错；修复狼被熊阻止和侍从性别，但神名输出又有信徒的路被牺牲等其他错误。不是独立准确率。主Excel仍132页214图未提交本轮，下一步完整留档。\n')
    print('Recorded actual49 review, actual27 diagnostic, 3 visual checks; status now accurate; Excel pending')

if __name__=='__main__':main()
