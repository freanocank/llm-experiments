"""Prepare one staged authoring driver and read-only verifier for this batch."""
from pathlib import Path
import json
import py_compile

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/deployment-error-queue-20261008'
OLD = ROOT / 'reports/error-coverage-low-lr-queue-20261006'


def replace(text, old, new):
    assert old in text, f'Expected archive template section missing: {old[:100]}'
    return text.replace(old, new)


def main():
    assert json.loads((ROOT/'reports/deployment-error-dpo-20261008/independent-audit.json').read_text())['status'] == 'PASS'
    target = QUEUE/'workbook.mjs'
    assert not target.exists(), 'Patch the existing builder rather than duplicating it'
    text = (OLD/'workbook_v2.mjs').read_text()
    for old, new in [
        ('error-coverage-low-lr-staging', 'deployment-error-staging'),
        ('reports/error-coverage-low-lr-20261006', 'reports/deployment-error-dpo-20261008'),
        ('configs/error_coverage_low_lr_20261006.json', 'configs/deployment_error_dpo_20261008.json'),
        ('error-coverage-low-lr-', 'deployment-error-'),
        ('lower_lr58_dpo', 'deployment53_dpo'),
        ('低率难例', '部署难例'),
        ('LowLrCoverage', 'DeploymentCoverage'),
        ("await render('难例覆盖结果'", "await render('低率难例结果'"),
        ("await render('难例覆盖回归逐条'", "await render('低率难例回归逐条'"),
        ("'部署难例数据'];", "'部署难例数据','部署语料复核'];"),
        ("['冻结GRPO起点','旧44对DPO','旧batch2 SFT','58对LR1e-6','58对LR5e-7']", "['冻结G750','旧44对DPO','旧44对SFT','采样负例58对','部署负例53对']"),
        ('真实难例DPO的低学习率对照', '真实部署错误替换DPO'),
        ('同58对、原G750、顺序与44更新；只把学习率1e-6降到5e-7。', '44旧对加9部署错误，替换上一轮14采样对；同G750、LR1e-6和44更新。'),
        ('低学习率组', '部署53对组'),
        ('低率−LR1e-6', '53对−58对'),
        ('低率−旧SFT', '53对−旧44对'),
        ('低率−G750', '53对−G750'),
        ('低率−DeepSeek', '53对−DeepSeek'),
        ('deployment53_dpo_minus_batch2_sft', 'deployment53_dpo_minus_batch2_dpo'),
        ('同58对高低学习率训练轨迹', '采样58对与部署53对训练轨迹'),
        ('同数据/顺序/44更新；峰值含技术探针，计时不含启动和验证。', '两组数据、token和曝光频率不同；同44更新，峰值含技术探针。'),
        ('LR1e-6 DPO损失', '旧58对DPO损失'),
        ('LR5e-7 DPO损失', '新53对DPO损失'),
        ('LR1e-6梯度', '旧58对梯度'),
        ('LR5e-7梯度', '新53对梯度'),
        ('高率', '旧58对'),
        ('零基线GB，非模型', '零基线GiB，非模型'),
        ("a.peak_metal_gb,b.peak_metal_gb", "a.peak_metal_gb,b.peak_metal_gb"),
        ('累计Metal峰值 GB', '累计Metal峰值 GiB'),
        ("['A4:A48','J4:J48','W4:W48']", "['A4:A48','AJ4:AJ48','W4:W48']"),
        ('原SFT', '旧44对'),
        ('58对LR1e-6', '采样58对'),
        ('58对LR5e-7', '部署53对'),
        ('LR1e-6 COMET', '58对 COMET'),
        ('LR5e-7 COMET', '53对 COMET'),
        ('低率减旧58对', '53对减58对'),
        ("const order=['G_parent','batch2_sft'", "const order=['G_parent','batch2_dpo'"),
        ("values:['父模型','旧44对','LR1e-6','LR5e-7'", "values:['父模型','旧44对','58对','53对'"),
        ('58对真实偏好数据', '53对真实偏好数据'),
        ('原44对与新14对；原译与实际负例不改，助手判断可错。', '原44对与9部署负例；原译和实际输出不改，助手复核不是人工金标。'),
        ('pairs.length!==58', 'pairs.length!==53'),
        ('新增14对实际采样', '新增9对实际greedy'),
        ('A5:K62', 'A5:K57'),
        ('J5:K62', 'J5:K57'),
        ('J5:J62', 'J5:J57'),
        ('A4:K62', 'A4:K57'),
        ('sheets:before.sheets.length+5', 'sheets:before.sheets.length+6'),
        ('new_manual_cells:1116', 'new_manual_cells:1234'),
    ]:
        text = replace(text, old, new)
    start = text.index('const notes=')
    end = text.index('\nnotes.forEach', start)
    notes = [
        '原G750、全32层rank16、scale20、beta0.1、fresh Adam、LR1e-6；固定第44步。',
        '原44对逐字段保留，9个部署式实际错误替换原14采样对，合计53个不同词条、24组。',
        '44更新、88曝光。53条全见，前35条再见，旧44曝光73次、新9曝光15次。',
        'chosen7731/rejected7533 token，上一轮7557/7312。数量、token与重复频率均变化，不能作单因素因果归因。',
        '新9对至少5长文、3明确角色或条件错误。完整读64原文原译及60模型输出，30准入、34隔离。',
        '四单对、三平均梯度、重载重置及首步重放实际通过；平均两条未裁剪梯度后一次clip1。',
        '开发200与已暴露回归300多次探索。复用旧组和DeepSeek十轮缓存，不是新的独立确认。',
        '22步只诊断，44步固定末点。开发决定冻结后才生成本轮回归，不按回归重选。',
        '所有新500输出与COMET评分完整保留，正常EOS，无空译、长度截止或大规模动态重复。',
        '助手对原译、模型错误的判断不是人工金标；自动结构标记是待审线索，不能当错误率。',
        'Metal源列I/J保留十进制GB，AI/AJ通过公式换算GiB；累计峰值包括技术探针。',
        '逐条L/M、数据J/K、语料R/S为空白人工评价栏。原有114页、196图及全部评价保留。',
    ]
    text = text[:start] + 'const notes=' + json.dumps(notes, ensure_ascii=False) + ';' + text[end:]
    text = replace(text, "tr.freezePanes.freezeRows(4);", "tr.freezePanes.freezeRows(4);\ntr.getRange('AI4:AJ4').values=[['旧58对峰值 GiB','新53对峰值 GiB']];\nfor(let r=5;r<=48;r++)tr.getRange('AI'+r+':AJ'+r).formulas=[['=I'+r+'*1000000000/1073741824','=J'+r+'*1000000000/1073741824']];\ntr.getRange('AI5:AJ48').setNumberFormat('0.000');")
    text = replace(text, "c.series.items.forEach((s,i)=>s.fill=i===1?'#B4872A':'#2D5278');", "c.series.items.forEach((s,i)=>{const color=i===1?'#B4872A':'#2D5278';s.fill=color;if(c.type==='line')s.line={fill:color,style:'solid',width:2};});")
    text = replace(text, "sh.getRange('A4:R4').values=[['序号','英文原文','项目参考','父模型','原batch2 SFT'", "sh.getRange('A4:R4').values=[['序号','英文原文','项目参考','父模型','旧44对DPO'")
    text = replace(text, "await fs.writeFile(path.join(dir,'workbook-inspection.ndjson')", MINING + "\nwb.recalculate();\nawait fs.writeFile(path.join(dir,'workbook-inspection.ndjson')")
    text = replace(text, "[names[4],'B49:D51','new-pairs.png']", "[names[4],'B49:D51','new-pairs.png'],[names[5],'B4:E6','mining-texts.png'],[names[5],'F4:K6','mining-reasons.png'],[names[5],'Q4:U6','mining-review.png']")
    target.write_text(text)

    verifier = (OLD/'verify_workbook.py').read_text()
    for old,new in [('error-coverage-low-lr-staging','deployment-error-staging'),('reports/error-coverage-low-lr-20261006','reports/deployment-error-dpo-20261008'),('configs/error_coverage_low_lr_20261006.json','configs/deployment_error_dpo_20261008.json'),('lower_lr58_dpo','deployment53_dpo'),('低率难例','部署难例'),('LowLrCoverage','DeploymentCoverage'),('deployment53_dpo_minus_batch2_sft','deployment53_dpo_minus_batch2_dpo'),("order=['G_parent','batch2_sft'", "order=['G_parent','batch2_dpo'"),('父模型,原SFT,LR1e-6,LR5e-7','父模型,旧44对,58对,53对'),('新增14对实际采样','新增9对实际greedy'),('len(dataset)==58','len(dataset)==53'),('A4:K62','A4:K57'),('J5:J62','J5:J57'),('零基线GB，非模型','零基线GiB，非模型'),("'$J$5:$J$48", "'$AJ$5:$AJ$48"),('JW', 'AJ W'),("for c in cols])", "for c in cols.split() if len(cols)>2] )"),('new_manual_cells\': 1116','new_manual_cells\': 1234')]:
        if old in verifier:verifier=verifier.replace(old,new)
    # Replace the range expectation explicitly; AJ is a two-letter column.
    a=verifier.index('    expected_ranges=Counter(')
    b=verifier.index('\n    check(Counter(',a)
    verifier=verifier[:a]+"    expected_ranges=Counter([\"'部署难例训练'!$\"+c+'$'+str(lo)+':$'+c+'$'+str(hi) for cols,lo,hi in [(('M','N'),5,48),(('T','U'),5,7),(('E','F'),5,48),(('O','P'),5,48),(('Q','R'),5,48),(('AJ','W'),5,48)] for c in cols])"+verifier[b:]
    verifier=replace(verifier, "    # New chart caches", VERIFY_MINING+"\n    # New chart caches")
    verifier=replace(verifier, "value('部署难例训练','W4','零基线GiB，非模型')", "value('部署难例训练','W4','零基线GiB，非模型')\n    for index,(a,b) in enumerate(zip(logs['old'],logs['new']),5):\n        for col,raw,n in [('AI','I',a['peak_metal_gb']),('AJ','J',b['peak_metal_gb'])]:\n            formula('部署难例训练',col+str(index),f'{raw}{index}*1000000000/1073741824');value('部署难例训练',col+str(index),n*1e9/(1024**3))")
    (QUEUE/'verify_workbook.py').write_text(verifier)
    py_compile.compile(str(QUEUE/'verify_workbook.py'),doraise=True)
    link=QUEUE/'node_modules'
    if not link.exists():link.symlink_to('/home/researcher/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules',target_is_directory=True)
    print({'status':'ARCHIVE_DRIVERS_PREPARED_NOT_EXECUTED','new_sheets':6,'new_charts':6,'human_cells':1234})


