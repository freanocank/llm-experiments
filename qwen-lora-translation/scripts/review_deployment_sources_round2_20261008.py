"""Record the root assistant's actual full-text review; never rewrite targets."""
from collections import Counter
from pathlib import Path
from negative_refresh_support_v2_20261008 import ROOT, check_frozen, item, read, save, sha, utc, verify
from generate_deployment_errors_20261008 import digest

OUT = ROOT / 'reports/deployment-error-mining-round2-20261008'
# K = adequate for this bounded experiment, E = material reference issue,
# U = unresolved context/meaning. These are assistant judgments, not human gold.
NOTES = {
1: ('E', '原译漏掉严厉宣告，以及当地底层和被排斥者嘲笑家族内斗的一整层信息。'),
2: ('E', '一直害怕发生的事译成一直意难平，改变叙述者对危险的预期。'),
3: ('E', '希望农民更高产变成希望农民转产饮料，并漏掉饮料提升情绪的作用。'),
4: ('E', '让马滑停译成从马背滑下，改变骑士动作；all comers也泛化为所有人。'),
5: ('K', '请求建礼拜场所、信徒身份、改信难度与宽容可能增强凝聚力的权衡均保留。'),
6: ('E', '不容异己的军队摧毁其最大王国被压缩为被征服，丢失施事和王国被毁信息。'),
7: ('E', '原文是撤离会延迟当地全部令状；译文将延迟并列到不撤离危及保密性的后果，因果范围不清。'),
8: ('E', 'may not be as well versed译成断然不可能，概率判断变成确定否认。'),
9: ('U', '会议名称的英文释义on the subject of Yokuda与尤库达臣民团体不等同；缺少项目命名依据，暂不作为完整正确目标。'),
10: ('E', 'if I consider conversion译成如果我皈依，把考虑改信改为已作改信决定的条件。'),
11: ('E', 'in a long while限定的最差艺术家变成我见过的最糟糕艺术家，丢失明确时间范围。'),
12: ('K', '矮脚瓜尔走红、周边商品、地位象征以及贵族欲购本人宠物的论元保留；局部句式生硬不当作实质错译。'),
13: ('E', 'Mephalic skills的技能所属信息被省略，不能把缺少这一限定的译文作完整目标。'),
14: ('E', 'keep the Altmer free译成让傲特莫重获自由，将保持自由改成恢复已失自由。'),
15: ('K', '泥球击中叙述者、投向显贵的习俗理由与另一参与者手爪沾泥线索保留。'),
16: ('E', '原译出现表达信息2的明显污染字符，且will被弱化；原样保留隔离，不代改目标。'),
17: ('E', '动态主格和所有格相邻造成残句，漏掉贱金属转金过程，并把继续繁荣改成下次必然大量产金。'),
18: ('K', '侄子与黑液异端、另一支系转向高精灵、家族外科洛维亚入侵的关系及树木比喻保留。'),
19: ('E', '转身及时看见倒地改为前往声源后见已倒地；结尾GetHerHis后丢失leg，成为所有格直接接现在。'),
20: ('E', 'little GirlBoy从叙述者的幼年身份移到故事定语；还增添一小群并丢失one of the moons的限定。'),
21: ('E', 'shadowy agents被编成名为阴影之选的组织，付费委托也被省略。'),
22: ('U', '原文只说此故事用于劝阻深入沼泽，原译新增我以为只是虚构及泛化为远离沼泽；创译依据未核实。'),
23: ('K', '年末习俗、长老讲述、贪食者扮狼强壮者扮熊及三个具体演员字段均保留。'),
24: ('E', 'dish菜肴译成盘子，halting grasp的制止动作译成断断续续抓握。'),
25: ('E', 'as is common for our people的族群常态信息被完全省略，削弱灵魂归属争议的背景。'),
26: ('K', '偷情双方、抚摸者的手爪与被抚摸者身份、公开后丑闻的条件均保留。'),
27: ('K', '拒绝食用死者的施事和对象、违背神意及负面来世的反问均保留。'),
28: ('K', '低估对手、己方战败与疼痛尴尬，以及第三人未目睹的否定关系完整。'),
29: ('K', '持刀者、被接近者、双重亲属字段与叙述者持临时武器冲上的动作关系完整。'),
30: ('U', '原文和原译均是未完结的拼接片段；未核实后续拼接用途，先隔离而不称为已确认误译。'),
31: ('K', '谁牵谁的手、仆人的动态性别、先怀疑后抓到二人的证实关系保留。'),
32: ('K', '两地贸易关系、本人地区出产兽皮、对方获得兽皮与尚需说服的关系保留；幸运改成明智有语气变化，不宣称逐词完美。'),
33: ('E', '动态性别的marry固定成嫁给，n\'wah外来者贬称变成笨蛋，改变性别与排外理由。'),
34: ('E', '结尾所有格GetHerHis直接接伸出双手，字段句法不成立且单手变双手；赐福处也有所有格错位。'),
35: ('K', '原继承人死亡、人民失去预期后继者、新人接替死者并在叙述者死后领教的时间与角色关系保留；失继承人的措辞生硬不当成语义金标。'),
36: ('E', '负责本令状的分会会所被抛弃省成令状未获保佑，丢失分会范围，Grandmaster与Master层级也混同。'),
37: ('K', '轮回研究、教士建议保密避免恐慌、研究可能错误的反问均保留；计算一词结合末日时间语境可解释。'),
38: ('E', 'attack people增译为造成伤亡，加入原文未声明的伤亡事实。'),
39: ('U', 'toy被固定为玩偶；未核实此动态儿童实际玩具的类型，不据猜测将该缩窄当正确目标。'),
40: ('E', 'Thrall奴仆译成大师，改变逃亡者等级与身份。'),
41: ('K', '农奴逃脱、剧团、艾琳诺遇占卜者、引导至阿塔姆与师承及首任大法师的传记关系完整。'),
42: ('E', 'expensive ingredients的昂贵成本限定丢失，原译有一些技炼金术士的残缺字词；不修写训练目标。'),
43: ('E', '对怪鸟尖叫只会使情况更糟的一整项行动后果被漏译。'),
44: ('U', 'gasps改成大喝并新增该死，压缩最后合理行动的反问；可能是表演性改写，未核实用途前隔离。'),
45: ('U', 'take after me在继承酋长语境下可能指接班而原译仿效；没有进一步语境不把某一义项当金标。'),
46: ('E', '人生阶段的重要里程碑变成重要的位置，伸手触及零石变成找到，丢失成长仪式推进关系。'),
47: ('K', '藏匿普查对象、雇主印章及智慧足以解决、结果虽不穷尽但满足未来数年与合同要求的限定保留。'),
48: ('K', '教导新技巧、花钱修换腐烂部位的两种投资，以及值得时可兼做两项的条件完整。'),
49: ('K', '贸易退潮、拒绝靠岸、停工抢掠、商会停业与少量阿尔贡人勉强维持的过程保留；骨干属压缩表达。'),
50: ('K', '沙丘风沙变动、日雾夜沙妨碍辨向及不慎会长期迷路的条件保留；风的温暖修饰有省略，不据此声称译文完美。'),
51: ('K', '信仰集合、崇拜者特点、奴役融合凡界目标、牺牲者永远服役及地域评价完整；名号沿项目原译不单凭术语差异判错。'),
52: ('K', '蛞蝓以自身幼体制皂、增强死灵能力、新货供售及购买者嫌贵的论元和权衡保留。'),
53: ('E', '新增食嫩枝、做肉球及香料果汁腌制，漏掉巨橡最外枝及猿人跳跃捕捉的原叙事。'),
54: ('E', 'special blend of locally sourced herbs变成一种当地特殊草药，山泉取水变成提炼，改变配方与过程。'),
55: ('U', 'stand and fight扩成死战到底决不妥协，加入战斗到底的承诺；可能创译，未获用途依据先隔离。'),
56: ('E', 'Aldmeriad书名误作高精灵；卷轴赋予短暂故事不朽的施受关系倒置为卷轴被赋予不朽。'),
57: ('K', '洞窟精灵红牛形态、保护人免邪恶及攻击窃贼的不同对象完整。'),
58: ('K', '沙漠或毗邻山脉的二选一范围，以及只有傻瓜或专家尝试穿越的限定保留。'),
59: ('E', '源头明确指向恶鼠却译成是否由它导致的疑问，infectious glee的神态也未表达。'),
60: ('K', '先祖统治、帝国无法挑战、后被迫让地给布莱顿臣民及现时复兴的时间角色关系完整。'),
61: ('K', '首次由我统一、子民期待，以及发展现有瑞驰或外扩建大国的两条未来方向保留。'),
62: ('K', '领地扩大带来控制难度、领主已用的体制及向其求助重组的方向与字段保留。'),
63: ('K', '已摆脱帝国统治、洗刷臣服耻辱、不再与同胞为敌的前提和否定关系保留。'),
64: ('K', '因苍翠誓约放弃农业、改以其他方式获取食物家材贸易品的因果和范围保留。'),
}

