"""Archive source-grounded assistant review of the preregistered examples.

These are explanations of frozen outputs, never new targets or human gold.
"""
from coverage_accum_support_20261003 import *


NOTES = {
    'dev200': {
        'EK2-6e7a45c87243d5b30774': '新SFT与DPO逐字相同，也与父输出相同。省略[physician.GetSheHe]可使中文避免重复主语，但功能标记是否必须显示需项目核查；不能仅凭计数认定错译。DPO把旧版“你确定吗”恢复为“你确定要这么做吗”，并将“喝下”恢复为“喝光”，动作完整性更接近原文。',
        'EK2-2d8d6d3bdce508abebad': 'DPO高于SFT的COMET并非新修复：DPO逐字等于父模型与batch1 DPO。SFT“神盾卫”可能加入原文没有的设定，然而各模型的Sancre Tor专名都未遵守项目译名；不能把DPO高分当术语已正确。',
        'EK2-475b921dd8a966738e7d': '新DPO相对batch1 DPO丢掉火焰吞噬结构、冲击造成破坏及高大建筑等信息，形成可见退化。SFT保留刺眼闪光、破坏广泛和火焰，但结尾“只持续了几秒钟”误把即将倒塌的时间变成持续时间。两者仍不是完整正确译文；此处不能以DPO平均分上升掩盖实际遗漏。',
        'EK2-9e25d825519559d0d4a5': 'DPO“结束之前”与SFT“终结之前”大体等义，旧DPO“终结到来之前”也可接受。COMET约0.091的DPO减SFT差主要伴随措辞变化；是否必须用“湮灭”需要剧情及术语上下文，不能把分差当同幅度语义退化。',
        'EK2-ee4855486690b131a488': 'DPO“脱离控制杆和锻莫城市独立运作”比父模型和SFT的长串否定顺畅，但仍未清楚区分无需控制杆与在城外运行两个条件。DPO和batch1 DPO均丢失末段coffers国库归属，SFT保留；DPO另把creation译成泛化的“东西”。原文结束引号没有在小模型中保留，应结合片段拼接用途复核。',
        'EK2-70412aad0503e08d3154': '新两组逐字相同。两者都把[finder.Custom(\'InsultNoun\')]替换成[yagrum.GetWomanMan]，可核验为不同函数；漂移没有被新批次修复，强调范围也从claim移向不。新版本“其他任何锻莫”仅为局部措辞。DeepSeek保留辱称函数却把强调结束标记写成#！，同样不能当完整正确对照。',
        'EK2-803db55f14943d31f76b': 'DPO“尽他们的职责”回到父模型措辞，SFT及batch1 DPO“出力”也是pull their weight的合理译法。二者并非明显一对正确/错误，约0.102单条COMET差提示参考措辞敏感性；该条贡献超过本轮DPO减batch1 DPO开发净增量的三倍，其他条目抵消收益。保持全部条目参与均分。',
        'EK2-8bc619cf932c94d7808b': '四个小模型输出完全相同。“thermal lands”不能仅凭本句认定“热带土地”或DeepSeek的“温泉之地”哪个更符合设定；需要地理背景。SHA随机例子没有显示新训练收益。',
        'EK2-85831da1187ddffaf642': '最长开发文本中，SFT和DPO都把constructs泛译为构造，且漏掉mundane与魔法的对照、picking the lock的撬锁细节。DPO恢复开场通过文字看到景象的表述，但没有修复核心遗漏。DeepSeek更明确保留凡俗手段与构造体，同时其矮人/锻莫译名仍需项目判断。',
    },
    'regression300': {
        'EK2-ce8d2e9e7d999e4b7d7c': 'SFT输出只有四次克隆函数拼接，虽正常EOS且可全文评分，仍是严重内容丢失与重复，不等于达到长度上限。DPO保持完整叙述却把[self_replication|E]替换为克隆函数，旧DPO也有此问题；DeepSeek保留两种不同标记。SFT退化这一条贡献其对batch1 SFT总体COMET下降约87.65%，不删除它，也不据单例推算总体错误率。原译首段自身省略增强力量及寿命例子的结构，不能盲作金标。',
        'EK2-ee479aebd12aed2b2405': '最长回归文本中新DPO、SFT和batch1 DPO均漏早餐后与shouting at conscript mages的喊话动作。DPO“很累”相对SFT“很枯燥”偏移tedious；其COMET下降不是纯标点差。Mi[ROOT.Char.GetLadyLord]含疑似上游拼写问题，尚未核实，不根据它更改参考或训练。',
        'EK2-0d3d10460a87776ba8fb': 'SHA选择的多角色关系例中，三种小模型完全相同，均保留两位角色和共同服役期间成为朋友的关系。可作为本轮没有必要变更的例子；不是所有多动态根都会出错。',
        'EK2-ded869b9d3f20766d8fc': 'DPO“我的宫廷法师不处理这些？”相对SFT和batch1 DPO省掉应当，削弱Shouldn\'t的预期/职责反问。这是源文可核对的语气与情态损失，比纯同义分差有更具体依据；本轮批次没有稳定保留该信息。',
        'EK2-8be0cb6d9276943414c7': 'DPO和SFT相同；扔进与旧版丢进为近义改动。Oblivion既可能是游戏专名也承载诅咒式表达，DeepSeek的见鬼去吧和项目的湮灭需要结合事件语气判断，不据单句判定绝对赢家。',
        'EK2-607b1fd6e1b5c6f8e3a1': 'DPO与batch1 DPO相同，滚开可作Out of my sight的自然意译；SFT“滚出我的视线”保留了字面视线要素。COMET约0.113的差不能单独证明DPO有严重漏译，需区分正常创译与叙述信息缺失。',
        'EK2-5f83e723f4ef96cd2742': 'DPO恢复两枚技能图标，较旧DPO约+0.200单条COMET，贡献DPO回归净增量约76.00%。但同时留下Arcana/Stewardship英文并重复前面的奥法/管理；SFT也留下英文。真实改善是图标恢复，仍有技能名与布局问题，不能称整条合格。',
        'EK2-6d9d542a45d49890e5e4': 'SFT、DPO和batch1 DPO逐字相同，均丢掉@skill_arcana_icon!与@skill_intrigue_icon!。另一个技能组合的恢复没有泛化到此条，说明结构收益不稳定；技能译名是否使用法术/谋略仍需项目规则。',
        'EK2-71a53471e75b355248bf': 'DPO、batch1 DPO和DeepSeek同为毫无价值；SFT一文不值也符合worthless字面义。项目参考把words改为控诉、worthless改为毫无威胁，可能来自事件用途，未核实上下文前不能作为语义金标。约0.102分差不是确定错译率。',
        'EK2-aae3ead03e7f5a739499': '两组相同，较batch1 DPO恢复“外行人所说的克隆”解释。但仍缺[self_replication|E]链接；复制品人工制造这一要素也未明确。项目参考将结果变为我将会成为，和源文复制品结果主语不同，属于待项目复核疑点，不能直接改写或盲训。',
    },
}


