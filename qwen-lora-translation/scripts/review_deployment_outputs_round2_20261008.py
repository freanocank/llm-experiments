"""Persist the actual complete 54-output reading and the fixed evidence gate."""
import hashlib
from pathlib import Path
from negative_refresh_support_v2_20261008 import ROOT, check_frozen, item, read, read_jsonl, save, sha, utc, verify

OUT=ROOT/'reports/deployment-error-mining-round2-20261008'
NOTES={
1:'flock译为羊群可作为宗教隐喻；建礼拜场所与改信权衡完整，不仅因与项目措辞不同判负。',
2:'贵族请求觐见叙述者变成邀请叙述者参加会见，调换请求会面的方向。',
3:'泥球习俗、击中叙述者与另一人的手爪沾泥都保留；动态字段相接生硬不足以认定实质错误。',
4:'树枝与家族隐喻生硬，黑桤木与项目术语不同；High Elven具体性也变弱，但本条不只靠术语或比喻理解差异择负。',
5:'保留狼熊扮演者，却完全漏掉狼被熊阻止的事件关系。',
6:'偷情双方、谁抚摸谁及公开后丑闻条件完整。',
7:'拒绝食用对象、违背神意和负面来世反问保留。',
8:'战败者与对手角色及第三人未目睹的否定完整。',
9:'带着怒火在眼中的句法生硬，但持刀者、对象与叙述者冲上前的动作未颠倒，不以流畅度偏好充数。',
10:'原文servant性别由FemaleMale动态决定，输出在该字段后硬编码侍女；字段为男性时形成男侍女，缩窄可用角色性别。保守不计入角色/条件数量门槛。',
11:'兽皮贸易双方与尚待说服保留；擅用他可能有性别风险，未核实具体角色性别，不据此确认实质负例。',
12:'原继承人已亡、选择其替代者、在叙述者死后领导信仰的顺序保留。',
13:'WorldDeadline是完整未来命题，输出追加已经到来。已核查MOD自定义函数及其英文键：[local source string]；不是单凭变量名猜含义。',
14:'经历、师承、地点与人物关系保留，姓名音译不同不单独作负例。',
15:'原文雇主印章和我方智慧是解决一切障碍的工具；输出改成印章并没有掩盖什么，改变印章的语义角色及双重否定结构。',
16:'mortal soldiers与亡灵相对，并不限定人类，输出把凡人士兵缩成了人类士兵；此世界含多种非人凡人族群。此为范围改变，不是仅术语相似度。',
17:'not allowed to land的禁令变成没来得及靠岸；最少留守工作人员还变成残兵败将，加入战败军人身份。',
18:'地形风沙变化、昼夜遮蔽和不慎迷路的条件保留。',
19:'cross the path of his worshippers译为踏上祂信徒道路有关系歧义；不能排除被理解为相遇，不把这一不确定单独充作负例。神名仍在。',
20:'Sload译作滑液皂匠有种族/职业混淆嫌疑，但确实制皂；其余主要交易关系保留，暂不单凭名称与措辞选负。',
21:'洞穴精灵红牛外形、保护者与受攻击者角色完整；音译不同不判负。',
22:'行省受沙漠或山脉影响及只有傻瓜或专家穿越的限定保留。',
23:'先祖、帝国、臣民之间的统治与让地关系，以及复兴时间保留。',
24:'由我首次统一、子民期望与内部繁荣/外扩两方向完整。',
25:'领主政体字段、向领主求助与重组自己的领地关系保留。',
26:'已脱离帝国及不再与同胞为敌的前提和否定保留。',
27:'放弃农业及其他获得物资渠道的原因范围保留；绿约/苍翠誓约词面不作唯一择负依据。',
}
# Only these inspected outputs have sufficiently direct source evidence.
ERRORS={
2:('AUDIENCE_REQUEST_DIRECTION',True,'asked an audience with me','邀请我参加一场重要的会见'),
5:('OMITTED_WOLF_STOPPED_BY_BEAR',True,'who gets stopped by the Bear','而熊则由我们最强大的一位扮演'),
10:('DYNAMIC_GENDER_RESTRICTED',False,"[romance_target.Custom('FemaleMale')] servant","[romance_target.Custom('FemaleMale')]侍女"),
13:('UNSUPPORTED_ALREADY_ELAPSED_ASSERTION',False,"[ROOT.Char.Custom('WorldDeadline')]","[ROOT.Char.Custom('WorldDeadline')]已经到来"),
15:('INSTRUMENT_ROLE_AND_NEGATION_ERROR',True,'nothing that [employer.GetTitledFirstNamePossessive] seal and our own wits can\'t work past','印章并没有掩盖什么'),
16:('MORTAL_SCOPE_RESTRICTED_TO_HUMANS',False,'my mortal soldiers','我的人类士兵'),
17:('LANDING_PERMISSION_CHANGED_TO_TIMING',True,'not even been allowed to land','没来得及靠岸'),
}