def main():
    check_frozen()
    verify(read(OUT/'plan.json')['inputs'])
    candidates = read(OUT/'source-candidates.json')
    assert len(candidates) == len(NOTES) == 64
    rows = []
    names = {'K':'ADEQUATE_PROJECT_REFERENCE_FOR_THIS_BOUNDED_EXPERIMENT',
             'E':'MATERIAL_ORIGINAL_ERROR', 'U':'CONTEXT_OR_MEANING_UNCERTAIN'}
    for p in candidates:
        r = p['row']; category, note = NOTES[p['review_index']]
        rows.append(dict(review_index=p['review_index'], segment_id=r['segment_id'],
            group_id=r['leakage_group_id'], decision='KEEP_FOR_GENERATION' if category=='K' else 'QUARANTINE',
            reason_category=names[category], reason_zh=note,
            full_source_and_project_target_actually_read=True,
            source_sha256=digest(r['source']), project_target_sha256=digest(r['target']),
            source_words=p['cues']['words'], already_in_6928_SFT=p['already_in_6928_SFT'],
            reviewer='root_assistant_full_text_review', human_gold=False, target_rewritten=False))
    kept=[r for r in rows if r['decision']=='KEEP_FOR_GENERATION']
    result=dict(utc=utc(), status='ALL64_FULL_SOURCE_TARGET_READ_NOT_HUMAN_GOLD',
        candidate_file_sha256=sha(OUT/'source-candidates.json'),
        retained_for_generation=len(kept), quarantined=64-len(kept),
        retained_long80=sum(r['source_words']>=80 for r in kept),
        retained_already_in_6928_SFT=sum(r['already_in_6928_SFT'] for r in kept),
        reason_counts=dict(Counter(r['reason_category'] for r in rows)),
        limits_zh='助手实际完整阅读64对后的实验准入判断，不是人工金标或准确率。隔离含明确问题和待核实创译/用途；保留不保证每处术语或文风完美，不修改任何原译。新生成仍需逐条全文复核。',
        source_chunks=[item(p) for p in sorted((OUT/'source-review-chunks').glob('*.json'))],
        recorder=item(Path(__file__)), rows=rows)
    save(OUT/'source-review.json',result,exclusive=True)
    print({k:v for k,v in result.items() if k not in ('rows','source_chunks')})

if __name__=='__main__': main()
