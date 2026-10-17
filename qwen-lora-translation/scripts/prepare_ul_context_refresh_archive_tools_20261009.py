"""Prepare this trial's archive payload/builder/auditor without opening Excel."""
import ast
import json
from pathlib import Path
from ul_context_refresh_support_20261009 import *

NAMES=['上下文刷新结果','上下文刷新训练','上下文刷新开发逐条','上下文刷新回归逐条','上下文刷新诊断','上下文刷新案例','上下文刷新训练数据','UL上下文对照']

def replace(text,a,b):
    assert a in text,a
    return text.replace(a,b)

def main():
    check_frozen()
    oldq=ROOT/'reports/error-token-ul-v9-queue-20261009'
    source=ROOT/'scripts/prepare_error_token_ul_archive_v9_20261009.py'
    target=ROOT/'scripts/prepare_ul_context_refresh_archive_20261009.py'
    assert not target.exists()
    text=source.read_text()
    changes=[
        ('error_token_ul_support_v9_20261009','ul_context_refresh_support_20261009'),
        ("KEY = 'error_token_ul61_dpo'","KEY = 'ul_context_refresh61_dpo'"),
        ('error-token-ul-greedy-diagnostic-v9-20261009','ul-context-refresh-greedy-diagnostic-20261009'),
        ("NAMES = ['错词抑制结果','错词抑制训练','错词抑制开发逐条','错词抑制回归逐条','错词抑制诊断','错词抑制案例','错词抑制训练数据']",'NAMES = '+repr(NAMES)),
        ('len(notes) >= 57','len(notes) >= 61'),
        ("同61对：四处真实错词抑制 alpha 0.1","同61对：两处真实UL上下文刷新"),
        ('同原G750、普通61完整字典与88顺序；仅四处明确错误增加UL项，44更新固定末点。','同原G750、61对DPO和88顺序。alpha0.1不变，仅两条独立UL条件全文刷新。44更新固定末点。'),
        ("['G_parent','batch2_dpo','deployment53_dpo','deployment61_dpo','span_anchor61_dpo',KEY]","['G_parent','batch2_dpo','deployment61_dpo','span_anchor61_dpo','error_token_ul61_dpo',KEY]"),
        ("['冻结G750','旧44对DPO','原53对DPO','普通61对DPO','局部正向61对','错词抑制61对']","['冻结G750','旧44对DPO','普通61对DPO','局部正向61对','原上下文UL','两处刷新UL']"),
        ("[('deployment61_dpo','UL减普通61'),('span_anchor61_dpo','UL减局部正向61'),('G_parent','UL减G750'),('DeepSeek10','UL减DeepSeek')]","[('error_token_ul61_dpo','刷新减原UL'),('deployment61_dpo','刷新UL减普通61'),('G_parent','刷新UL减G750'),('DeepSeek10','刷新UL减DeepSeek')]"),
        ("ROOT/cfg['paired_control']['run']","ROOT/read(PREREG)['primary_control']['run']"),
        ('普通61与错词抑制61的训练轨迹','原上下文UL与两处刷新UL的训练轨迹'),
        ('DPO分量与总损失分列；局部UL只作用五次条目曝光。参考loss不是生成质量。','两组DPO分量与新组总损失分列。原始61对和88顺序保持，前8步精确复现；参考loss不是生成质量。'),
        ("a['loss'],b['dpo_loss']","a['dpo_loss'],b['dpo_loss']"),
        ("['更新步','UL原译token','普通DPO损失','UL中DPO分量','普通梯度范数','UL梯度范数','普通更新秒','UL更新秒','普通峰值GB','UL峰值GB','普通原译token','UL原译token','普通9步均值','UL的9步均值','普通累计秒','UL累计秒','普通累计原译token','UL累计原译token','验证节点','普通验证loss','UL验证loss','UL负例token','普通负例token']", "['更新步','新UL原译token','原UL DPO分量','新UL DPO分量','原UL梯度范数','新UL梯度范数','原UL更新秒','新UL更新秒','原UL峰值GB','新UL峰值GB','原UL原译token','新UL原译token','原UL9步均值','新UL9步均值','原UL累计秒','新UL累计秒','原UL累计原译token','新UL累计原译token','验证节点','原UL验证loss','新UL验证loss','新UL负例token','原UL负例token']"),
        ("['普通峰值 GiB','UL峰值 GiB'","['原UL峰值 GiB','新UL峰值 GiB'"),
        ('ErrorUL61','ULRefresh61'),
        ('错词抑制开发逐条','上下文刷新开发逐条'),
        ('错词抑制暴露回归逐条','上下文刷新暴露回归逐条'),
        ("'普通61DPO','错词抑制61DPO','旧44DPO'","'原上下文UL','两处刷新UL','旧44DPO'"),
        ("'普通COMET','UL COMET','UL减普通'","'原UL COMET','新UL COMET','新减原UL'"),
        ("ks=['G_parent','deployment61_dpo',KEY,'batch2_dpo','DS_01']","ks=['G_parent','error_token_ul61_dpo',KEY,'batch2_dpo','DS_01']"),
        ("r['COMET']['deployment61_dpo']","r['COMET']['error_token_ul61_dpo']"),
        ("['G750','普通61','错词抑制61','旧44DPO','DeepSeek','并列','均需修改']","['G750','原UL','刷新UL','旧44DPO','DeepSeek','并列','均需修改']"),
        ("span=ROOT/'reports/error-span-anchor-greedy-diagnostic-20261009'","span=ROOT/'reports/error-token-ul-greedy-diagnostic-v9-20261009'"),
        ('full_source_reference_and_current_plus_two61_actually_read','full_source_reference_and_current_plus_three_controls_actually_read'),
        ("'普通61DPO','错词抑制61DPO','新8训练对'","'普通61DPO','两处刷新UL','新8训练对'"),
        ("'局部正向61DPO']","'原上下文UL']"),
        ('固定57例加新极端和结构疑点。完整原文/参考/普通61/局部正向61/错词UL已读，J/K人工评价。','固定61例加新极端和结构疑点。完整原文/参考/普通61/原UL/刷新UL已读，J/K人工评价。'),
        ("'普通61DPO','错词抑制61DPO','DeepSeek第1轮'","'原上下文UL','两处刷新UL','DeepSeek第1轮'"),
        ("'UL减普通COMET','原上下文UL'","'刷新减原UL COMET','普通61DPO'"),
        ("['G_parent','deployment61_dpo',KEY,'DS_01']","['G_parent','error_token_ul61_dpo',KEY,'DS_01']"),
        ("r['translations']['span_anchor61_dpo']","r['translations']['deployment61_dpo']"),
        ("['普通61','错词抑制61','局部正向61','DeepSeek','并列','均需修改']","['普通61','原UL','刷新UL','DeepSeek','并列','均需修改']"),
        ('原译、负例、88顺序与曝光不变；仅四处真实错误增加alpha0.1 UL，L/M人工评价。','原译、DPO负例、88顺序与曝光不变。两处独立UL全文见UL上下文对照页，L/M人工评价。'),
        ("'普通接触次','UL接触次'","'原UL接触次','新UL接触次'"),
        ("'负例回答内token索引'","'UL条件回答内token索引（见上下文页）'"),
        ("QUEUE/'numerical-history.json',QUEUE/'numerical-diagnostic-independent-readback.json'","ROOT/'reports/error-token-ul-v9-queue-20261009/numerical-history.json',ROOT/'reports/error-token-ul-v9-queue-20261009/numerical-diagnostic-independent-readback.json',Path(cfg['auxiliary_contexts']['path']),QUEUE/'implementation-cpu-audit.json',newrun/'outputs/first-eight-update-parity.json'"),
        ('manual=1000+54+2*nc+122','manual=1000+54+2*nc+122+8'),
        ("'focus_update_groups':len(active)","'focus_update_groups':len(active),'UL_contexts':4"),
        ("'sheets':7,'manual':manual","'sheets':8,'manual':manual"),
    ]
    for a,b in changes:text=replace(text,a,b)
    extra="""    contexts=read(cfg['auxiliary_contexts']['path'])['rows']
    title(7,'四处UL条件全文与掩码对照','两处刷新使用已存真实greedy。DPO负例不变。P/Q供人工评价。条件全文也改变后缀和长度，非纯前缀因果。')
    put(7,'A4:R4',[['序号','英文原文','项目原译','原UL完整条件译文','本轮UL完整条件译文','是否刷新','错误核心','原回答内词元索引','本轮回答内词元索引','不可拆完整词元','目标token ID','原完整序列token','新完整序列token','条目ID','分组ID','我的判断','我的评价','上下文来源']])
    put(7,'A5:R8',[[i,c['source'],c['project_target'],c['original_DPO_negative'],c['conditioning_text'],'是' if c['refreshed'] else '否',c['core_text'],','.join(map(str,c['original_mask'])),','.join(map(str,c['mask'])),c['covered_text'],','.join(map(str,c['target_token_ids'])),len(c['original_DPO_tokens']),len(c['conditioning_tokens']),c['segment_id'],c['group_id'],None,None,c['conditioning_provenance']] for i,c in enumerate(contexts,1)])
    sheets[7]['tables']=[{'name':'ULRefresh61Contexts','range':'A4:R8'}]
    sheets[7]['manual']=[{'range':'P5:Q8','validation':'P5:P8','labels':['上下文对应成立','错误判断需核对','需游戏上下文']}]
"""
    text=replace(text,"    assert sum(x['focus_tokens'] for x in new)==7 and oc==cc",extra+"    assert sum(x['focus_tokens'] for x in new)==7 and oc==cc")
    ast.parse(text);target.write_text(text)
    builder=(oldq/'workbook.mjs').read_text()
    for a,b in [('error-token-ul-v9','ul-context-refresh'),('错词抑制','上下文刷新')]:builder=replace(builder,a,b)
    builder=replace(builder,'const names=["上下文刷新结果","上下文刷新训练","上下文刷新开发逐条","上下文刷新回归逐条","上下文刷新诊断","上下文刷新案例","上下文刷新训练数据"];','const names='+json.dumps(NAMES,ensure_ascii=False)+';')
    builder=replace(builder,"'局部约束结果','A1:H10'","'错误前缀核查','A1:K10'")
    builder=replace(builder,"'局部约束回归逐条','L4:R6'","'错误前缀案例','J4:K6'")
    builder=replace(builder,'data.new_manual_cells!==1298','data.new_manual_cells!==1184+2*data.counts.cases')
    builder=replace(builder,"['R','R','S','P','Q'][i-2],count=[200,300,27,data.counts.cases,61][i-2]","['R','R','S','P','Q','R'][i-2],count=[200,300,27,data.counts.cases,61,4][i-2]")
    builder=replace(builder,"if(i===7){sh.getRange('D:D').format.columnWidth=24;sh.getRange('E:E').format.columnWidth=50;sh.getRange('F:I').format.columnWidth=25;sh.getRange('J:J').format.columnWidth=24;sh.getRange('K:K').format.columnWidth=44;}","if(i===7){sh.getRange('B:E').format.columnWidth=50;sh.getRange('F:M').format.columnWidth=24;sh.getRange('N:O').format.columnWidth=32;sh.getRange('P:P').format.columnWidth=26;sh.getRange('Q:R').format.columnWidth=44;}")
    builder=replace(builder,"[names[6],'N48:Q49','actual-focus-span.png']","[names[6],'N48:Q49','actual-focus-span.png'],[names[7],'B4:E6','contexts-fulltext.png'],[names[7],'F4:M8','contexts-masks.png'],[names[7],'P4:R8','contexts-manual.png']")
    builder=replace(builder,'sheets:before.sheets.length+7','sheets:before.sheets.length+8')
    builder=replace(builder,'new_manual_cells:1298','new_manual_cells:data.new_manual_cells')
    builder=replace(builder,'// The seven new tabs','// The eight new tabs')
    (QUEUE/'workbook.mjs').write_text(builder)
    audit=(oldq/'verify_workbook.py').read_text()
    for a,b in [('error-token-ul-v9','ul-context-refresh'),('error_token_ul_execution_v9_20261009','ul_context_refresh_execution_20261009'),('错词抑制','上下文刷新'),('ErrorUL61','ULRefresh61')]:audit=replace(audit,a,b)
    audit=replace(audit,"('E','deployment61_dpo'),('F','error_token_ul61_dpo')","('E','error_token_ul61_dpo'),('F','ul_context_refresh61_dpo')")
    audit=replace(audit,"r['COMET']['error_token_ul61_dpo']","r['COMET']['ul_context_refresh61_dpo']")
    audit=replace(audit,"r['COMET']['deployment61_dpo']","r['COMET']['error_token_ul61_dpo']")
    audit=replace(audit,"ROOT/cfg['paired_control']['run']","ROOT/read(ROOT/'configs/ul_context_refresh_20261009.json')['primary_control']['run']")
    audit=replace(audit,"a['loss'],b['dpo_loss']","a['dpo_loss'],b['dpo_loss']")
    audit=replace(audit,"('M',logs['dpo'],'loss',False)","('M',logs['dpo'],'dpo_loss',False)")
    audit=replace(audit,'==1624','==1626').replace("'1624 ","'1626 ")
    audit=replace(audit,'==1629','==1631').replace("'1629 ","'1631 ")
    audit=replace(audit,'error-token-ul-greedy-diagnostic-v9-20261009','ul-context-refresh-greedy-diagnostic-20261009')
    audit=replace(audit,"r['translations']['error_token_ul61_dpo']","r['translations']['ul_context_refresh61_dpo']")
    audit=replace(audit,'reports/error-token-ul-v2-queue-20261009/focus-mask.json','reports/ul-context-refresh-queue-20261009/focus-mask.json')
    audit=replace(audit,'reports/error-span-anchor-greedy-diagnostic-20261009/generated-candidates.jsonl','reports/error-token-ul-greedy-diagnostic-v9-20261009/generated-candidates.jsonl')
    audit=replace(audit,"r['translations']['span_anchor61_dpo']","r['translations']['deployment61_dpo']")
    marker='    # All preexisting worksheet/drawing bytes'
    extra_audit="""    contexts=read(ROOT/cfg['auxiliary_contexts']['path'])['rows']
    check(len(contexts)==4 and sum(c['refreshed'] for c in contexts)==2,'Exactly2 UL context replacements')
    for row,c in enumerate(contexts,5):
        for col,key in [('B','source'),('C','project_target'),('D','original_DPO_negative'),('E','conditioning_text'),('G','core_text'),('J','covered_text'),('N','segment_id'),('O','group_id')]:value('UL上下文对照',col+str(row),c[key])
        value('UL上下文对照','F'+str(row),'是' if c['refreshed'] else '否')
        value('UL上下文对照','H'+str(row),','.join(map(str,c['original_mask'])))
        value('UL上下文对照','I'+str(row),','.join(map(str,c['mask'])))
        value('UL上下文对照','K'+str(row),','.join(map(str,c['target_token_ids'])))
        value('UL上下文对照','L'+str(row),len(c['original_DPO_tokens']));value('UL上下文对照','M'+str(row),len(c['conditioning_tokens']))
        value('UL上下文对照','P'+str(row),None);value('UL上下文对照','Q'+str(row),None)
    check(new.tables['ULRefresh61Contexts'].attrib['ref']=='A4:R8','Four complete UL conditioning contexts')
"""
    audit=replace(audit,marker,extra_audit+marker);ast.parse(audit);(QUEUE/'verify_workbook.py').write_text(audit)
    save(QUEUE/'archive-tools-prepared.json',{'utc':utc(),'status':'PREPARED_NOT_EXECUTED','files':[item(p) for p in [target,QUEUE/'workbook.mjs',QUEUE/'verify_workbook.py']], 'source_files':[item(source),item(oldq/'workbook.mjs'),item(oldq/'verify_workbook.py')], 'sheets':8,'charts':7,'GPU_running':True,'workbook_not_opened_or_modified':True},exclusive=True)
    print('ARCHIVE_TOOLS_PREPARED_NOT_EXECUTED')

if __name__=='__main__':main()
