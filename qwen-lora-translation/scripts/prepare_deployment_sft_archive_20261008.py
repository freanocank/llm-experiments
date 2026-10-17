"""Prepare source-backed spreadsheet append content; does not edit the workbook."""
from pathlib import Path
import ast
import json
import hashlib
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/deployment-sft-queue-20261008'
REPORT = ROOT / 'reports/deployment-sft-20261008'


def read(p): return json.loads(p.read_text())
def rows(p): return [json.loads(x) for x in p.read_text().splitlines()]
def inventory(p):
    b = p.read_bytes()
    return {'path': str(p), 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}


def main():
    audit = read(REPORT / 'independent-audit.json')
    assert audit['status'] == 'PASS' and inventory(REPORT/'summary.json')['sha256'] == audit['summary']['sha256']
    reviewed = read(REPORT/'case-review.json')
    assert len(reviewed['rows']) == 40 and all(x['full_source_reference_and_four_outputs_actually_read'] for x in reviewed['rows'])
    summary, cfg = read(REPORT/'summary.json'), read(ROOT/'configs/deployment_sft_20261008.json')
    names = ['同53SFT结果', '同53SFT训练', '同53SFT开发逐条', '同53SFT回归逐条', '部署双目标诊断', '同53SFT案例']
    sheets = [{'name': name, 'values': [], 'formulas': [], 'tables': [], 'manual': []} for name in names]

    def put(si, address, matrix): sheets[si]['values'].append({'range': address, 'values': matrix})
    def formulas(si, address, matrix): sheets[si]['formulas'].append({'range': address, 'formulas': matrix})
    def title(si, t, sub): put(si, 'A1', [[t]]); put(si, 'A2', [[sub]])

    title(0, '同53条原译：SFT与DPO目标对照', '同G750／顺序／LR1e-6／44更新；目标归一化、负例优化和计算量不同。')
    systems = ['G_parent','batch2_dpo','batch2_sft','expanded58_dpo','deployment53_dpo','deployment53_sft']
    labels = ['冻结G750','旧44对DPO','旧44对SFT','采样58对DPO','部署53对DPO','同53原译SFT']
    for split, start in [('dev200',4),('regression300',18)]:
        d = summary['splits'][split]
        put(0, f'A{start}:H{start}', [[('开发200条' if split == 'dev200' else '已暴露回归300条'),'COMET','BLEU','chrF','长度截止','空输出','结构待审','变量重复']])
        put(0, f'A{start+1}:H{start+6}', [[label,*[d['metrics'][m][key] for m in ['COMET','BLEU','chrF']],*[d['diagnostics'][key][m] for m in ['caps','empty','syntax_review_candidates','large_dynamic_repetition']]] for key,label in zip(systems,labels)])
        put(0, f'A{start+7}:H{start+7}', [['DeepSeek十轮均值',*[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']],None,None,None,None]])
    put(0, 'A30', [['开发既定门槛：未通过。COMET低于G750起点，44步终点不晋级。']])
    put(0, 'A31', [['回归出现一条正常EOS大规模重复，未删条、改输出、截断或按回归重选。']])
    put(0, 'A32', [['历史G750整组COMET空白因超容量，不是零分或本轮漏评。']])
    put(0, 'A34:F34', [['范围','比较','指标','差值','95%下限','95%上限']])
    contrasts = [('deployment53_sft_minus_deployment53_dpo','SFT−同53DPO'),('deployment53_sft_minus_batch2_sft','SFT−旧44SFT'),('deployment53_sft_minus_G_parent','SFT−G750'),('deployment53_sft_minus_DeepSeek10','SFT−DeepSeek')]
    intervalrows = []
    for split in ['dev200','regression300']:
        for key, label in contrasts:
            for metric in ['COMET','BLEU','chrF']:
                x = summary['splits'][split]['comparisons'][metric]['pairs'][key]
                intervalrows.append([('开发' if split == 'dev200' else '暴露回归'),label,metric,x['delta'],*(x['ci95'] or [None,None])])
    put(0,'A35:F58',intervalrows)
    notes = [
        '同53原译/原G750/固定44更新88曝光7731原译token，仅改训练目标；不能声称相同算力预算。',
        'SFT按每条completion token平均NLL；DPO以成对累计logp优化。训练loss绝对值不能互相比优劣。',
        'SFT优化负例token为0；DPO为7533。两组均fresh Adam、平均两未裁剪梯度后clip1。',
        '实际GPU短长梯度身份/累积/有限性/重载重置首步与最终200验证核查通过；44步固定，22仅诊断。',
        '本轮500全文评分及独立审计PASS，所有输出正常EOS；一条EOS短循环几乎漏掉全文。',
        '开发和300回归反复探索，不是新的独立测试；DeepSeek十轮缓存原样保留。challenge正文封存。',
        '40个固定旧样例加新极端与结构线索全文已读，非总体错误率；原译和助手判断不是人工金标。',
        '同30训练侧诊断，9个原入选错误DPO修复6个、SFT修复3个；不把此选择样本当准确率。',
        '月相盈缺、船上储藏室和主语调用在SFT退回；三个原DPO顽固角色/范围错误SFT也仍有。',
        '新人工栏：开发/回归L/M，30诊断S/T，40案例J/K。所有旧120页202图及人工笔记保留。',
        'Metal原列I/J为十进制GB，AI/AJ换算GiB；累计峰值包括技术探针，非单模型运行需求。',
        '不延续未晋级末点或盲加轮数。下一训练方向需先结合生成稳定性与角色/字段完整性登记。',
    ]
    for i, note in enumerate(notes, 62): put(0, f'A{i}', [[note]])
    title(1,'同53条的两目标训练轨迹','六图可编辑；第一张仅SFT损失，原生验证loss可比，其余目标/计算差异明示。')
    put(1,'A4:W4', [['更新步','SFT原译token','DPO目标损失','SFT目标损失','DPO梯度范数','SFT梯度范数','DPO更新秒','SFT更新秒','DPO峰值GB','SFT峰值GB','DPO原译token','SFT原译token','DPO9步均值','SFT9步均值','DPO累计秒','SFT累计秒','DPO累计原译token','SFT累计原译token','验证节点','DPO验证loss','SFT验证loss','SFT优化负例token','DPO优化负例token']])
    oldrun, newrun = ROOT/cfg['paired_control']['run'], ROOT/cfg['arms']['sft']['run']
    old, new = rows(oldrun/'logs/train_steps.jsonl'), rows(newrun/'logs/train_steps.jsonl')
    assert len(old) == len(new) == 44
    put(1,'A5:L48',[[a['step'],b['chosen_tokens'],a['loss'],b['loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb'],a['chosen_tokens'],b['chosen_tokens']] for a,b in zip(old,new)])
    put(1,'V5:W48', [[b['optimized_rejected_tokens'],a['optimized_rejected_tokens']] for a,b in zip(old,new)])
    for i in range(44):
        r=i+5;lo=max(5,r-8)
        formulas(1,f'M{r}:R{r}',[[f'=AVERAGE(C{lo}:C{r})',f'=AVERAGE(D{lo}:D{r})',f'=SUM(G5:G{r})',f'=SUM(H5:H{r})',f'=SUM(K5:K{r})',f'=SUM(L5:L{r})']])
        formulas(1,f'AI{r}:AJ{r}',[[f'=I{r}*1000000000/1073741824',f'=J{r}*1000000000/1073741824']])
    put(1,'S5:U7',[[str(n)+'步',read(oldrun/f'outputs/valid_step_{n:04}.json')['loss'],read(newrun/f'outputs/valid_step_{n:04}.json')['loss']] for n in [0,22,44]])
    put(1,'AI4:AJ4',[['DPO峰值 GiB','SFT峰值 GiB']])
    for si, split, n, table in [(2,'dev200',200,'Same53SFTDev'),(3,'regression300',300,'Same53SFTReg')]:
        rs=read(REPORT/(split+'.comparison.json')); assert len(rs)==n
        title(si,('同53SFT开发逐条' if si==2 else '同53SFT暴露回归逐条'),'L列选偏好，M列写评价；完整原文和各系统实际译文保留。')
        put(si,'A4:R4',[['序号','英文原文','项目参考','G750','同53DPO','同53SFT','旧44DPO','DeepSeek第1轮','53DPO COMET','53SFT COMET','SFT减DPO','我的偏好','我的评价','DeepSeek COMET','条目ID','分组ID','模块','结构待审系统']])
        keys=['G_parent','deployment53_dpo','deployment53_sft','batch2_dpo','DS_01']
        put(si,f'A5:R{n+4}',[[i+1,r['source'],r['reference'],*[r['translations'][k] for k in keys],r['COMET']['deployment53_dpo'],r['COMET']['deployment53_sft'],None,None,None,r['COMET']['DS_01'],r['segment_id'],r['group_id'],r['module'],', '.join(k for k in keys if r['checks'][k]['syntax_review_flags'])] for i,r in enumerate(rs)])
        formulas(si,f'K5:K{n+4}',[[f'=J{i}-I{i}'] for i in range(5,n+5)])
        sheets[si]['tables']=[{'name':table,'range':f'A4:R{n+4}'}]
        sheets[si]['manual']=[{'range':f'L5:M{n+4}','validation':f'L5:L{n+4}','labels':['G750','53DPO','53SFT','旧44DPO','DeepSeek','并列','均需修改']}]
    diag_old=ROOT/'reports/deployment-error-greedy-diagnostic-v2-20261008'
    diag_new=ROOT/'reports/deployment-sft-greedy-diagnostic-20261008'
    ds, ss = read(diag_old/'semantic-review.json'), read(diag_new/'semantic-review.json')
    assert len(ds['rows'])==len(ss['rows'])==30
    oldout, newout=rows(diag_old/'generated-candidates.jsonl'),rows(diag_new/'generated-candidates.jsonl')
    mines=read(ROOT/'reports/deployment-error-mining-20261008/source-candidates.json');lookup={x['row']['segment_id']:x['row'] for x in mines}
    mineout=rows(ROOT/'reports/deployment-error-mining-20261008/generated-candidates.jsonl')
    sr={x['segment_id']:x for x in read(ROOT/'reports/deployment-error-mining-20261008/source-review.json')['rows']}
    selected=set(read(diag_old/'plan.json')['selected_into_new9'])
    title(4,'同30训练侧greedy：DPO与SFT','9个原错误DPO具体修复6／仍有3，SFT修复3／仍有6；选择样本，非独立准确率。S/T人工评价。')
    put(4,'A4:T4',[['序号','英文原文','项目原译','原G750','旧44DPO','新53DPO','新53SFT','进入新9对','53DPO判断','53SFT判断','DPO原文依据','SFT原文依据','SFT仍有问题或不确定','条目ID','分组ID','曾参与6928SFT','DPO停止','SFT停止','我的判断','我的评价']])
    dm=[]
    for i,(a,b,da,sa) in enumerate(zip(oldout,newout,ds['rows'],ss['rows']),1):
        id=a['segment_id']; assert b['segment_id']==da['segment_id']==sa['segment_id']==id
        source=lookup[id];prior=[next(x for x in mineout if x['segment_id']==id and x['arm']==key)['raw_text'] for key in ['G_parent','batch2_dpo']]
        dm.append([i,source['source'],source['target'],*prior,a['raw_text'],b['raw_text'],'是' if id in selected else '否',da['decision'],sa['decision'],da['reason_zh'],sa['reason_zh'],sa['remaining_error_or_uncertainty'],id,a['group_id'],sr[id]['already_in_6928_SFT'],a['stop_reason'],b['stop_reason'],None,None])
    put(4,'A5:T34',dm);sheets[4]['tables']=[{'name':'Same53GreedyDiagnostics','range':'A4:T34'}]
    sheets[4]['manual']=[{'range':'S5:T34','validation':'S5:S34','labels':['判断成立','需要游戏上下文','助手判断有误','均需修改']}]
    cases=read(REPORT/'selected-cases.json')['rows'];assert len(cases)==40
    title(5,'40条完整样例与助手观察','固定旧样例+新极端/结构线索，非随机总体样本；J/K人工评价，助手观察不是金标。')
    put(5,'A4:O4',[['序号','英文原文','项目参考','G750','同53DPO','同53SFT','DeepSeek第1轮','观察类别','助手原文依据','我的偏好','我的评价','范围','抽样原因','条目ID','SFT减DPO COMET']])
    put(5,'A5:O44',[[i+1,r['source'],r['reference'],*[r['translations'][k] for k in ['G_parent','deployment53_dpo','deployment53_sft','DS_01']],n['observation_type'],n['observation_zh'],None,None,r['split'],r['selection_reason'],r['segment_id'],r['COMET']['deployment53_sft']-r['COMET']['deployment53_dpo']] for i,(r,n) in enumerate(zip(cases,reviewed['rows']))])
    sheets[5]['tables']=[{'name':'Same53SFTCases','range':'A4:O44'}]
    sheets[5]['manual']=[{'range':'J5:K44','validation':'J5:J44','labels':['G750','53DPO','53SFT','DeepSeek','并列','均需修改']}]
    sources=[REPORT/'independent-audit.json',REPORT/'summary.json',REPORT/'selected-cases.json',REPORT/'case-review.json',ROOT/'configs/deployment_sft_20261008.json',oldrun/'logs/train_steps.jsonl',newrun/'logs/train_steps.jsonl',diag_old/'semantic-review.json',diag_new/'semantic-review.json',diag_old/'generated-candidates.jsonl',diag_new/'generated-candidates.jsonl',ROOT/'reports/deployment-error-mining-20261008/source-candidates.json',ROOT/'reports/deployment-error-mining-20261008/source-review.json',ROOT/'reports/deployment-error-mining-20261008/generated-candidates.jsonl']
    sources += [REPORT/(s+'.comparison.json') for s in ['dev200','regression300']]
    sources += [run/f'outputs/valid_step_{n:04}.json' for run in [oldrun,newrun] for n in [0,22,44]]
    p=QUEUE/'archive-data.json';assert not p.exists();p.write_text(json.dumps({'status':'SOURCE_BACKED_APPEND_DATA_PREPARED_NOT_WORKBOOK_COMMITTED','utc':datetime.now(timezone.utc).isoformat(),'sheets':sheets,'sources':[inventory(p) for p in sources],'new_manual_cells':1140,'actual_new500_evaluation_and_new30_SFTdiagnostic':True,'manual_review_not_human_gold':True},ensure_ascii=False,indent=2)+'\n')
    print({'status':'ARCHIVE_DATA_PREPARED_NOT_COMMITTED','new_tabs':6,'new_manual_cells':1140})


if __name__ == '__main__': main()
