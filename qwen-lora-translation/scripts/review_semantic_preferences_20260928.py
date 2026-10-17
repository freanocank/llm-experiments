"""Source-grounded assistant decisions; no human-gold or metric-truth claims."""
from collections import Counter
from replay_pilot_support_20260927 import ROOT, read, save, utc

Q=ROOT/'reports/semantic-preference-mining-20260928'
# Explicit notes for every reviewed candidate, including failures of the project reference.
ACCEPT={
3:('terminology_omission','Soul Trappers被译成灵魂囚徒，并漏掉黑沼泽巨兽这一狩猎对象；原译保留了猎魂者及其对象。'),
7:('untranslated_content','原译明确每月持续消耗；候选将upkeep保留为英语，未完成该机制名词的翻译。'),
12:('semantic_scope','候选把任何非霸主的统治者限制成领主，并新增一个[liege|E]；原译没有这项范围缩窄。'),
14:('condition_causality','otherwise healthy意为除该伤害外身体健康；候选用否则将必然伤害改成条件结果，原译保留伤害与健康并存。'),
15:('semantic_omission','each name bitten的噬名行为在候选中消失，只剩每一个名字；原译明确每次噬名。'),
19:('predicate_meaning','relentless thorn为持续阻碍，候选变为无法割舍的荆棘且祭仪阻挡灵魂的谓语关系破裂；原译保留阻碍关系。'),
26:('proper_name','Potentate的执政含义被候选潜隐地抹去；原译执政静修所保留该地点名称的主体，其他主要事件对应。'),
30:('quantified_condition','原文条件是长时间连一位王国级统治者都没有；候选改成失去了至少一个，条件范围不同。'),
32:('semantic_roles','unless限定攻击者的宗教；候选改为该文化角色的宗教，互换了豁免条件的主体。'),
38:('proper_name_hallucination','Hammerfell是落锤地名，候选熔岩落太阳凭空加入熔岩且破坏地点含义；原译地名与事件对应。'),
47:('proper_name_hallucination','Redguards译为雷达人，丢失红卫民族名称；原译保留落锤红卫人及统治保护关系。'),
54:('semantic_roles','已证明本族地位的是文化领袖；候选把证明行为归于innovation，原译施事正确。'),
57:('negation_exception','候选删掉than execution，非处决死亡的必要限制消失；原译明确保留非处决。'),
60:('semantic_relation','无法与他人分享/传承语言被候选改为无法使用语言，改变了能力与社会联系含义；原译传承更符合此句。'),
63:('terminology','Arbalesters为专业强弩手，候选弩农错置人员身份；原译武器、重甲及杀伤关系对应。'),
67:('roles_and_literal_integrity','候选把目标当成希望他们死的主体，还将[target.GetHerHis]改成不存在的中文变量；原译保留受害者临死指认我。'),
72:('predicate_meaning','封印的contain是禁锢力量，候选容纳误作容器承载，原译保留抑制力量及破除封印关系。'),
74:('semantic_relation','unknown strategems to be deployed at will为新获策略可随意使用；候选变成不知策略如何随意施展，反向表达能力/知识。'),
75:('proper_name_hallucination','Woodhearth的城市下水道被候选改成木质炉心的下水道，地点身份错误；原译炉木城及走私据点关系明确。'),
82:('terminology_and_coherence','reunited Cyrodiil被拼成重联赛洛迪尔的的心脏，Interregnum译成间隙时代；原译统一与空位时代语义明确。'),
84:('meaning_reversal','把危险沼泽变为杀戮地带被候选改成化险为夷，方向相反；原译死域保留攻击性含义。'),
87:('roles_omission','Betrayed受背叛者变成背叛者，且tight infantry formations被漏掉；原译保留受事身份和密集步兵阵型。'),
}
EXCLUDE={
1:'原译中享受甜点的主体也有歧义，差异不足以建立可靠整句偏好。',
2:'原参考最后一段遗漏王国/至高王国层级，不适合作正确答案。',
4:'High Kings/High Kingdoms的项目阶级映射需上下文核实，原译把其译为皇帝/帝国，先不训练该偏好。',
5:'主要为名称译法和措辞差异，候选未见可靠的重大含义错误。',
6:'原译末尾省掉liege，可能把信仰条件主语指向文化角色，不能用作干净正例。',
8:'两译核心豁免关系接近，候选并无明确更差之处。',
9:'候选刀刃受伤有错，但原译walk free作自由行动可能误解获释，暂不使用。',
10:'原参考有也字缺损及末段句法混乱，不作正例。',
11:'原译把accepts改为想，候选的死亡/宁愿死表达无清楚劣势。',
13:'原参考把wish us nothing but harm改为无法伤害我们，反转了意思。',
16:'候选only has eyes for误译，但原参考reached inside作向里面看，同样有明确动作错误。',
17:'原参考增加当前英文没有的说服母亲句，疑似版本差异。',
18:'原参考laid egg作孵卵，生产和孵化过程不同，不作为可靠正例。',
20:'两译含义相当，不能凭措辞或指标差异造偏好。',
21:'人口用词不自然，但不足以建立本轮要求的明确重大语义差异。',
22:'原译反身代词位置不自然，需核对界面展开；先不训练。',
23:'候选略有压缩，但两译都将wise women泛化为智者，正例不够干净。',
24:'原译sortition泛化为选举，候选抽签更精确，没有清楚偏好。',
25:'两译结尾代词指代有差异，当前证据不足以认定重大错误。',
27:'原译省掉旧居民/新来者并改变人称，可能有功能性创译，需游戏语境。',
28:'Ristaag名称和用词差异不足以说明候选语义明确更差。',
29:'原译新增我的心理感受并压缩多处描写，候选多为音译差异，不作本轮正例。',
31:'原参考中压迫/主宰关系句法不清，虽候选误译恐惧仍不选此对。',
33:'原参考漏掉为Morrowind作准备的地点，不作正例。',
34:'原参考压缩冰火描写且电流感受变成轰轰声，不作干净正例。',
35:'原参考增加施法者没学到家且将互不相容改成元素克制，需现场语境。',
36:'原参考省略孤独宁静被打破，源句又有后续拼接；不作干净偏好。',
37:'候选重复坚固、产生等不自然，但突破冲锋是否构成明确反义尚不足，避免主要依据语感。',
39:'核心动作和感受相同，主要是措辞偏好。',
40:'候选once误读有错，但原译也漏掉if any的犯罪不确定性，不选。',
41:'原译有一决斗的语病，候选关键关系基本保留，不选。',
42:'原译省去Hammerfell暖夜等信息，Werevulture译法需语境，不选。',
43:'原参考遗漏一级和末尾治愈动作，候选在这些信息上更完整。',
44:'原参考significant作知名，候选与其相对优势不确定。',
45:'两译各有压缩/添加，原参考同样省略毛皮肌肉等描写。',
46:'原参考遗漏orichalcum材料；候选虽误译黄铜，原译也不够完整。',
48:'主要用词自然度不同，核心疫情和人口关系一致。',
49:'原参考增加如何进去已确定且拼接姓名/代词不自然，不作正例。',
50:'两译主要是文风差异，本条原参考新增母亲句有英文支持，与17区分。',
51:'术语译法可能有项目偏好，原参考也有扩写，缺少确定的重大语义反例。',
52:'原参考把person they slighted译为被歧视的人，受冒犯关系不准确；候选也错，但不选。',
53:'当月开始和按月有差别，但时点与周期均可能在机制中成立，先不作强偏好。',
55:'原参考增加草草/正巧/严词厉色，且tainted seed所指需语境，不选。',
56:'原参考背叛歧莫的敌人与Chimeri betrayers施受不同，两译均有风险。',
58:'候选丢掉高亮并重复变量，但原参考缺少cast动作；本轮不选较弱的格式偏好。',
59:'两译核心关系对应，不把文风偏好当明确错译。',
61:'原译突进小阵型也可能误将编队方式当目标，不作正例。',
62:'许可/可能和时间表达差异需机制上下文，当前不作为确定反例。',
64:'主要是文风和称谓差异，未见可确认重大错误。',
65:'rend在该隐喻中含义与项目译文收获之间存在歧义，不强行选作正例。',
66:'原参考多血的思想等含义不稳定，不能用作可靠偏好上项。',
68:'to my name与噬名机制的双关、原译欢愉扩写均需语境，不选。',
69:'原参考将past lovers改为逝去的旧爱、red chambers作血管，解释性变化较大。',
70:'候选代价指血偿可由上下文推知，不将合法省略当重大漏译。',
71:'原参考没有起来明显残缺，不能当正确答案。',
73:'原参考省掉陌生词句及未来场合的信息，不作正例。',
76:'原参考anxiety作痛苦并变and为因为，偏好上项也存在含义变化。',
77:'两译保留勇气延续，主要流畅度差异，不选。',
78:'候选take its toll误译有所回报，但原参考accepts改为想，保留问题而不训练此对。',
79:'原参考上天入地增加原文没有的地下运动；不作干净正例。',
80:'核心含义接近，主要风格差异。',
81:'原参考新增传送门并将傲慢变成证明实力，不作干净正例。',
83:'原参考祭祀室的殷红人安心有字词缺失，不选。',
85:'主要措辞差异，不能只因与参考相似就偏好原译。',
86:'原参考同样未清楚保留别人欠我的一千件事，且将unbearable改成炸裂，不选。',
88:'原参考将tracked变成射中眉心等扩写，无法作为干净语义正例。',
89:'候选引号是格式差异，未见足够重大语义问题。',
90:'两译都突出曲折比秘密本身吸引，主要文风差异。',
91:'核心含义完整，主要用词偏好。',
92:'候选确实漏掉流血致死，但原参考得字及之囚等表达残缺，不采用。',
93:'原参考信封为错字，候选含义完整。',
94:'原译将deeds解释为能力，候选压缩行为思想；上项也非精确，先不选。',
95:'原参考把Khajiiti cavalry替换为森切骑兵，候选族属关系更接近原文。',
96:'mortality的比喻涉及凡性/死亡，原参考同样有解释性改动，不选。',
}