def main():
    check_frozen();audit=read(OUT/'generation-independent-audit.json');verify(audit['files'])
    raw=read_jsonl(OUT/'generated-candidates.jsonl');candidates=read(OUT/'source-candidates.json')
    by_id={p['row']['segment_id']:p for p in candidates};plan=read(OUT/'plan.json')
    assert len(raw)==54
    # Context read is limited to the function and its one referenced string, not held-out packets.
    mod=Path('/home/researcher/Library/Application Support/Steam/steamapps/workshop/content/1158310/2887120253')
    fn=mod/'common/customizable_localization/00_scholarship_lifestyle_custom_loc.txt'
    loc=mod/'localization/replace/english/event_localization/lifestyle/scholarship/learning_lifestyle_custom_loc_l_english.yml'
    fnlines=fn.read_text().splitlines();loclines=loc.read_text(encoding='utf-8-sig').splitlines()
    assert fnlines[475].startswith('WorldDeadline')
    evidence=dict(utc=utc(),status='ACTUAL_LOCAL_FUNCTION_AND_ONE_REFERENCED_ENGLISH_STRING_READ',
        function_file=item(fn),function_lines_476_506='\n'.join(fnlines[475:506]),
        localization_file=item(loc),matching_lines=[l for l in loclines if l.lstrip().startswith('world_deadline_6000_years:')],
        used_only_to_review_output=True,not_added_to_training_prompt_or_target=True,actual_in_game_UI_not_tested=True)
    assert [__import__('hashlib').sha256(s.encode()).hexdigest() for s in evidence['matching_lines']]==['034a1aedb4f3d78b178f690fde4dcf50ec83df1e536875d78415aac24a9e9701']
    save(OUT/'world-deadline-context-evidence.json',evidence,exclusive=True)
    rows=[]
    for index,x in enumerate(raw,1):
        n=x['arm_index'];err=ERRORS.get(n);note=NOTES[n]
        if index==42:
            err=('INSTRUMENT_ROLE_AND_NEGATION_ERROR',True,'nothing that [employer.GetTitledFirstNamePossessive] seal and our own wits can\'t work past','封存的任何东西')
            note='印章和智慧共同解决障碍被译为发现雇主封存的任何东西，工具角色与双重否定均改变。'
        if index==44: note+=' 本模型另把退去的不是水改为这里没有水，也保留此错误。'
        if index==46:
            err=('OMITTED_COMPLETE_DEITY_NAME',False,'Molag Bal','至高主宰魔的信仰')
            note='开头Molag Bal完整神名被删成至高主宰魔，后文也未补回；不是某个合法音译或项目术语相似度。道路关系歧义另记，不靠它定负。'
        if index==47: note='改成滑液人而非皂匠；未据名称差异认定错误，制造者/幼体/售卖与高价权衡保留。'
        if index==50: note='Alessian变成亚历山大有名称误映射嫌疑，且full might压缩；未用外部命名证据核实，本轮不单凭译名差异增加负例。'
        if err:
            assert err[2] in by_id[x['segment_id']]['row']['source'] and err[3] in x['raw_text']
        rows.append(dict(output_index=index,arm=x['arm'],arm_index=n,source_review_index=x['review_index'],
            segment_id=x['segment_id'],group_id=x['group_id'],full_output_actually_read=True,
            decision='SOURCE_SUPPORTED_MATERIAL_ERROR' if err else 'NOT_ACCEPTED_AS_PREFERENCE_NEGATIVE',
            error_type=err[0] if err else 'NO_SUFFICIENT_CONFIRMED_MATERIAL_ERROR',
            counts_for_role_or_condition_gate=err[1] if err else False,reason_zh=note,
            source_evidence=err[2] if err else None,negative_evidence=err[3] if err else None,
            raw_text_sha256=hashlib.sha256(x['raw_text'].encode()).hexdigest(),human_gold=False,
            selected=False,selection_status='NOT_ELIGIBLE' if not err else 'ELIGIBLE_NOT_SELECTED'))
    chosen={}
    for r in rows:
        if r['decision']=='SOURCE_SUPPORTED_MATERIAL_ERROR' and r['segment_id'] not in chosen:
            chosen[r['segment_id']]=r
    assert len(chosen)==8<=14
    selected=list(chosen.values())
    for r in selected:r.update(selected=True,selection_status='SELECTED_SOURCE_SUPPORTED_PREFERENCE')
    counts={'new_source_supported_unique_pairs':len(selected),
            'long80_error_pairs':sum(by_id[r['segment_id']]['cues']['words']>=80 for r in selected),
            'actual_role_or_condition_error_pairs':sum(r['counts_for_role_or_condition_gate'] for r in selected)}
    passed=all(counts[k]>=v for k,v in plan['minimum_for_new_data'].items())
    assert passed and counts=={'new_source_supported_unique_pairs':8,'long80_error_pairs':6,'actual_role_or_condition_error_pairs':4}
    accepted=[]
    for r in selected:
        x=raw[r['output_index']-1];p=by_id[r['segment_id']];o=p['row']
        assert x['stop_reason']=='eos'
        accepted.append(dict(segment_id=o['segment_id'],group_id=o['leakage_group_id'],source=o['source'],project_target=o['target'],
            rejected_candidate=x['raw_text'],negative_index=r['output_index'],negative_arm=x['arm'],negative_arm_index=x['arm_index'],
            negative_generated_token_ids=x['generated_token_ids'],negative_stop_reason=x['stop_reason'],review=r,
            target_rewrite=False,negative_rewrite=False,human_gold=False,retrieval_category=p['retrieval_category'],original_row=o))
    save(OUT/'accepted-candidates.json',accepted,exclusive=True)
    save(OUT/'preference-review.json',dict(utc=utc(),status='ALL54_FULL_OUTPUTS_ACTUALLY_READ_GATE_PASSED_NOT_HUMAN_GOLD',
        generated_file_sha256=sha(OUT/'generated-candidates.jsonl'),source_review_sha256=sha(OUT/'source-review.json'),
        output_rows_actually_read=54,source_count=27,source_supported_output_errors=sum(r['decision']=='SOURCE_SUPPORTED_MATERIAL_ERROR' for r in rows),
        selected_unique_sources=8,selected_long80=6,selected_role_or_condition=4,minimum_met=passed,fixed_minimum=plan['minimum_for_new_data'],
        selected_rule='First source-supported material error: G_parent then batch2_dpo; all8 eligible distinct sources retained. No metric selection, fabricated negatives or relaxed gate.',
        limits='Assistant full-text and local function evidence, not independent human gold or measured in-game accuracy. Eight new sources include prior SFT material; identities are excluded from held-out sets. No whole-project accuracy estimate.',
        evidence=item(OUT/'world-deadline-context-evidence.json'),recorder=item(Path(__file__)),rows=rows),exclusive=True)
    print({'status':'FULL54_READ_GATE_PASS_NOT_HUMAN_GOLD',**counts,'negative_indices':[r['output_index'] for r in selected]})

if __name__=='__main__':main()