MINING = r"""
const mining=path.join(root,'reports/deployment-error-mining-20261008');
const sources=await read(path.join(mining,'source-candidates.json'));
const sr=(await read(path.join(mining,'source-review.json'))).rows;
const pr=(await read(path.join(mining,'preference-review.json'))).rows;
const outputs=(await fs.readFile(path.join(mining,'generated-candidates.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);
if(sources.length!==64||sr.length!==64||pr.length!==60||outputs.length!==60)throw Error('Missing mining records');
const ms=sheets[5];title(ms,'64条语料与60条完整模型输出','30条准入，34条隔离；全部助手理由保留，R/S列供人工复核。');ms.getRange('A1:U1').merge();ms.getRange('A2:U2').merge();
ms.getRange('A4:U4').values=[['序号','英文原文','项目原译','G750完整输出','冻结44对DPO完整输出','原译复核决定','原译复核理由','G750输出判断','44对DPO输出判断','G750判断依据','44对DPO判断依据','选择为新偏好对','原文词数','曾参与6928条SFT','条目ID','分组ID','新偏好对源文依据','我的判断','我的评价','G750停止原因','44对DPO停止原因']];ms.getRange('A4:U4').format=header;
const mm=sources.map((s,i)=>{const id=s.row.segment_id,review=sr.find(x=>x.segment_id===id);if(!review)throw Error('Source identity');const oo=['G_parent','batch2_dpo'].map(arm=>outputs.find(x=>x.segment_id===id&&x.arm===arm)),rr=['G_parent','batch2_dpo'].map(arm=>pr.find(x=>x.segment_id===id&&x.arm===arm));const selected=rr.find(x=>x?.selected);return[i+1,s.row.source,s.row.target,oo[0]?.raw_text??null,oo[1]?.raw_text??null,review.decision,review.reason_zh,rr[0]?.decision??null,rr[1]?.decision??null,rr[0]?.reason_zh??null,rr[1]?.reason_zh??null,selected?'是':'否',review.source_words,review.already_in_6928_SFT,id,review.group_id,selected?.source_evidence??null,null,null,oo[0]?.stop_reason??null,oo[1]?.stop_reason??null];});
ms.getRange('A5:U68').values=mm.map(r=>r.map(literal));ms.getRange('A5:U68').format={...body,rowHeight:140};ms.getRange('A:A').format.columnWidth=7;ms.getRange('B:E').format.columnWidth=50;ms.getRange('F:F').format.columnWidth=25;ms.getRange('G:G').format.columnWidth=44;ms.getRange('H:I').format.columnWidth=32;ms.getRange('J:K').format.columnWidth=44;ms.getRange('L:N').format.columnWidth=20;ms.getRange('O:P').format.columnWidth=29;ms.getRange('Q:Q').format.columnWidth=44;ms.getRange('R:R').format.columnWidth=25;ms.getRange('S:S').format.columnWidth=44;ms.getRange('T:U').format.columnWidth=19;ms.getRange('R5:S68').format.fill='#FFF2CC';ms.getRange('R5:R68').dataValidation={rule:{type:'list',values:['保留','隔离','需要游戏上下文','译文存在实质错误']}};ms.tables.add('A4:U68',true,'DeploymentMiningReview');ms.freezePanes.freezeRows(4);mm.forEach((r,i)=>rowHeight(ms,i+5,r.slice(1,5).concat(r[6],r[9],r[10],r[16]),'U'));
"""