def main():
    rows=read(Q/'candidates.json');assert len(rows)==96
    assert set(ACCEPT)|set(EXCLUDE)==set(range(1,97)) and not set(ACCEPT)&set(EXCLUDE)
    decisions=[]
    for r in rows:
        n=r['review_index'];accepted=n in ACCEPT
        kind,reason=ACCEPT[n] if accepted else ('not_a_reliable_pair',EXCLUDE[n])
        decisions.append({**r,'decision':'accept_pair' if accepted else 'exclude_pair','error_category':kind,'review_reason':reason,
            'reviewer':'assistant_source_grounded_review','independent_human_gold':False,'target_rewrite':False})
    save(Q/'review-round1.json',decisions,exclusive=True)
    summary={'utc':utc(),'reviewed':len(decisions),'accepted':len(ACCEPT),'excluded':len(EXCLUDE),'accepted_categories':dict(Counter(v[0] for v in ACCEPT.values())),
        'interpretation':'Risk-enriched selected sample, not a corpus error-rate estimate. All labels are assistant judgments.',
        'training':'NOT_STARTED','minimum24_reliable_pairs_met':len(ACCEPT)>=24,
        'next':'Because fewer than24 pairs met the predeclared criterion, extend review by32 previously unreviewed sources using the same frozen eligibility/ranking; do not lower the quality criterion.'}
    save(Q/'review-round1-summary.json',summary,exclusive=True)
    print(summary)

if __name__=='__main__':main()
