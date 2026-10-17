"""Build the append payload from frozen results and actually reviewed cases."""
from collections import Counter
from deployment_priority_support_20261009 import *

def main():
    assert read(REPORT/'raw-token-readback.json')['status']=='PASS'
    cfg,summary=read(PROTOCOL),read(REPORT/'summary.json')
    review=read(REPORT/'case-review.json')['rows'];cases=read(REPORT/'selected-cases.json')['rows']
    assert len(cases)==len(review)==53 and all(r['full_source_reference_uniform61_priority61_actually_read'] for r in review)
    names=['难例重复结果','难例重复训练','难例重复开发逐条','难例重复回归逐条','难例重复诊断','难例重复案例','难例重复训练数据']
    sheets=[{'name':n,'values':[],'formulas':[],'tables':[],'manual':[]} for n in names]
    def put(i,a,v):sheets[i]['values'].append({'range':a,'values':v})
    def formula(i,a,v):sheets[i]['formulas'].append({'range':a,'formulas':v})
    def title(i,a,b):put(i,'A1',[[a]]);put(i,'A2',[[b]])
    title(0,'同61对：增加8条难例的重复次数','同G750／44更新88曝光；新8由10次增至32次，原53由78次降至56次，token与后段顺序不同。')
    keys=['G_parent','batch2_dpo','deployment53_dpo','refreshed53_dpo','deployment61_dpo','priority61_dpo']
    labels=['冻结G750','旧44对DPO','原53对DPO','刷新2负例DPO','普通分配61对','难例重复61对']
    for split,start in [('dev200',4),('regression300',18)]:
        d=summary['splits'][split]
        put(0,f'A{start}:H{start}',[[('开发200条' if split=='dev200' else '已暴露回归300条'),'COMET','BLEU','chrF','长度截止','空输出','结构待审','变量重复']])
        put(0,f'A{start+1}:H{start+6}',[[label,*[d['metrics'][m][key] for m in ['COMET','BLEU','chrF']],*[d['diagnostics'][key][m] for m in ['caps','empty','syntax_review_candidates','large_dynamic_repetition']]] for key,label in zip(keys,labels)])
        put(0,f'A{start+7}:H{start+7}',[['DeepSeek十轮均值',*[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']],None,None,None,None]])
    put(0,'A30',[['开发既定门槛未通过：COMET与BLEU均低于G750，不晋级。']])
    put(0,'A31',[['相对普通61对，开发三指标降、回归三指标微升，六个配对区间均跨零。']])
    put(0,'A32',[['历史G750回归整组COMET空白因超容量；500个新输出全EOS，无空译或大规模动态重复。']])
    put(0,'A34:F34',[['范围','比较','指标','差值','95%下限','95%上限']])
    intervals=[]
    for split in ['dev200','regression300']:
        for control,label in [('deployment61_dpo','重复−普通61'),('deployment53_dpo','重复−原53'),('G_parent','重复−G750'),('DeepSeek10','重复−DeepSeek')]:
            for metric in ['COMET','BLEU','chrF']:
                x=summary['splits'][split]['comparisons'][metric]['pairs']['priority61_dpo_minus_'+control]
                intervals.append([('开发' if split=='dev200' else '暴露回归'),label,metric,x['delta'],*(x['ci95'] or [None,None])])
    put(0,'A35:F58',intervals)
    notes=['同61完整原文、项目原译、负例及token不变；只改后27次重复分配。','前30更新loss和梯度范数逐项相等；22步全部LoRA与Adam相等。','原G750重新起跑，freshAdam、LR1e-6、beta.1、全32层rank16、scale20。','每批先平均2条未裁剪梯度，再clip1；44固定末点，22仅诊断。','新8每条4次，原53全部至少一次；频率和后段顺序一起变，不作纯频率因果结论。','原译7961→8319、负例7788→8206 token，同更新次数不等于等算力。','完整500及27训练侧输出的原始token、停止、来源和分数链接均独立读回。','53例完整原文/参考/普通61/重复61实际读完；其他缓存不冒称全部重读。','新8具体目标：3项维持无该错误、1项局部改善、4项未解决，不是独立准确率。','Molag神名G750本来正确；本轮另补回被献祭的是与信徒相遇的人。','WorldDeadline已到来变会到来，但完整句拼接及宗教职位承接者仍错。','旧140页220图与人工评价保留；开发/回归L-M、诊断Q-R、案例J-K、训练数据L-M可标注。']
    for row,note in enumerate(notes,62):put(0,f'A{row}',[[note]])
    title(1,'普通分配与难例重复的训练轨迹','前30步精确相同；参考loss只衡量似然，翻译质量另见开发与回归。')
    put(1,'A4:W4',[['更新步','重复原译token','普通DPO损失','重复DPO损失','普通梯度范数','重复梯度范数','普通更新秒','重复更新秒','普通峰值GB','重复峰值GB','普通原译token','重复原译token','普通9步均值','重复9步均值','普通累计秒','重复累计秒','普通累计原译token','重复累计原译token','验证节点','普通验证loss','重复验证loss','重复负例token','普通负例token']])
    oldrun,newrun=ROOT/cfg['paired_control']['run'],ROOT/cfg['arms']['dpo']['run']
    old,new=read_jsonl(oldrun/'logs/train_steps.jsonl'),read_jsonl(newrun/'logs/train_steps.jsonl')
    assert len(old)==len(new)==44
    put(1,'A5:L48',[[a['step'],b['chosen_tokens'],a['loss'],b['loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb'],a['chosen_tokens'],b['chosen_tokens']] for a,b in zip(old,new)])
    put(1,'V5:W48',[[b['optimized_rejected_tokens'],a['optimized_rejected_tokens']] for a,b in zip(old,new)])
    for i in range(44):
        row=i+5;lo=max(5,row-8)
        formula(1,f'M{row}:R{row}',[[f'=AVERAGE(C{lo}:C{row})',f'=AVERAGE(D{lo}:D{row})',f'=SUM(G5:G{row})',f'=SUM(H5:H{row})',f'=SUM(K5:K{row})',f'=SUM(L5:L{row})']])
        formula(1,f'AI{row}:AJ{row}',[[f'=I{row}*1000000000/1073741824',f'=J{row}*1000000000/1073741824']])
    put(1,'AI4:AJ4',[['普通峰值 GiB','重复峰值 GiB']]);put(1,'S5:U7',[[f'{n}步',read(oldrun/f'outputs/valid_step_{n:04}.json')['loss'],read(newrun/f'outputs/valid_step_{n:04}.json')['loss']] for n in [0,22,44]])
    for si,split,n,table in [(2,'dev200',200,'Priority61Dev'),(3,'regression300',300,'Priority61Reg')]:
        rs=read(REPORT/f'{split}.comparison.json');assert len(rs)==n
        title(si,('难例重复开发逐条' if si==2 else '难例重复暴露回归逐条'),'L列选偏好，M列写评价。原文、项目参考和五系统实际译文保留。')
        put(si,'A4:R4',[['序号','英文原文','项目参考','G750','普通61DPO','重复61DPO','旧44DPO','DeepSeek第1轮','普通COMET','重复COMET','重复减普通','我的偏好','我的评价','DeepSeek COMET','条目ID','分组ID','模块','结构待审系统']])
        keys=['G_parent','deployment61_dpo','priority61_dpo','batch2_dpo','DS_01']
        put(si,f'A5:R{n+4}',[[i,r['source'],r['reference'],*[r['translations'][k] for k in keys],r['COMET']['deployment61_dpo'],r['COMET']['priority61_dpo'],None,None,None,r['COMET']['DS_01'],r['segment_id'],r['group_id'],r['module'],', '.join(k for k in keys if r['checks'][k]['syntax_review_flags'])] for i,r in enumerate(rs,1)])
        formula(si,f'K5:K{n+4}',[[f'=J{i}-I{i}'] for i in range(5,n+5)])
        sheets[si]['tables']=[{'name':table,'range':f'A4:R{n+4}'}];sheets[si]['manual']=[{'range':f'L5:M{n+4}','validation':f'L5:L{n+4}','labels':['G750','普通61','重复61','旧44DPO','DeepSeek','并列','均需修改']}]
    mine=ROOT/'reports/deployment-error-mining-round2-20261008';diag=ROOT/'reports/deployment-priority-greedy-diagnostic-20261009';previous=ROOT/'reports/deployment-round2-greedy-diagnostic-v2-20261008'
    assert read(diag/'independent-token-audit.json')['status']=='PASS'
    lookup={x['row']['segment_id']:x['row'] for x in read(mine/'source-candidates.json')};sr={x['segment_id']:x for x in read(mine/'source-review.json')['rows']}
    prior={(x['segment_id'],x['arm']):x for x in read_jsonl(mine/'generated-candidates.jsonl')};uniform={x['segment_id']:x for x in read_jsonl(previous/'generated-candidates.jsonl')}
    outs=read_jsonl(diag/'generated-candidates.jsonl');dn=read(diag/'semantic-review.json')['rows'];assert len(outs)==len(dn)==27
    title(4,'同27训练侧greedy诊断','3项保持、1项局部改善、4项未解决，仅针对已选8个特定错误，不是独立准确率。Q/R人工评价。')
    put(4,'A4:R4',[['序号','英文原文','项目原译','原G750','旧44DPO','普通61DPO','重复61DPO','新8训练对','特定错误判断','原文依据及残余问题','条目ID','分组ID','曾参与6928SFT','普通停止','重复停止','原译准入依据','我的判断','我的评价']])
    dm=[]
    for i,(a,note) in enumerate(zip(outs,dn),1):
        sid=a['segment_id'];assert sid==note['segment_id'];s=lookup[sid]
        dm.append([i,s['source'],s['target'],prior[(sid,'G_parent')]['raw_text'],prior[(sid,'batch2_dpo')]['raw_text'],uniform[sid]['raw_text'],a['raw_text'],'是' if note['selected_into_new8'] else '否',note['decision'],note['reason_zh'],sid,a['group_id'],sr[sid]['already_in_6928_SFT'],uniform[sid]['stop_reason'],a['stop_reason'],sr[sid]['reason_zh'],None,None])
    put(4,'A5:R31',dm);sheets[4]['tables']=[{'name':'Priority61Diagnostics','range':'A4:R31'}];sheets[4]['manual']=[{'range':'Q5:R31','validation':'Q5:Q31','labels':['判断成立','需要游戏上下文','助手判断有误','均需修改']}]
    title(5,'53条全文案例与助手观察','固定49例加新极端和全部结构线索。实际阅读原文/参考/普通61/重复61，J/K人工评价。')
    put(5,'A4:O4',[['序号','英文原文','项目参考','G750','普通61DPO','重复61DPO','DeepSeek第1轮','观察类别','助手原文依据','我的偏好','我的评价','范围','抽样原因','条目ID','重复减普通COMET']])
    put(5,'A5:O57',[[i,r['source'],r['reference'],*[r['translations'][k] for k in ['G_parent','deployment61_dpo','priority61_dpo','DS_01']],note['observation_type'],note['observation_zh'],None,None,r['split'],r['selection_reason'],r['segment_id'],r['COMET']['priority61_dpo']-r['COMET']['deployment61_dpo']] for i,(r,note) in enumerate(zip(cases,review),1)])
    sheets[5]['tables']=[{'name':'Priority61Cases','range':'A4:O57'}];sheets[5]['manual']=[{'range':'J5:K57','validation':'J5:J57','labels':['普通61','重复61','DeepSeek','并列','均需修改']}]
    pairs=read(PACKAGE/'preference-pairs.json');oc=Counter(x['segment_id'] for step in old for x in step['samples']);nc=Counter(x['segment_id'] for step in new for x in step['samples'])
    title(6,'同61对实际数据与接触次数','完整原文/项目原译/真实负例不变；新8每条4次，所有原53至少1次。L/M人工评价。')
    put(6,'A4:M4',[['序号','英文原文','项目原译','真实错误负例','偏好证据','来源批次','普通接触次','重复接触次','条目ID','分组ID','最长完整序列token','我的判断','我的评价']])
    dataset=[]
    for i,p in enumerate(pairs,1):
        evidence=p.get('review',{}).get('reason_zh') or p.get('review_reason') or p.get('selection_reason') or '详见原冻结偏好证据；全文和身份不改'
        dataset.append([i,p['source'],p['project_target'],p['rejected_candidate'],evidence,p['coverage_origin'],oc[p['segment_id']],nc[p['segment_id']],p['segment_id'],p['group_id'],max(len(p['chosen_tokens']),len(p['rejected_tokens'])),None,None])
    put(6,'A5:M65',dataset);sheets[6]['tables']=[{'name':'Priority61TrainingPairs','range':'A4:M65'}];sheets[6]['manual']=[{'range':'L5:M65','validation':'L5:L65','labels':['偏好成立','需上下文','原译需核对','负例判断需核对']}]
    sources=[PROTOCOL,REPORT/'summary.json',REPORT/'independent-audit.json',REPORT/'raw-token-readback.json',REPORT/'selected-cases.json',REPORT/'case-review.json',PACKAGE/'preference-pairs.json',PACKAGE/'training-order.json',mine/'source-candidates.json',mine/'source-review.json',mine/'generated-candidates.jsonl',previous/'generated-candidates.jsonl']
    sources += [REPORT/f'{split}.comparison.json' for split in ['dev200','regression300']]
    sources += [diag/f for f in ['semantic-review.json','generated-candidates.jsonl','independent-token-audit.json']]
    for run in [oldrun,newrun]:sources += [run/'logs/train_steps.jsonl']+[run/f'outputs/valid_step_{n:04}.json' for n in [0,22,44]]
    save(QUEUE/'archive-data.json',{'utc':utc(),'sheets':sheets,'sources':[item(p) for p in sources],'new_manual_cells':1282,'counts':{'dev':200,'regression':300,'cases':53,'diagnostic':27,'pairs':61},'human_gold':False},exclusive=True)
    print('ARCHIVE_PAYLOAD_READY_7_SHEETS_1282_MANUAL_CELLS_NOT_COMMITTED')

if __name__=='__main__':main()