def main():
    audit = read(REPORT/'independent-audit.json')
    assert audit['status'] == 'PASS' and item(REPORT/'summary.json') == audit['summary']
    sources = [item(REPORT/'summary.json'), item(REPORT/'independent-audit.json')]
    reviewed = 0
    for split, notes in NOTES.items():
        path = REPORT/f'{split}.case-candidates.json'
        candidates = read(path)
        assert set(notes) == {r['segment_id'] for r in candidates['rows']}
        rows = []
        for row in candidates['rows']:
            row = dict(row)
            row.update(assistant_review=notes[row['segment_id']], human_review='NOT_RUN')
            rows.append(row)
        save(REPORT/f'{split}.case-review.json', {
            'utc':utc(),'status':'ASSISTANT_REVIEW_COMPLETE_HUMAN_NOT_RUN',
            'source':item(path),'rows':rows,'selected':len(rows),'population':candidates['population'],
            'not_population_error_rate':True,'no_endpoint_reselection':True,'targets_rewritten':False,
        }, exclusive=True)
        reviewed += len(rows)
        sources.append(item(path))
    decomposition = []
    for split in NOTES:
        rows = read(REPORT/f'{split}.comparison.json')
        sources.append(item(REPORT/f'{split}.comparison.json'))
        for a,b in [('dpo','batch1_dpo'),('dpo','sft'),('sft','batch1_sft')]:
            total = sum(r['COMET'][a]-r['COMET'][b] for r in rows)
            ordered = sorted(rows,key=lambda r:r['COMET'][a]-r['COMET'][b])
            extremes = [{
                'segment_id':r['segment_id'],'item_COMET_delta':r['COMET'][a]-r['COMET'][b],
                'contribution_to_full_mean':(r['COMET'][a]-r['COMET'][b])/len(rows),
                'fraction_of_net_change':(r['COMET'][a]-r['COMET'][b])/total if total else None,
            } for r in ordered[:2]+ordered[-2:]]
            decomposition.append({'split':split,'contrast':a+'-minus-'+b,'population':len(rows),
                'full_mean_delta':total/len(rows),'changed_outputs':sum(r['translations'][a]!=r['translations'][b] for r in rows),
                'two_lowest_and_highest':extremes,'all_records_retained':True,
                'fraction_not_accuracy_and_can_exceed_one':True})
    save(REPORT/'descriptive-change-contributions.json',{'sources':sources,'contrasts':decomposition,
        'no_population_metrics_redefined':True},exclusive=True)
    save(REPORT/'review-conclusion.json',{
        'utc':utc(),'status':'ASSISTANT_REVIEW_COMPLETE_HUMAN_NOT_RUN','assistant_examples_reviewed':reviewed,
        'preselected_examples_enriched':True,'human_gold':False,'population_error_rate_estimated':False,
        'candidate_selected':None,'sources':sources,'training_targets_modified':False,'challenge_opened':False,
        'next_direction':'PROPOSAL_ONLY: training-pool structural and information retention, no more blind epochs',
    },exclusive=True)
    figures = read(REPORT/'figure-source.json')
    for entry in figures['sources']+figures['figures']:
        assert item(Path(entry['path'])) == entry
    figures.update(visual_review='PASS',actual_viewed_pngs=[x['path'] for x in figures['figures'] if x['path'].endswith('.png')],
        reviewed_utc=utc(),review_notes='Three PNGs viewed: readable labels, correct scores/intervals/nodes, different axis scales and cumulative peak clearly identified.')
    save(REPORT/'figure-source.json',figures)
    print({'assistant_examples_reviewed':reviewed,'human_review':'NOT_RUN','scientific_figures_source_and_visual_check':'PASS'})


if __name__ == '__main__':
    main()
