"""Full-text assistant review; fallible labels, including reference defects."""
from collections import Counter
from mine_coverage_preferences_20261003 import OUT
from replay_pilot_support_20260927 import read, save, utc

ACCEPT = {
 1: ('semantic_scope', 'Past/present/future are as one to me在候选中变为对我来说和你浑然一体，把听者加进时间统一关系；minion另成爪代。原译保留时间统一与三个恩赐对象。'),
 5: ('counterfactual_mood', 'what should be my moment of glory是本应荣耀却感到空虚；候选改成在我感到荣耀的时刻，取消应然与实际感受的对立。原译保留本该与却。'),
 10: ('semantic_roles', 'hunting the hunter of the night指狩猎夜间捕食者；吸血鬼威胁及洞穴说明其对象。候选猎杀吸血鬼猎人将猎杀对象换成猎人，原译未作该互换。'),
 13: ('untranslated_and_meaning_reversal', '候选留下英语clinging，且一线unlife成了一线生机，另将throne room改为王座。原译保留厅室与非生命的线索，主事件及胜利感完整。原译有文学性改写，不把它当人类金标准。'),
 15: ('semantic_roles', 'what was denied the great...指这位前人未能获准或未能实现之事；候选变为被前人拒绝的事，颠倒施受和意愿。原译未竟事业保留该关系。'),
 16: ('semantic_scope', '候选将过去现在未来对我来说是一体，扩成对我来说和你都是同一时刻。原译未将听者加到时间统一关系中，三项新恩赐也完整。与1共享大片模板，训练前须控制重复。'),
 19: ('mechanics_omission', '每隔指定年数影响力数值scales up；候选只剩在职位中每若干年这一残句，没有增加关系。原译保留按年递增、资历计入及其他机制。'),
 26: ('choice_merge', 'mighty、powerful sorcerer、one with shadows是三个选择；候选强大而强大的法师、与阴影融为一体合并前两个选择。原译保留三个独立选择。'),
 27: ('predicate_direction', 'impose agony为对外施加痛苦，候选你选择痛苦丢失施加动作和方向，并把strengthen your grasp压成强化。原译保留施加痛苦和加强掌控。'),
 35: ('authority_meaning', 'Mine is the state of exception, the throne of true command在候选中成了我是临时的，真正的命令属于王位，改变掌权宣言。原译保留我执掌例外状态及统帅王座，四种命名选择完整。'),
 49: ('semantic_omission', 'have their realities shattered为本人和家族认知中的现实被击碎；候选却目睹了这一切未表达破碎冲击，原译保留现实被粉碎、继承地位及家族降格关系。'),
 60: ('mechanics_noun', 'additional tribute为额外贡赋；候选额外的人质改变支付对象类型。原译额外进贡且保留两类被拘留人员留在守方宫廷的关系。'),
 66: ('conditional_branch', '原文有不死角色消灭、巫妖角色削弱两个if分支；候选变为如果不死或削弱巫妖，第二条件分支句法消失。原译显式保留两个条件。'),
 69: ('material_meaning', 'sacred paints为神圣颜料；候选替换成圣水，改变绘制图案使用的材料。原译保留颜料、传统图案及末尾修辞。'),
 71: ('anaphora_object', 'might never know herself/himself中的know承接父亲身份；候选发现不了[child.GetHerselfHimself]把宾语留成孩子自己。原译明确补出自己的父亲；其反身变量中文展开略冗余，不能据此声称运行界面已核实。'),
 75: ('semantic_literal_omission', '候选将[spiritual_head_of_faith|E]变为原文不存在的[special|E]，并省掉两种领袖的两个例子。原译保留两类型与例子。旧排除针对称谓差异；这次历史候选有新的明确概念替换。'),
 82: ('semantic_relation', '能展示另一统治道路的是neighbours邻邦；候选变为同化者，凭空改变关系。原译邻邦及帝国制度关系正确。其从不畏惧变革是no stranger to change的解释性表达，不据此宣布逐字精确。'),
}
EXCLUDE = {
 2:'原译把not being不存在改为未响应，并将uprooted us in time的时间迁移改为及时带离；不是干净正例。',
 3:'原译把in its wake的随后清明改成幽灵虚弱，另有未来伟大的添加；候选反而较完整。',
 4:'候选主要事件和两种成败关系保留；原译将执行诸神意志换成诸神青睐，不建立强偏好。',
 6:'原译增加仪式草草和轻慢骄傲等描述；候选主体关系完整，没有明确重大劣势。',
 7:'原译对trueborn及旧秩序下统一作压缩并改历史表述为正在，候选拗口不足以建立干净整句偏好。',
 8:'候选危急时刻是times of need的窄化，但Ristaag功能需语境；核心圣物、熊及祈愿关系保留，不强作负例。',
 9:'与2同一原译问题：不存在被改成不响应，时间迁移不清。',
 11:'原译将魔法保护变成魔法疏远，并把饥饿逼迫出走改为头号杀手，不能当可靠正例。',
 12:'原译对瓦伦森林边缘、记录消失等有所压缩，并将声誉主体改写为残余势力；不作完整性正例。',
 14:'与2同样原译的不存在、时间迁移含义风险，候选更差也不足以确立干净正例。',
 17:'两译主体和未来回归关系相同；候选运气/财富等措辞差异不够重大。',
 18:'会形成迪纳尔的人很拗口，但仍指后来形成该族群的逃亡者；未见明确的角色互换或事实反转。',
 20:'候选留下herd，但原译将命运与动物福祉相联压成照料与动物相联，还有仪式成功的添加；不当干净整句正例。',
 21:'原译整段省去数个船名、木质船身及水晶桅杆；不能作完整长文正例。',
 22:'两译核心请求、家族负担和回应关系对应，主要措辞差异。',
 23:'原译reached inside变为向蛋里看，保留此前已记录动作错误，不因换负例而忽略。',
 24:'候选选择及时间关系基本完整；原译额外温柔描述也无源文支持，不凭名称或语感造偏好。',
 25:'原译把most notably换成绝大多数，源文没有数量断言；候选攻击泛化虽有风险，正例仍有范围问题。',
 28:'原译省略多个神话例子及人物地点，不能作为完整长文正例。',
 29:'候选大幅压缩，但原译也漏去新深坑在身后逐渐填回这一逃生环境信息。',
 30:'原译把break camp拔营作扎营，保留此前错误。',
 31:'原译将grim expression改为冷峻言辞，另有仪式草草等添加；不采用来矫正候选legacy未译。',
 32:'原译把forcing into mud改为踹去一旁，有明确动作变化。',
 33:'候选两选择与主要内容完整，语气差异不足以建立偏好。',
 34:'原译漏闭引号并将answer改为命令；候选主要内容较完整，不用作原译正例。',
 36:'原译will hear of this变为会想知道是什么，事件告知变成兴趣，候选更直接。',
 37:'两译疾病消退、前族群受损及亚龙人口占多数关系保留。',
 38:'消失无踪和人间蒸发在这里等义。',
 39:'候选can then略压缩为然后，但囚禁者和被囚禁者正确，不足以作为重大角色错误。',
 40:'候选核心行动与两个方案完整，原译也压缩护墙及改变下水道位置表述。',
 41:'原译把and counties still occupied分为仍占领的断言；英文并列范围可能有歧义，须机制上下文。',
 42:'战争名称可有功能性简写，原译in译为攻击的合理性需界面与机制核实。',
 43:'两译动作、人物和质疑一致，主要标点和措辞不同。',
 44:'战争损害赔偿两译等义。',
 45:'原译运行下属自我决断有字词及appreciates initiative含义问题，不能当可靠正例。',
 46:'同意后向指定角色付指定金币，两译对应。',
 47:'撬锁是break-in的具体化，可能有方法添加，但没脚本证据不当重大角色反例。',
 48:'角色结果与联盟崩溃对应，主要措辞差异。',
 50:'赔款方向和施法不受限对应，候选不劣于原译。',
 51:'原译did not manage未能改为不打算，意愿/结果变化；候选更接近。',
 52:'原译反身变量位置仍未界面核实，保留旧排除理由；不能只看候选更乱就采用。',
 53:'子嗣/雏儿、廷臣/宫廷人员不同，但劫持施受和所属关系保留。',
 54:'产蛋及父亲骄傲关系对应。',
 55:'赔款、所属宫廷及释放对象对应；被迫的妾等措辞不自然但不构成明确角色互换。',
 56:'原译将past lovers作逝去旧爱，red chambers作血管；解释性变化尚未核实。',
 57:'领地保持完整及攻击者赔款对应，措辞不足以造偏好。',
 58:'无法向守方索贡关系相同。',
 59:'赔款与桥仍保留对应。',
 61:'两译同样把heavily protected作重装防护/重甲，不能用一个来纠正另一个的范围缩窄。',
 62:'原译将召唤湮灭恐怖之物作召唤位面，保留旧排除。',
 63:'两译都省去wise women的女性身份，原译另将讲述变成传授，非干净上项。',
 64:'最后一击/致命一击及刺/挥有差异，但没有武器语境，主要结果关系保留。',
 65:'断绝亲子关系和不需要艺术家都保留。',
 67:'原译将所谓野兽的nature作生存本能，范围和所指变化，不能只凭祭品错译采用。',
 68:'清醒/清晰的头脑在这里等义。',
 70:'原译normality作凡界，保留原译错误记录。',
 72:'魔族与Daedra音译不应仅凭项目词表偏好当语义错误。',
 73:'面对吸血鬼及附条件放行主要关系相同。',
 74:'convening的措辞差异尚不足以建立明确重大偏好。',
 76:'否定非全员血统与全部知识来源均保留，主要专名音译差异。',
 77:'核心混血、寒意、孤独处理记忆关系对应。',
 78:'原译Nirn世界名错作涅槃，保留旧排除。',
 79:'may discriminate涉及许可或可能，需要机制上下文；不把情态词差别直接判错。',
 80:'原译are returned重归作依在仍存在，候选也作创译，非干净偏好。',
 81:'血与自我在贵族血统隐喻中有指代压缩，保留此前不确定结论，不将解释当事实。',
 83:'按钮选项可借上下文表达such shame，不能孤立地把别冒险确认为漏译。',
 84:'两译请求和否认关系对应。',
 85:'两译与魔神会晤和接近神明对应，主要风格差异。',
 86:'你/你们略有差别，拥有的领地及敌意法术条件正确，不立重大偏好。',
 87:'候选共鸣描写略压缩且句法拗口，但主体关系与红转金均保留，不据语感建立强偏好。',
 88:'会晤/聚会和接近神明在此基本对应。',
 89:'未任税吏的辖区不向领主缴税或征召兵，两译对应。',
 90:'not well attested指记录证明不充分，原译改成无证据证明他是美德典范，候选可能更接近。',
 91:'成年仪式、制弓狩猎和终身战争关系对应。',
 92:'核心开国贸易与民众不满关系对应，措辞不自然不等于重大语义错误。',
}