VERIFY_MINING = r"""
    mining=ROOT/'reports/deployment-error-mining-20261008'
    sources=read(mining/'source-candidates.json');sr=read(mining/'source-review.json')['rows'];pr=read(mining/'preference-review.json')['rows']
    outputs=[json.loads(x) for x in (mining/'generated-candidates.jsonl').read_text().splitlines()]
    check(len(sources)==64 and len(sr)==64 and len(pr)==60 and len(outputs)==60,'Missing mining records')
    for i,s in enumerate(sources,5):
        id=s['row']['segment_id'];review=next(x for x in sr if x['segment_id']==id)
        oo=[next((x for x in outputs if x['segment_id']==id and x['arm']==arm),None) for arm in ['G_parent','batch2_dpo']]
        rr=[next((x for x in pr if x['segment_id']==id and x['arm']==arm),None) for arm in ['G_parent','batch2_dpo']]
        selected=next((x for x in rr if x and x['selected']),None)
        expected=[i-4,s['row']['source'],s['row']['target'],*[x['raw_text'] if x else None for x in oo],review['decision'],review['reason_zh'],*[x['decision'] if x else None for x in rr],*[x['reason_zh'] if x else None for x in rr],'是' if selected else '否',review['source_words'],review['already_in_6928_SFT'],id,review['group_id'],selected['source_evidence'] if selected else None,None,None,*[x['stop_reason'] if x else None for x in oo]]
        for c,v in enumerate(expected,1):value('部署语料复核',column(c)+str(i),v)
    check(new.tables['DeploymentMiningReview'].attrib['ref']=='A4:U68','Mining table extent')
    dv=new.sheets['部署语料复核']['xml'].find('s:dataValidations/s:dataValidation',NS)
    check(dv is not None and dv.attrib['sqref']=='R5:R68','Mining human review range')
"""


if __name__ == '__main__':
    main()
