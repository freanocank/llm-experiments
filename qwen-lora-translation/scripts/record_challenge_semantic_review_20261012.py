"""Record an unblinded assistant reading, separate from frozen evaluation results."""
from pathlib import Path
from statistics import mean
import datetime
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/challenge100-validity-review-20261012'

# These are reading notes, not automatically inferred labels or human gold.
NOTES = '''
两者主要语义相同；Seed44比DS01少“的”，不足以把COMET分差当作明显质量差。
DS01把格式结束符#!写成#！，Seed44保留；正文大体可读，这是明确格式差异。
两者基本传达含义；Seed44的“stress损失”偏生硬，不能仅凭宴会/盛宴判胜。
Seed44把要塞以南直到Archon改为Archon以南，且省去Hist导师及Endeavour知识；DS01地理范围较准但Hist也有误译；参考亦有省略。
两系统这条输出相同，无可判别质量差。
两系统这条输出相同，无可判别质量差。
DS01回显Module、上下文和标题；正文并非整段失译。Seed44干净但仍有文学表达损失，需分开评格式和语义。
源文My opponents，参考写“你的对手”；两系统保留“我的对手”，参考存在人物指向不一致。
“我的思想属于我自己”与“我的思想由我自己主宰”均合理，参考“我心依旧”较自由；大分差不对应明显语义差。
两系统将Sanguine作普通形容词处理，均未采用参考“桑吉恩”；涉及设定术语，不能用词面相似替代术语确认。
Steppe译“草原”或“干草原”均需项目规范确认；空格及词形差不宜直接定为严重错译。
DS01回显提示表头，但正文主要关系保留；Seed44没有表头，部分措辞仍生硬。
原文明确Ruler and court；Seed44写“为统治者[court|E]提供”丢失并列受益者，DS01保留“和”；Seed44仍略高分。
DS01把$doctrine_clerical_function_name$改成方括号字段；Seed44保留字段但残留英文The，属于混合问题。
原文Don't eat everything at once；两系统保留“一下子吃光”，参考“别什么都吃”改变了限制含义。
Seed44将true colors直译“真正色彩”不自然，DS01“真实面目”更合适；主要关系未见明确相反。
Seed44省去夺回城市周边土地的行动，并增添数百年前；DS01保留周边土地，Seed44仍略高分。
Seed44末句时间表达明显生硬；参考把沼泽的声音写成寂静，与当前原文不一致；DS01较顺但恢复状态措辞亦需斟酌。
英语try to pinch的主体及动作表达本身别扭；Seed44和参考让叙述者捏螯，DS01让蝎子夹我；保留疑点，不当已确认真值。
DS01将时间性的As写成“作为”造成起句关系不顺；两系统末句都有生硬表达。
DS01针叶林/瓦伦森林更接近项目参考；Seed44泰加林/瓦伦伍德是项目术语差，需规范确认，不能自动视为语义错。
两系统基本保留继承规则；DS01把末尾字面换行变为实际换行，需结合写回格式判断，未做游戏运行验证。
两者保留20及技能/特质条件；Seed44的“是trait”比DS01“拥有trait”生硬，未认定条件反转。
原文同一owner字段先攻击又救援，需脚本上下文；不能把原文自身角色疑点算成模型新增错误。
DS01回显Module与上下文；两者正文大体相近，Seed44部分动作措辞生硬。
两系统主要叙事关系保留，名称译法不同；不能仅以更接近项目音译判整体质量。
两系统语义大体相近，Seed44动态副词位置可能影响实际渲染；无游戏运行证据，不强判错误率。
DS01完整复制英文而未译中文；其余九轮有中文但都带表头。Seed44实际完成中文翻译，但专名及末尾内容有损失；参考漏誓约禁忌整句。
Seed44地名更贴项目，但航行方向及商业结尾有简化；DS01也未充分体现down the river，不能把术语优势当全面准确。
两者大体传达情节；owner攻击/救援的疑点来自源文，不据此认定模型反转；Seed44有直译腔。
当前英文阈值three，参考两处为两个；Seed44首句正确但第二段省阈值，DS十轮都将概念字段翻译成中文，破坏原字段。
“准备去死”与“准备受死”均合理，不能把小分差当决定性质量差。
两者主要情节相近；Seed44贵客合并important/noble，DS01保留较完整，未见关键情节反转。
两者动态字段相同，native关系中文生硬；需要实际文化名称渲染确认可读性，未作游戏内验证。
字迹/笔迹和糟糕/拙劣均合理，主要判断伪造一致。
两者均保留甲壳与螫刺；参考省甲壳并把stung弱化为碰了下，不能按参考词面判两者新增错误。
源文joins me，Seed44“加入了我们”变为复数，DS01“加入了我”保留人物数量；动态副词位置亦需渲染。
两者主要版本字段完整；名称及MP缩写译法差异，需项目风格，不能按数字写法自动判胜。
三方中文一致，无系统差异。
两者基本正确表达相遇、心动、招手，差异以措辞为主。
“迷人的历史片段”与“有趣的一段历史”均合理，没有明显实质错误支持分差。
Seed44首句遗漏鹦鹉在房内飞翔，DS01保留；其余取名结构大体相同。
DS01将[titles]改为[title]，Seed44保留原字段；语义近似但字段完整性有明确差异。
两者正确表达宁愿自己在庭院训练；措辞差不宜放大。
两者大体保留战争与决斗限制；Seed44略去禁止殖民的具体用途，DS01“禁止大议会殖民”施事含义需结合句法，均不完美。
Seed44把“你打算杀人”变为“你打算杀谁”，并把脸上表情/质问我关系译乱；DS01较准确。
Seed44用“攻击了它们”指原文人的对手，DS01“伤到了他们”较准确；其余主体关系相近。
两者保留至少一伯爵领的条件；Seed44将scales with写为增加而上升，超出原文明确性；DS01较中性。
两者都留Wispmother英文；DS01还残留haunting，Seed44部分形容有简化，不能认定任一完整符合项目本地化。
“与神的联系”与“与神相连”均传达Link；0.08743分差不对应明显质量鸿沟，Divine项目术语另需确认。
两者大体正确保留神灵保护部落及逃过循环；Seed44尤库达/DS01约库丹为术语差。
DS01带提示表头，正文关系基本正确；Seed44用项目地名。参考一处把Leyawiin改为Tamriel，与当前英文不符。
DS01句式更顺；两者保留循环与延缓厄运的逻辑，未见值得按单条分差夸大的决定性差异。
Seed44把reflect well on me译成“让我在我身上留下好印象”，DS01“脸上有光”较准；参考好运亦非同义。
DS01回显表头并把[terrain|E]等概念字段译成中文，另有[ perks|E]字段增空格；Seed44保留字段，但若干项目术语不同。
Seed44采用项目地名利雅文，DS01音译莱亚维因；这是实际项目术语适配优势，不等于通用语义能力差0.096。
Seed44把没能留下子嗣变为没能力为孩子提供东西，核心内容错误；DS十轮虽负担得起直译生硬，仍主要保留留下孩子。Seed44对DS01和十轮均值仍高分。
Seed44黏液怪更接近项目泥怪及后文ooze，DS01沃里原质缺少怪物实体表达；术语适配有益，但0.224差不宜解释成准确率提高。
两者基本保留宠物战斗、分散注意与啄击；主要为句式差，未见决定性质量差支持排名。
Seed44把Satakal's Hunger译饥荒，DS01又有吞噬之灵的额外解释；均需设定核实，不据单条分差定胜。
DS01省去[historical_character.GetHerHim]字段，中文可理解但原字段未完全保留；Seed44保留，正文主要意义接近。
DS十轮均回显表头/标题；两者正文基本完整，Seed44地名更贴项目。高分差同时混入格式与术语因素。
DS01省去[historical_character.GetHerselfHimself]字段，Seed44保留；两者主要名声/非凡含义相近。
Seed44把mortals are not beyond gods的可及关系反向表达，DS01较准；参考“远行对凡人毫无意义”也偏离原文beyond mortals。
定义/决定仅为词面差，两者主要关系与宏字段保持。
两者基本保留动物衰老、轻咬与不再唤醒的叙事；参考省部分形容，不据措辞判胜。
Seed44将ooze怪物写食人虫，且“吐出剔净的骨头”变“吐出被剥去骨头的残骸”；DS01较准。参考漏解剖与机动性句群。Seed44比DS01仍高0.00842；十轮均值差另受DS三轮完整复制英文影响。
DS01回显表头，正文主要情感逻辑保留；Seed44较干净，不能把全差都归于情感表达。
两者基本传达创新/本土区域不解锁；参考加入界面bug解释，当前英文只说下方图片，需项目版本上下文。
Seed44将Ruptga-oriented变成破裂信仰并混乱留下者/离开战士关系；DS01前半较准但结尾留英文，均有实质缺陷。
两者选择永久地形的意义基本正确，DS01句式较自然，未见主要逻辑错误。
Seed44把外表未变修饰到肉眼所见的世俗宫廷，且soon弱化终将；DS01保留外表未变及即将点燃世界。
Seed44省去手中虫子及一处动态SheHe；DS01保留虫子但省去部分动态字段。语义、字段不能混成单一全优判断。
两者保留宠物取食；DS01钳子比Seed44爪子更具体，并省一处HerHis，需分别看语义和字段。
Seed44把行政制法律译管理法律，丢失具体政体含义；DS01行政法律更接近。
两者都保留掌握幻术以防御；参考改为预防法术，方向有差；Sera可能是称谓而非人名，需设定而非直接判正确率。
两者保留咬击，参考弱化为碰了下；DS01“它们”指对手有代词不当，Seed44为他们。
两者主要地形表相同，泰加/针叶及瓦伦伍德/瓦伦森林属术语问题；字段保留。
Seed44与DS01两句都正确且DS01自然；COMET分别0.90729/0.67973差0.22756。十轮中两轮“早就到家”时态稍有强化，不能忽略，但其余八轮也合理。
两者主要数目与不解锁含义一致；参考界面bug说明未在当前原文，不以此扣模型漏译。
Seed44明确让叙述者试图让鹦鹉振翅，原文动作主体应继续为鹦鹉；DS01拍翼主语亦不够清楚。参考还增添爬上大腿，版本/创译待核。
两者主要宗教观点保留；Seed44弱化alone但整体对比仍在，DS01更完整；不以词面断言严重差。
Seed44漏掉Conjuration蒙污名且变为死灵法术是一魔法流派，专门学科也被换；DS十轮保留召唤系污名，COMET方向与这一实质差一致。
两者信件主要内容正确；参考额外加入社交活动，当前原文没有，不能用参考作无条件真值。
DS01将[Culture.GetName]改为[Culture.GetName()]；Seed44保留原字段，数值分差并未体现这一功能差异。
源文自身以In残句结束，不是生成被截断；Seed44把few moments写几分钟，DS01片刻较准，但DS01有#！及缺失#!，Seed44还重复一组强调格式。
DS01把[owner.GetHerHis]写为[owner.GetHerHis)]，存在明确字段损坏；两者正文有直译腔，需动态渲染再评风格。
两者主要设施/掠夺规则保留；都将Grandeur写威望，与参考显赫度不一致，术语应据项目表确定。
很荣幸/不胜荣幸均自然；不按0.0198分差判明显质量差。
Seed44保留打滚；DS01简化打转并增添叼走动作，主体基本一致，程度需实际宠物设定确认。
两者主要关系保留，As的中文因果/时间处理有差，仍未达到可无条件判胜的依据。
两者保留任一条件及创新要求，差异主要为衔接字；无需按词面判输赢。
Seed44残留英文The；DS01译净且字段保留，略低分与此方向一致。
两者保留打滚与取食；DS01增“叼走”动作，Seed44拿起也带人类动作色彩，需设定确认，不强判严重度。
两者均按尸体理解unmoving body，原文并未明言已死；参考亦相同，不能把一致当已核实事实。
DS01“伸手探向腰带”较准确，Seed44“去拿腰带”轻微改动作目的；主要袭击关系保留。
Seed44克瓦玛更贴项目设定，DS01将scrib误作小书虫；这是可见的领域适配收益，但精确生物名仍需术语表。
关注/观察下一步行动均合理，未见明显语义差支持小分差。
Seed44再现“让我在我身上留下好印象”的错误，DS01“为我增光”较准；参考“带来好运”亦偏义。
DS01回显表头，正文多数关系保留；Seed44把HandClawPaw外又加手，可能动态冗余，需渲染确认。
'''.strip().splitlines()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert len(NOTES) == 100, len(NOTES)
    source = ROOT / 'reports/challenge100-20261012/comparison.local.json'
    comparison = json.loads(source.read_text())
    quantitative = json.loads((OUT / 'quantitative-audit.json').read_text())
    selected = [28, 31, 57, 62, 67, 79, 83]
    records = []
    for i, (row, note) in enumerate(zip(comparison, NOTES), 1):
        ds = [row['COMET'][f'DS_{j:02}'] for j in range(1, 11)]
        records.append({
            'index': i, 'segment_id': row['segment_id'], 'key': row['key'],
            'source': row['source'], 'reference_unchanged': row['reference'],
            'seed44': row['translations']['seed44'],
            'DS_01': row['translations']['DS_01'],
            'seed44_COMET': row['COMET']['seed44'],
            'DS_01_COMET': row['COMET']['DS_01'],
            'DS10_mean_COMET': mean(ds),
            'delta_to_DS01': row['COMET']['seed44'] - ds[0],
            'delta_to_DS10_mean': row['COMET']['seed44'] - mean(ds),
            'assistant_reading_note': note,
            'DS_all10_additional_read': i in selected,
            'human_evaluation': '',
        })
    bundle = {
        'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status': 'ASSISTANT_FULL100_UNBLINDED_READING_WITH7_ALL10_CASE_CHECKS',
        'scope': 'All100 complete source/reference/Seed44/DS01 personally read; seven fixed cases additionally read all10 cached DS rounds (identical variants grouped). Base/SFT full semantic rereading not performed.',
        'reviewer': 'Assistant, unblinded to systems and scores; not independent human MQM or gold labels.',
        'official_scores_changed': False, 'api_calls': 0, 'neural_rescoring': False,
        'training_updates': 0, 'training_and_automations_remain_stopped': True,
        'sources': [{'path': str(source), 'sha256': sha(source)},
                    {'path': str(OUT / 'quantitative-audit.json'), 'sha256': sha(OUT / 'quantitative-audit.json')}],
        'records': records,
    }
    (OUT / '逐条译文复核.json').write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + '\n')
    md = [
        '100条逐条复核记录', '',
        '本记录为助手在知晓系统与分数条件下的实际阅读意见，不是独立人工金标，也不据此计算翻译准确率。所有原文、原参考和译文逐字保存在同目录逐条译文复核.json；人工评价字段保持空白。', '',
        '| 序号 | 本地化键 | 实际阅读意见 |', '|---:|---|---|',
    ]
    for row in records:
        md.append(f'| {row["index"]:03} | `{row["key"]}` | {row["assistant_reading_note"]} |')
    (OUT / '逐条译文复核.md').write_text('\n'.join(md) + '\n')
    receipt = {
        'status': 'RECORDED_AND_READ_BACK', 'records': len(records),
        'all100_reading_notes_nonempty': all(x['assistant_reading_note'] for x in records),
        'all100_human_cells_blank': all(x['human_evaluation'] == '' for x in records),
        'additional_all10_cases': selected,
        'aggregate_numbers_from': 'quantitative-audit.json',
    }
    saved = json.loads((OUT / '逐条译文复核.json').read_text())
    for original, reread in zip(comparison, saved['records']):
        assert original['segment_id'] == reread['segment_id']
        assert original['source'] == reread['source']
        assert original['reference'] == reread['reference_unchanged']
        for k in ['seed44', 'DS_01']:
            assert original['translations'][k] == reread[k]
        assert abs(reread['delta_to_DS10_mean'] - (
            original['COMET']['seed44'] - mean(original['COMET'][f'DS_{j:02}'] for j in range(1, 11))
        )) < 1e-12
    receipt['notes_sha256'] = sha(OUT / '逐条译文复核.json')
    receipt['frozen_comparison_hash_unchanged'] = sha(source) == quantitative['sources'][1]['sha256']
    assert receipt['frozen_comparison_hash_unchanged']
    (OUT / 'semantic-reading-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == '__main__':
    main()