def main():
    rows = read(OUT / 'candidates.json')
    assert len(rows) == 92
    assert set(ACCEPT) | set(EXCLUDE) == set(range(1, 93)) and not set(ACCEPT) & set(EXCLUDE)
    reviewed = []
    for r in rows:
        kind, reason = ACCEPT.get(r['review_index'], ('not_a_reliable_pair', EXCLUDE.get(r['review_index'])))
        reviewed.append({**r, 'decision': 'accept_pair' if r['review_index'] in ACCEPT else 'exclude_pair',
            'error_category': kind, 'review_reason': reason, 'reviewer': 'assistant_source_grounded_review',
            'independent_human_gold': False, 'target_rewrite': False})
    save(OUT / 'review-round1.json', reviewed, exclusive=True)
    selected = [r for r in reviewed if r['decision'] == 'accept_pair']
    summary = {'utc': utc(), 'reviewed': 92, 'accepted': len(selected), 'excluded': len(EXCLUDE),
        'accepted_cues': dict(Counter(c for r in selected for c in r['source_cues'])),
        'categories': dict(Counter(r['error_category'] for r in selected)),
        'training': 'NOT_STARTED', 'minimum_new_pairs_met': len(selected) >= 12,
        'minimum_long3_met': sum('long_80words' in r['source_cues'] for r in selected) >= 3,
        'minimum_multiroot3_met': sum('multiple_dynamic_entities' in r['source_cues'] for r in selected) >= 3,
        'interpretation': 'Risk-enriched fallible assistant review; no corpus error-rate or human-gold claim.',
        'next': 'If role coverage threshold fails, inspect a separately registered bounded alternate-negative batch without lowering the criterion.'}
    save(OUT / 'review-round1-summary.json', summary, exclusive=True)
    print(summary)


if __name__ == '__main__':
    main()
