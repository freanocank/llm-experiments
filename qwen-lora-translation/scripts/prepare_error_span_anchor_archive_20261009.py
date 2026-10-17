"""Append payload for the completed, reviewed fixed-alpha span experiment."""
from collections import Counter
from error_span_anchor_support_20261009 import *

def main():
    assert read(REPORT/'raw-token-readback.json')['status']=='PASS'
    cfg, summary=read(PROTOCOL),read(REPORT/'summary.json')
    cases=read(REPORT/'selected-cases.json')['rows']
    review=read(REPORT/'case-review.json')['rows']
    assert len(cases)==len(review)==57
    assert all(r['full_source_reference_and_three_systems_actually_read'] for r in review)
    names=['局部约束结果','局部约束训练','局部约束开发逐条','局部约束回归逐条','局部约束诊断','局部约束案例','局部约束训练数据']
    sheets=[{'name':n,'values':[],'formulas':[],'tables':[],'manual':[]} for n in names]
    def put(i,a,v):sheets[i]['values'].append({'range':a,'values':v})
    def formula(i,a,v):sheets[i]['formulas'].append({'range':a,'formulas':v})
    def title(i,a,b):put(i,'A1',[[a]]);put(i,'A2',[[b]])
    title(0,'同61对：局部原译约束 alpha 0.1','同原G750、普通61完整字典与88顺序；新8固定语义片段增加小权重NLL，44更新。')
    keys=['G_parent','batch2_dpo','deployment53_dpo','deployment61_dpo','priority61_dpo','span_anchor61_dpo']
    labels=['冻结G750','旧44对DPO','原53对DPO','普通61对DPO','难例重复61对','局部约束61对']
    for split,start in [('dev200',4),('regression300',18)]:
        d=summary['splits'][split]
        put(0,f'A{start}:H{start}',[[('开发200条' if split=='dev200' else '已暴露回归300条'),'COMET','BLEU','chrF','长度截止','空输出','结构待审','变量重复']])
        put(0,f'A{start+1}:H{start+6}',[[label,*[d['metrics'][m][key] for m in ['COMET','BLEU','chrF']],*[d['diagnostics'][key][m] for m in ['caps','empty','syntax_review_candidates','large_dynamic_repetition']]] for key,label in zip(keys,labels)])
        put(0,f'A{start+7}:H{start+7}',[['DeepSeek十轮均值',*[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']],None,None,None,None]])
    put(0,'A30',[['既定开发门槛未过：COMET与BLEU均低G750；不晋级，不加alpha或轮数。']])
    put(0,'A31',[['比普通61开发COMET下降0.001095，描述区间全负；回归微升但三项区间均跨零。']])
    put(0,'A32',[['500新输出均EOS、无cap/空译/大规模动态重复。G750历史回归COMET空值保留。']])
    put(0,'A34:F34',[['范围','比较','指标','差值','95%下限','95%上限']])
    intervals=[]
    for split in ['dev200','regression300']:
        for control,label in [('deployment61_dpo','局部−普通61'),('priority61_dpo','局部−重复61'),('G_parent','局部−G750'),('DeepSeek10','局部−DeepSeek')]:
            for metric in ['COMET','BLEU','chrF']:
                x=summary['splits'][split]['comparisons'][metric]['pairs']['span_anchor61_dpo_minus_'+control]
                intervals.append([('开发' if split=='dev200' else '暴露回归'),label,metric,x['delta'],*(x['ci95'] or [None,None])])
    put(0,'A35:F58',intervals)
    notes=[
        '61对完整字典和88顺序与普通61完全相同；原53仅DPO，新8增加局部项。',
        'alpha0、独立局部CE、原始梯度平均、有限性、重载重置和首步重放实际PASS。',
        '原G750/freshAdam、LR1e-6、beta.1、32层rank16、scale20；先平均2梯度再clip1。',
        '44固定末点，22只诊断；原译7961/负例7788 token不变，额外计算并不相同。',
        '52唯一局部token；10次条目曝光共60局部监督token，全部8项固定。',
        '额外完整序列3377 token；实际模型输入3367，逐条移位少末端目标token。',
        '完整500与同27训练侧原始token、停止、来源哈希与评分链接独立读回PASS。',
        '57例完整原文/参考/普通61/重复61/局部61实际读完；助手观察不是人工金标。',
        '8目标：3项维持无该错误、5项未解决；相对普通61没有新增目标修复。',
        '新错译：They will serve变为为所欲为；印章工具、凡人范围和禁靠岸仍错。',
        '开发与300回归都反复探索；描述区间及已见难例不能证明独立稳定超过DeepSeek。',
        '保留旧148页228图与人工评价；L/M、诊断Q/R、案例J/K留空供人工标注。'
    ]
    for row,note in enumerate(notes,62):put(0,f'A{row}',[[note]])
    title(1,'普通61与局部约束61的训练轨迹','主损失图只比DPO分量；总损失和局部NLL另列。参考loss不是生成质量。')
    put(1,'A4:W4',[['更新步','局部原译token','普通DPO损失','局部DPO分量','普通梯度范数','局部梯度范数','普通更新秒','局部更新秒','普通峰值GB','局部峰值GB','普通原译token','局部原译token','普通9步均值','局部9步均值','普通累计秒','局部累计秒','普通累计原译token','局部累计原译token','验证节点','普通验证loss','局部验证loss','局部负例token','普通负例token']])
    oldrun,newrun=ROOT/cfg['paired_control']['run'],ROOT/cfg['arms']['dpo']['run']
    old,new=read_jsonl(oldrun/'logs/train_steps.jsonl'),read_jsonl(newrun/'logs/train_steps.jsonl')
    assert len(old)==len(new)==44
    put(1,'A5:L48',[[a['step'],b['chosen_tokens'],a['loss'],b['dpo_loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb'],a['chosen_tokens'],b['chosen_tokens']] for a,b in zip(old,new)])
    put(1,'V5:W48',[[b['optimized_rejected_tokens'],a['optimized_rejected_tokens']] for a,b in zip(old,new)])
    for i in range(44):
        row=i+5;lo=max(5,row-8)
        formula(1,f'M{row}:R{row}',[[f'=AVERAGE(C{lo}:C{row})',f'=AVERAGE(D{lo}:D{row})',f'=SUM(G5:G{row})',f'=SUM(H5:H{row})',f'=SUM(K5:K{row})',f'=SUM(L5:L{row})']])
        formula(1,f'AI{row}:AJ{row}',[[f'=I{row}*1000000000/1073741824',f'=J{row}*1000000000/1073741824']])
        formula(1,f'AN{row}',[[f'=AM{row}*0.1']])
    put(1,'AI4:AN4',[['普通峰值 GiB','局部峰值 GiB','局部总损失','本步局部token','局部NLL批均值','alpha0.1贡献']])
    put(1,'AK5:AM48',[[b['loss'],b['focus_tokens'],b['focus_nll_average_over_batch']] for b in new])
    active=[b for b in new if b['focus_tokens']]
    put(1,'AO4:AP4',[['有局部项的更新步','局部NLL批均值']])
    put(1,f'AO5:AP{4+len(active)}',[[b['step'],b['focus_nll_average_over_batch']] for b in active])
    put(1,'S5:U7',[[f'{n}步',read(oldrun/f'outputs/valid_step_{n:04}.json')['loss'],read(newrun/f'outputs/valid_step_{n:04}.json')['loss']] for n in [0,22,44]])
    for si,split,n,table in [(2,'dev200',200,'SpanAnchor61Dev'),(3,'regression300',300,'SpanAnchor61Reg')]:
        rs=read(REPORT/f'{split}.comparison.json');assert len(rs)==n
        title(si,('局部约束开发逐条' if si==2 else '局部约束暴露回归逐条'),'L列选偏好，M列写评价；完整原文、项目参考及五系统输出保留。')
        put(si,'A4:R4',[['序号','英文原文','项目参考','G750','普通61DPO','局部约束61DPO','旧44DPO','DeepSeek第1轮','普通COMET','局部COMET','局部减普通','我的偏好','我的评价','DeepSeek COMET','条目ID','分组ID','模块','结构待审系统']])
        keys=['G_parent','deployment61_dpo','span_anchor61_dpo','batch2_dpo','DS_01']
        put(si,f'A5:R{n+4}',[[i,r['source'],r['reference'],*[r['translations'][k] for k in keys],r['COMET']['deployment61_dpo'],r['COMET']['span_anchor61_dpo'],None,None,None,r['COMET']['DS_01'],r['segment_id'],r['group_id'],r['module'],', '.join(k for k in keys if r['checks'][k]['syntax_review_flags'])] for i,r in enumerate(rs,1)])
        formula(si,f'K5:K{n+4}',[[f'=J{i}-I{i}'] for i in range(5,n+5)])
        sheets[si]['tables']=[{'name':table,'range':f'A4:R{n+4}'}]
        sheets[si]['manual']=[{'range':f'L5:M{n+4}','validation':f'L5:L{n+4}','labels':['G750','普通61','局部61','旧44DPO','DeepSeek','并列','均需修改']}]
    mine=ROOT/'reports/deployment-error-mining-round2-20261008'
    diag=ROOT/'reports/error-span-anchor-greedy-diagnostic-20261009'
    previous=ROOT/'reports/deployment-round2-greedy-diagnostic-v2-20261008'
    priority=ROOT/'reports/deployment-priority-greedy-diagnostic-20261009'
    assert read(diag/'independent-token-audit.json')['status']=='PASS'
    lookup={x['row']['segment_id']:x['row'] for x in read(mine/'source-candidates.json')}
    sr={x['segment_id']:x for x in read(mine/'source-review.json')['rows']}
    prior={(x['segment_id'],x['arm']):x for x in read_jsonl(mine/'generated-candidates.jsonl')}
    uniform={x['segment_id']:x for x in read_jsonl(previous/'generated-candidates.jsonl')}
    priority_out={x['segment_id']:x for x in read_jsonl(priority/'generated-candidates.jsonl')}
    outs=read_jsonl(diag/'generated-candidates.jsonl');dn=read(diag/'review.json')['rows']
    assert len(outs)==len(dn)==27 and all(r['full_source_reference_and_current_plus_two61_actually_read'] for r in dn)
    title(4,'同27训练侧greedy诊断','8个特定错误：3保持、5未解决、0新增修复；不是独立准确率。Q/R供人工评价。')
    put(4,'A4:S4',[['序号','英文原文','项目原译','原G750','旧44DPO','普通61DPO','局部约束61DPO','新8训练对','特定错误判断','原文依据及残余问题','条目ID','分组ID','曾参与6928SFT','普通停止','局部停止','原译准入依据','我的判断','我的评价','难例重复61DPO']])
    dm=[]
    for i,(a,note) in enumerate(zip(outs,dn),1):
        sid=a['segment_id'];assert sid==note['segment_id'];s=lookup[sid]
        dm.append([i,s['source'],s['target'],prior[(sid,'G_parent')]['raw_text'],prior[(sid,'batch2_dpo')]['raw_text'],uniform[sid]['raw_text'],a['raw_text'],'是' if note['selected'] else '否',note.get('target_error_status','非目标8条；见观察'),note['assistant_review'],sid,a['group_id'],sr[sid]['already_in_6928_SFT'],uniform[sid]['stop_reason'],a['stop_reason'],sr[sid]['reason_zh'],None,None,priority_out[sid]['raw_text']])
    put(4,'A5:S31',dm);sheets[4]['tables']=[{'name':'SpanAnchor61Diagnostics','range':'A4:S31'}]
    sheets[4]['manual']=[{'range':'Q5:R31','validation':'Q5:Q31','labels':['判断成立','需要游戏上下文','助手判断有误','均需修改']}]
    title(5,'57条全文案例与助手观察','固定53例加新极端和结构疑点。原文/参考/三组61全文已读，J/K人工评价。')
    put(5,'A4:P4',[['序号','英文原文','项目参考','G750','普通61DPO','局部约束61DPO','DeepSeek第1轮','观察类型','助手原文依据','我的偏好','我的评价','范围','抽样原因','条目ID','局部减普通COMET','难例重复61DPO']])
    put(5,'A5:P61',[[i,r['source'],r['reference'],*[r['translations'][k] for k in ['G_parent','deployment61_dpo','span_anchor61_dpo','DS_01']],'原文对照观察',note['assistant_review'],None,None,r['split'],r['selection_reason'],r['segment_id'],r['COMET']['span_anchor61_dpo']-r['COMET']['deployment61_dpo'],r['translations']['priority61_dpo']] for i,(r,note) in enumerate(zip(cases,review),1)])
    sheets[5]['tables']=[{'name':'SpanAnchor61Cases','range':'A4:P61'}]
    sheets[5]['manual']=[{'range':'J5:K61','validation':'J5:J61','labels':['普通61','局部61','重复61','DeepSeek','并列','均需修改']}]
    pairs=read(PACKAGE/'preference-pairs.json')
    oc=Counter(x['segment_id'] for step in old for x in step['samples']);nc=Counter(x['segment_id'] for step in new for x in step['samples'])
    masks={x['segment_id']:x for x in read(QUEUE/'focus-mask.json')['rows']}
    span_plan=ROOT/'reports/error-span-diagnostic-20261009/plan.json'
    snippets={x['segment_id']:x['chosen_span'] for x in read(span_plan)['rows']}
    title(6,'同61对实际训练数据和局部约束','普通61完整字典、88顺序和曝光次数不变；新8固定片段增加alpha0.1，L/M人工评价。')
    put(6,'A4:Q4',[['序号','英文原文','项目原译','真实错误负例','偏好证据','来源批次','普通接触次','局部接触次','条目ID','分组ID','最长完整序列token','我的判断','我的评价','原译回答内token索引','约束原译片段','片段token数','alpha']])
    dataset=[]
    for i,p in enumerate(pairs,1):
        evidence=p.get('review',{}).get('reason_zh') or p.get('review_reason') or p.get('selection_reason') or '详见原冻结偏好证据；全文和身份不改'
        m=masks[p['segment_id']]
        dataset.append([i,p['source'],p['project_target'],p['rejected_candidate'],evidence,p['coverage_origin'],oc[p['segment_id']],nc[p['segment_id']],p['segment_id'],p['group_id'],max(len(p['chosen_tokens']),len(p['rejected_tokens'])),None,None,','.join(map(str,m['mask'])),snippets.get(p['segment_id'],''),len(m['mask']),.1 if m['mask'] else 0])
    put(6,'A5:Q65',dataset);sheets[6]['tables']=[{'name':'SpanAnchor61TrainingPairs','range':'A4:Q65'}]
    sheets[6]['manual']=[{'range':'L5:M65','validation':'L5:L65','labels':['偏好成立','需上下文','原译需核对','负例判断需核对']}]
    sources=[span_plan,PREREG,PROTOCOL,QUEUE/'focus-mask.json',REPORT/'summary.json',REPORT/'independent-audit.json',REPORT/'raw-token-readback.json',REPORT/'selected-cases.json',REPORT/'case-review.json',REPORT/'decision-after-review.json',PACKAGE/'preference-pairs.json',Path(cfg['training_order']['path']),mine/'source-candidates.json',mine/'source-review.json',mine/'generated-candidates.jsonl',previous/'generated-candidates.jsonl',priority/'generated-candidates.jsonl']
    sources += [REPORT/f'{split}.comparison.json' for split in ['dev200','regression300']]
    sources += [diag/f for f in ['review.json','generated-candidates.jsonl','independent-token-audit.json']]
    for run in [oldrun,newrun]:sources += [run/'logs/train_steps.jsonl']+[run/f'outputs/valid_step_{n:04}.json' for n in [0,22,44]]
    assert sum(x['focus_tokens'] for x in new)==60 and oc==nc
    save(QUEUE/'archive-data.json',{'utc':utc(),'sheets':sheets,'sources':[item(p) for p in sources],'new_manual_cells':1290,'counts':{'dev':200,'regression':300,'cases':57,'diagnostic':27,'pairs':61,'focus_update_groups':len(active)},'human_gold':False},exclusive=True)
    print('ARCHIVE_PAYLOAD_READY_7_SHEETS_1290_MANUAL_CELLS_NOT_COMMITTED')

if __name__=='__main__':main()
