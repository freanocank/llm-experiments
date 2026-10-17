"""Create a workbook payload only after full scientific and semantic review."""
from collections import Counter
from ul_context_refresh_support_20261009 import *

KEY = 'ul_context_refresh61_dpo'
DIAG = ROOT/'reports/ul-context-refresh-greedy-diagnostic-20261009'
NAMES = ['上下文刷新结果', '上下文刷新训练', '上下文刷新开发逐条', '上下文刷新回归逐条', '上下文刷新诊断', '上下文刷新案例', '上下文刷新训练数据', 'UL上下文对照']

def main():
    assert read(REPORT/'independent-audit.json')['status'] == 'PASS'
    assert read(REPORT/'raw-token-readback.json')['status'] == 'PASS'
    assert read(DIAG/'independent-token-audit.json')['status'] == 'PASS'
    cfg, summary = read(PROTOCOL), read(REPORT/'summary.json')
    cases, notes = read(REPORT/'selected-cases.json')['rows'], read(REPORT/'case-review.json')['rows']
    decision = read(REPORT/'decision-after-review.json')
    assert len(cases) == len(notes) >= 61
    assert all(r['full_source_reference_and_three_systems_actually_read'] for r in notes)
    sheets = [{'name':n,'values':[],'formulas':[],'tables':[],'manual':[]} for n in NAMES]
    def put(i,a,v): sheets[i]['values'].append({'range':a,'values':v})
    def form(i,a,v): sheets[i]['formulas'].append({'range':a,'formulas':v})
    def title(i,a,b): put(i,'A1',[[a]]); put(i,'A2',[[b]])
    title(0,'同61对：两处真实UL上下文刷新','同原G750、61对DPO和88顺序。alpha0.1不变，仅两条独立UL条件全文刷新。44更新固定末点。')
    keys = ['G_parent','batch2_dpo','deployment61_dpo','span_anchor61_dpo','error_token_ul61_dpo',KEY]
    labels = ['冻结G750','旧44对DPO','普通61对DPO','局部正向61对','原上下文UL','两处刷新UL']
    for split,start in [('dev200',4),('regression300',18)]:
        d = summary['splits'][split]
        put(0,f'A{start}:H{start}',[[('开发200条' if split=='dev200' else '已暴露回归300条'),'COMET','BLEU','chrF','长度截止','空输出','结构待审','变量重复']])
        put(0,f'A{start+1}:H{start+6}',[[label,*[d['metrics'][m][key] for m in ['COMET','BLEU','chrF']],*[d['diagnostics'][key][m] for m in ['caps','empty','syntax_review_candidates','large_dynamic_repetition']]] for key,label in zip(keys,labels)])
        put(0,f'A{start+7}:H{start+7}',[['DeepSeek十轮均值',*[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']],None,None,None,None]])
    put(0,'A26',[['空白不等于0：G750历史回归COMET因全文超容量未得整组分数；历史长度截止缺记录也保留空白。']])
    assert len(decision['workbook_headlines']) == 3 and len(decision['workbook_notes']) == 12
    for row,text in zip([30,31,32],decision['workbook_headlines']): put(0,f'A{row}',[[text]])
    for row,text in enumerate(decision['workbook_notes'],62): put(0,f'A{row}',[[text]])
    put(0,'A34:F34',[['范围','比较','指标','差值','95%下限','95%上限']])
    intervals=[]
    for split in ['dev200','regression300']:
        for control,label in [('error_token_ul61_dpo','刷新减原UL'),('deployment61_dpo','刷新UL减普通61'),('G_parent','刷新UL减G750'),('DeepSeek10','刷新UL减DeepSeek')]:
            for metric in ['COMET','BLEU','chrF']:
                # The registered summary may not include every secondary pair.
                pair=summary['splits'][split]['comparisons'][metric]['pairs'].get(KEY+'_minus_'+control)
                assert pair is not None, (split,metric,control)
                intervals.append([('开发' if split=='dev200' else '暴露回归'),label,metric,pair['delta'],*(pair['ci95'] or [None,None])])
    put(0,'A35:F58',intervals)
    oldrun,newrun=ROOT/read(PREREG)['primary_control']['run'],ROOT/cfg['arms']['dpo']['run']
    old,new=read_jsonl(oldrun/'logs/train_steps.jsonl'),read_jsonl(newrun/'logs/train_steps.jsonl')
    assert len(old)==len(new)==44
    title(1,'原上下文UL与两处刷新UL的训练轨迹','两组DPO分量与新组总损失分列。原始61对和88顺序保持，前8步精确复现；参考loss不是生成质量。')
    put(1,'A4:W4',[['更新步','新UL原译token','原UL DPO分量','新UL DPO分量','原UL梯度范数','新UL梯度范数','原UL更新秒','新UL更新秒','原UL峰值GB','新UL峰值GB','原UL原译token','新UL原译token','原UL9步均值','新UL9步均值','原UL累计秒','新UL累计秒','原UL累计原译token','新UL累计原译token','验证节点','原UL验证loss','新UL验证loss','新UL负例token','原UL负例token']])
    put(1,'A5:L48',[[a['step'],b['chosen_tokens'],a['dpo_loss'],b['dpo_loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb'],a['chosen_tokens'],b['chosen_tokens']] for a,b in zip(old,new)])
    put(1,'V5:W48',[[b['optimized_rejected_tokens'],a['optimized_rejected_tokens']] for a,b in zip(old,new)])
    for i in range(44):
        row=i+5;lo=max(5,row-8)
        form(1,f'M{row}:R{row}',[[f'=AVERAGE(C{lo}:C{row})',f'=AVERAGE(D{lo}:D{row})',f'=SUM(G5:G{row})',f'=SUM(H5:H{row})',f'=SUM(K5:K{row})',f'=SUM(L5:L{row})']])
        form(1,f'AI{row}:AJ{row}',[[f'=I{row}*1000000000/1073741824',f'=J{row}*1000000000/1073741824']])
        form(1,f'AN{row}',[[f'=AM{row}*0.1']])
    put(1,'AI4:AN4',[['原UL峰值 GiB','新UL峰值 GiB','UL总损失','本步局部token','UL批均值','alpha0.1贡献']])
    put(1,'AK5:AM48',[[b['loss'],b['focus_tokens'],b['error_unlikelihood_average_over_batch']] for b in new])
    active=[b for b in new if b['focus_tokens']]
    put(1,'AO4:AP4',[['有UL项的更新步','UL批均值']]);put(1,f'AO5:AP{4+len(active)}',[[b['step'],b['error_unlikelihood_average_over_batch']] for b in active])
    put(1,'S5:U7',[[f'{n}步',read(oldrun/f'outputs/valid_step_{n:04}.json')['loss'],read(newrun/f'outputs/valid_step_{n:04}.json')['loss']] for n in [0,22,44]])
    for si,split,n,table in [(2,'dev200',200,'ULRefresh61Dev'),(3,'regression300',300,'ULRefresh61Reg')]:
        rs=read(REPORT/f'{split}.comparison.json');assert len(rs)==n
        title(si,('上下文刷新开发逐条' if si==2 else '上下文刷新暴露回归逐条'),'L列选偏好，M列写评价；完整原文、项目参考及五系统输出保留。')
        put(si,'A4:R4',[['序号','英文原文','项目参考','G750','原上下文UL','两处刷新UL','旧44DPO','DeepSeek第1轮','原UL COMET','新UL COMET','新减原UL','我的偏好','我的评价','DeepSeek COMET','条目ID','分组ID','模块','结构待审系统']])
        ks=['G_parent','error_token_ul61_dpo',KEY,'batch2_dpo','DS_01']
        put(si,f'A5:R{n+4}',[[i,r['source'],r['reference'],*[r['translations'][k] for k in ks],r['COMET']['error_token_ul61_dpo'],r['COMET'][KEY],None,None,None,r['COMET']['DS_01'],r['segment_id'],r['group_id'],r['module'],', '.join(k for k in ks if r['checks'][k]['syntax_review_flags'])] for i,r in enumerate(rs,1)])
        form(si,f'K5:K{n+4}',[[f'=J{i}-I{i}'] for i in range(5,n+5)])
        sheets[si]['tables']=[{'name':table,'range':f'A4:R{n+4}'}]
        sheets[si]['manual']=[{'range':f'L5:M{n+4}','validation':f'L5:L{n+4}','labels':['G750','原UL','刷新UL','旧44DPO','DeepSeek','并列','均需修改']}]
    mine=ROOT/'reports/deployment-error-mining-round2-20261008'
    previous=ROOT/'reports/deployment-round2-greedy-diagnostic-v2-20261008'
    span=ROOT/'reports/error-token-ul-greedy-diagnostic-v9-20261009'
    lookup={x['row']['segment_id']:x['row'] for x in read(mine/'source-candidates.json')}
    sr={x['segment_id']:x for x in read(mine/'source-review.json')['rows']}
    prior={(x['segment_id'],x['arm']):x for x in read_jsonl(mine/'generated-candidates.jsonl')}
    uniform={x['segment_id']:x for x in read_jsonl(previous/'generated-candidates.jsonl')}
    span_out={x['segment_id']:x for x in read_jsonl(span/'generated-candidates.jsonl')}
    outs=read_jsonl(DIAG/'generated-candidates.jsonl');dn=read(DIAG/'review.json')['rows']
    assert len(outs)==len(dn)==27 and all(r['full_source_reference_and_current_plus_three_controls_actually_read'] for r in dn)
    title(4,'同27训练侧greedy诊断',decision['training_side_headline']+' Q/R供人工评价。')
    put(4,'A4:S4',[['序号','英文原文','项目原译','原G750','旧44DPO','普通61DPO','两处刷新UL','新8训练对','特定错误判断','原文依据及残余问题','条目ID','分组ID','曾参与6928SFT','普通停止','UL停止','原译准入依据','我的判断','我的评价','原上下文UL']])
    dm=[]
    for i,(a,note) in enumerate(zip(outs,dn),1):
        sid=a['segment_id'];assert sid==note['segment_id'];s=lookup[sid]
        dm.append([i,s['source'],s['target'],prior[(sid,'G_parent')]['raw_text'],prior[(sid,'batch2_dpo')]['raw_text'],uniform[sid]['raw_text'],a['raw_text'],'是' if note['selected'] else '否',note.get('target_error_status','非目标8条；见观察'),note['assistant_review'],sid,a['group_id'],sr[sid]['already_in_6928_SFT'],uniform[sid]['stop_reason'],a['stop_reason'],sr[sid]['reason_zh'],None,None,span_out[sid]['raw_text']])
    put(4,'A5:S31',dm);sheets[4]['tables']=[{'name':'ULRefresh61Diagnostics','range':'A4:S31'}]
    sheets[4]['manual']=[{'range':'Q5:R31','validation':'Q5:Q31','labels':['判断成立','需要游戏上下文','助手判断有误','均需修改']}]
    nc=len(cases)
    title(5,f'{nc}条全文案例与助手观察','固定61例加新极端和结构疑点。完整原文/参考/普通61/原UL/刷新UL已读，J/K人工评价。')
    put(5,'A4:P4',[['序号','英文原文','项目参考','G750','原上下文UL','两处刷新UL','DeepSeek第1轮','观察类型','助手原文依据','我的偏好','我的评价','范围','抽样原因','条目ID','刷新减原UL COMET','普通61DPO']])
    put(5,f'A5:P{nc+4}',[[i,r['source'],r['reference'],*[r['translations'][k] for k in ['G_parent','error_token_ul61_dpo',KEY,'DS_01']],'原文对照观察',note['assistant_review'],None,None,r['split'],r['selection_reason'],r['segment_id'],r['COMET'][KEY]-r['COMET']['error_token_ul61_dpo'],r['translations']['deployment61_dpo']] for i,(r,note) in enumerate(zip(cases,notes),1)])
    assert all(r['segment_id']==n['segment_id'] for r,n in zip(cases,notes))
    sheets[5]['tables']=[{'name':'ULRefresh61Cases','range':f'A4:P{nc+4}'}]
    sheets[5]['manual']=[{'range':f'J5:K{nc+4}','validation':f'J5:J{nc+4}','labels':['普通61','原UL','刷新UL','DeepSeek','并列','均需修改']}]
    pairs=read(PACKAGE/'preference-pairs.json');oc=Counter(x['segment_id'] for step in old for x in step['samples']);cc=Counter(x['segment_id'] for step in new for x in step['samples'])
    mask_path=Path(read(PREREG)['focus_masks']['path']);masks={x['segment_id']:x for x in read(mask_path)['rows']}
    title(6,'同61对实际训练数据与真实错词掩码','原译、DPO负例、88顺序与曝光不变。两处独立UL全文见UL上下文对照页，L/M人工评价。')
    put(6,'A4:Q4',[['序号','英文原文','项目原译','真实错误负例','偏好证据','来源批次','原UL接触次','新UL接触次','条目ID','分组ID','最长完整序列token','我的判断','我的评价','UL条件回答内token索引（见上下文页）','实际受抑制词元文本','错词token数','alpha']])
    dataset=[]
    for i,p in enumerate(pairs,1):
        evidence=p.get('review',{}).get('reason_zh') or p.get('review_reason') or p.get('selection_reason') or '详见原冻结偏好证据；全文和身份不改'
        m=masks[p['segment_id']]
        dataset.append([i,p['source'],p['project_target'],p['rejected_candidate'],evidence,p['coverage_origin'],oc[p['segment_id']],cc[p['segment_id']],p['segment_id'],p['group_id'],max(len(p['chosen_tokens']),len(p['rejected_tokens'])),None,None,','.join(map(str,m['mask'])),m.get('actual_overlapping_text',''),len(m['mask']),.1 if m['mask'] else 0])
    put(6,'A5:Q65',dataset);sheets[6]['tables']=[{'name':'ULRefresh61TrainingPairs','range':'A4:Q65'}]
    sheets[6]['manual']=[{'range':'L5:M65','validation':'L5:L65','labels':['偏好成立','需上下文','原译需核对','负例判断需核对']}]
    contexts=read(cfg['auxiliary_contexts']['path'])['rows']
    title(7,'四处UL条件全文与掩码对照','两处刷新使用已存真实greedy。DPO负例不变。P/Q供人工评价。条件全文也改变后缀和长度，非纯前缀因果。')
    put(7,'A4:R4',[['序号','英文原文','项目原译','原UL完整条件译文','本轮UL完整条件译文','是否刷新','错误核心','原回答内词元索引','本轮回答内词元索引','不可拆完整词元','目标token ID','原完整序列token','新完整序列token','条目ID','分组ID','我的判断','我的评价','上下文来源']])
    put(7,'A5:R8',[[i,c['source'],c['project_target'],c['original_DPO_negative'],c['conditioning_text'],'是' if c['refreshed'] else '否',c['core_text'],','.join(map(str,c['original_mask'])),','.join(map(str,c['mask'])),c['covered_text'],','.join(map(str,c['target_token_ids'])),len(c['original_DPO_tokens']),len(c['conditioning_tokens']),c['segment_id'],c['group_id'],None,None,c['conditioning_provenance']] for i,c in enumerate(contexts,1)])
    sheets[7]['tables']=[{'name':'ULRefresh61Contexts','range':'A4:R8'}]
    sheets[7]['manual']=[{'range':'P5:Q8','validation':'P5:P8','labels':['上下文对应成立','错误判断需核对','需游戏上下文']}]
    assert sum(x['focus_tokens'] for x in new)==7 and oc==cc
    sources=[PREREG,PROTOCOL,mask_path,REPORT/'summary.json',REPORT/'independent-audit.json',REPORT/'raw-token-readback.json',REPORT/'selected-cases.json',REPORT/'case-review.json',REPORT/'decision-after-review.json',PACKAGE/'preference-pairs.json',Path(cfg['training_order']['path']),mine/'source-candidates.json',mine/'source-review.json',mine/'generated-candidates.jsonl',previous/'generated-candidates.jsonl',span/'generated-candidates.jsonl',ROOT/'reports/error-token-ul-v9-queue-20261009/numerical-history.json',ROOT/'reports/error-token-ul-v9-queue-20261009/numerical-diagnostic-independent-readback.json',Path(cfg['auxiliary_contexts']['path']),QUEUE/'implementation-cpu-audit.json',newrun/'outputs/first-eight-update-parity.json',newrun/'outputs/result.json']
    sources += [REPORT/f'{split}.comparison.json' for split in ['dev200','regression300']]
    sources += [DIAG/f for f in ['review.json','generated-candidates.jsonl','independent-token-audit.json']]
    for run in [oldrun,newrun]: sources += [run/'logs/train_steps.jsonl']+[run/f'outputs/valid_step_{n:04}.json' for n in [0,22,44]]
    manual=1000+54+2*nc+122+8
    save(QUEUE/'archive-data.json',{'utc':utc(),'sheets':sheets,'sources':[item(p) for p in sources],'new_manual_cells':manual,'counts':{'dev':200,'regression':300,'cases':nc,'diagnostic':27,'pairs':61,'focus_update_groups':len(active),'UL_contexts':4},'human_gold':False},exclusive=True)
    print({'status':'ARCHIVE_PAYLOAD_PREPARED_NOT_COMMITTED','sheets':8,'manual':manual})

if __name__=='__main__': main()
