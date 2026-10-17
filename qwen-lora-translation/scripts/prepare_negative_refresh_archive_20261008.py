"""Prepare source-backed spreadsheet append content; does not edit the workbook."""
from pathlib import Path
import ast
import json
import hashlib
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/negative-refresh-v2-queue-20261008'
REPORT = ROOT / 'reports/negative-refresh-v2-20261008'


def read(p): return json.loads(p.read_text())
def rows(p): return [json.loads(x) for x in p.read_text().splitlines()]
def inventory(p):
    b = p.read_bytes()
    return {'path': str(p), 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}


def main():
    audit = read(REPORT / 'independent-audit.json')
    assert audit['status'] == 'PASS' and inventory(REPORT/'summary.json')['sha256'] == audit['summary']['sha256']
    reviewed = read(REPORT/'case-review.json')
    assert len(reviewed['rows']) == 44 and all(x['full_source_reference_and_five_outputs_actually_read'] for x in reviewed['rows'])
    summary, cfg = read(REPORT/'summary.json'), read(ROOT/'configs/negative_refresh_v2_20261008.json')
    names = ['刷新负例结果', '刷新负例训练', '刷新负例开发逐条', '刷新负例回归逐条', '刷新负例诊断', '刷新负例案例']
    sheets = [{'name': name, 'values': [], 'formulas': [], 'tables': [], 'manual': []} for name in names]

    def put(si, address, matrix): sheets[si]['values'].append({'range': address, 'values': matrix})
    def formulas(si, address, matrix): sheets[si]['formulas'].append({'range': address, 'formulas': matrix})
    def title(si, t, sub): put(si, 'A1', [[t]]); put(si, 'A2', [[sub]])

    title(0, '同53条原译：两条真实负例刷新', '同G750／顺序／LR1e-6／44更新；仅刷新2条负例，51对和原译不变；负例token差1。')
    systems = ['G_parent','batch2_dpo','deployment53_sft','expanded58_dpo','deployment53_dpo','refreshed53_dpo']
    labels = ['冻结G750','旧44对DPO','同53原译SFT','采样58对DPO','部署53对DPO','刷新2负例DPO']
    for split, start in [('dev200',4),('regression300',18)]:
        d = summary['splits'][split]
        put(0, f'A{start}:H{start}', [[('开发200条' if split == 'dev200' else '已暴露回归300条'),'COMET','BLEU','chrF','长度截止','空输出','结构待审','变量重复']])
        put(0, f'A{start+1}:H{start+6}', [[label,*[d['metrics'][m][key] for m in ['COMET','BLEU','chrF']],*[d['diagnostics'][key][m] for m in ['caps','empty','syntax_review_candidates','large_dynamic_repetition']]] for key,label in zip(systems,labels)])
        put(0, f'A{start+7}:H{start+7}', [['DeepSeek十轮均值',*[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']],None,None,None,None]])
    put(0, 'A30', [['开发既定门槛：未通过。COMET低于G750起点，44步终点不晋级。']])
    put(0, 'A31', [['本轮500条均正常EOS，无空译、上限截止或大规模动态重复；回归三指标小幅增加。']])
    put(0, 'A32', [['历史G750整组COMET空白因超容量，不是零分或本轮漏评。']])
    put(0, 'A34:F34', [['范围','比较','指标','差值','95%下限','95%上限']])
    contrasts = [('refreshed53_dpo_minus_deployment53_dpo','刷新DPO−同53DPO'),('refreshed53_dpo_minus_deployment53_sft','刷新−同53SFT'),('refreshed53_dpo_minus_G_parent','刷新DPO−G750'),('refreshed53_dpo_minus_DeepSeek10','刷新DPO−DeepSeek')]
    intervalrows = []
    for split in ['dev200','regression300']:
        for key, label in contrasts:
            for metric in ['COMET','BLEU','chrF']:
                x = summary['splits'][split]['comparisons'][metric]['pairs'][key]
                intervalrows.append([('开发' if split == 'dev200' else '暴露回归'),label,metric,x['delta'],*(x['ci95'] or [None,None])])
    put(0,'A35:F58',intervalrows)
    notes = ['原G750起跑，53条原译/顺序/LR1e-6/44更新88曝光不变，仅刷新两个实际greedy负例。', '同beta0.1的DPO，51对逐字不变。负例预算7533变7532 token，原译7731不变，非等算力。', '开发COMET降低，回归三指标微升；相对原53DPO的差值描述区间均跨零，未晋级。', '六单对/四平均梯度/有限性/重载重置/首次更新和最终200验证均实际通过，44固定22仅诊断。', '500条全文和原始token独立审计通过，输出无cap/空译/大规模重复，结构问题仍在。', '开发和300回归反复探索，非独立确认；DeepSeek十轮缓存不变，challenge正文封存。', '44例全文实际阅读；氏族追随教派被倒置，虽COMET升仍判为语义退化。', '同30训练侧greedy诊断：原9错误具体修复7、仍有2；原53DPO为6/3，非总体准确率。', '实际刷新的两例中动物范围修复，教义解释者仍错；未刷新的住房武器授予论元也仍错。', '人工栏开发/回归L/M，30诊断S/T，44案例J/K。保护原126页208图及所有旧评价。', 'Metal I/J十进制GB，AI/AJ为GiB。峰值含技术探针，两组约43.955GiB，图轴0–48。', '局部修复未带来稳定整体胜出；先复核错误覆盖与长文本梯度贡献，再登记新的有界对照。']
    for i, note in enumerate(notes, 62): put(0, f'A{i}', [[note]])
    title(1,'同53条的负例刷新训练轨迹','六张可编辑图；两组均DPO，原生验证口径一致。')
    put(1,'A4:W4', [['更新步','刷新DPO原译token','DPO目标损失','刷新DPO目标损失','DPO梯度范数','刷新DPO梯度范数','DPO更新秒','刷新DPO更新秒','DPO峰值GB','刷新DPO峰值GB','DPO原译token','刷新DPO原译token','DPO9步均值','刷新DPO9步均值','DPO累计秒','刷新DPO累计秒','DPO累计原译token','刷新DPO累计原译token','验证节点','DPO验证loss','刷新DPO验证loss','刷新DPO优化负例token','DPO优化负例token']])
    oldrun, newrun = ROOT/cfg['paired_control']['run'], ROOT/cfg['arms']['dpo']['run']
    old, new = rows(oldrun/'logs/train_steps.jsonl'), rows(newrun/'logs/train_steps.jsonl')
    assert len(old) == len(new) == 44
    put(1,'A5:L48',[[a['step'],b['chosen_tokens'],a['loss'],b['loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb'],a['chosen_tokens'],b['chosen_tokens']] for a,b in zip(old,new)])
    put(1,'V5:W48', [[b['optimized_rejected_tokens'],a['optimized_rejected_tokens']] for a,b in zip(old,new)])
    for i in range(44):
        r=i+5;lo=max(5,r-8)
        formulas(1,f'M{r}:R{r}',[[f'=AVERAGE(C{lo}:C{r})',f'=AVERAGE(D{lo}:D{r})',f'=SUM(G5:G{r})',f'=SUM(H5:H{r})',f'=SUM(K5:K{r})',f'=SUM(L5:L{r})']])
        formulas(1,f'AI{r}:AJ{r}',[[f'=I{r}*1000000000/1073741824',f'=J{r}*1000000000/1073741824']])
    put(1,'S5:U7',[[str(n)+'步',read(oldrun/f'outputs/valid_step_{n:04}.json')['loss'],read(newrun/f'outputs/valid_step_{n:04}.json')['loss']] for n in [0,22,44]])
    put(1,'AI4:AJ4',[['DPO峰值 GiB','刷新DPO峰值 GiB']])
    for si, split, n, table in [(2,'dev200',200,'Refresh53Dev'),(3,'regression300',300,'Refresh53Reg')]:
        rs=read(REPORT/(split+'.comparison.json')); assert len(rs)==n
        title(si,('刷新负例开发逐条' if si==2 else '刷新负例暴露回归逐条'),'L列选偏好，M列写评价；完整原文和各系统实际译文保留。')
        put(si,'A4:R4',[['序号','英文原文','项目参考','G750','同53DPO','刷新负例','旧44DPO','DeepSeek第1轮','53DPO COMET','刷新DPO COMET','刷新DPO减DPO','我的偏好','我的评价','DeepSeek COMET','条目ID','分组ID','模块','结构待审系统']])
        keys=['G_parent','deployment53_dpo','refreshed53_dpo','batch2_dpo','DS_01']
        put(si,f'A5:R{n+4}',[[i+1,r['source'],r['reference'],*[r['translations'][k] for k in keys],r['COMET']['deployment53_dpo'],r['COMET']['refreshed53_dpo'],None,None,None,r['COMET']['DS_01'],r['segment_id'],r['group_id'],r['module'],', '.join(k for k in keys if r['checks'][k]['syntax_review_flags'])] for i,r in enumerate(rs)])
        formulas(si,f'K5:K{n+4}',[[f'=J{i}-I{i}'] for i in range(5,n+5)])
        sheets[si]['tables']=[{'name':table,'range':f'A4:R{n+4}'}]
        sheets[si]['manual']=[{'range':f'L5:M{n+4}','validation':f'L5:L{n+4}','labels':['G750','53DPO','刷新DPO','旧44DPO','DeepSeek','并列','均需修改']}]
    diag_old=ROOT/'reports/deployment-error-greedy-diagnostic-v2-20261008'
    diag_new=ROOT/'reports/negative-refresh-greedy-diagnostic-20261008'
    ds, ss = read(diag_old/'semantic-review.json'), read(diag_new/'semantic-review.json')
    assert len(ds['rows'])==len(ss['rows'])==30
    oldout, newout=rows(diag_old/'generated-candidates.jsonl'),rows(diag_new/'generated-candidates.jsonl')
    mines=read(ROOT/'reports/deployment-error-mining-20261008/source-candidates.json');lookup={x['row']['segment_id']:x['row'] for x in mines}
    mineout=rows(ROOT/'reports/deployment-error-mining-20261008/generated-candidates.jsonl')
    sr={x['segment_id']:x for x in read(ROOT/'reports/deployment-error-mining-20261008/source-review.json')['rows']}
    selected=set(read(diag_old/'plan.json')['selected_into_new9'])
    title(4,'同30训练侧greedy：DPO与刷新DPO','9个原错误原DPO修复6／仍有3，刷新DPO修复7／仍有2；选择样本，非独立准确率。S/T人工评价。')
    put(4,'A4:T4',[['序号','英文原文','项目原译','原G750','旧44DPO','新53DPO','新刷新DPO','进入新9对','53DPO判断','刷新DPO判断','DPO原文依据','刷新DPO原文依据','刷新DPO仍有问题或不确定','条目ID','分组ID','曾参与6928SFT','DPO停止','刷新DPO停止','我的判断','我的评价']])
    dm=[]
    for i,(a,b,da,sa) in enumerate(zip(oldout,newout,ds['rows'],ss['rows']),1):
        id=a['segment_id']; assert b['segment_id']==da['segment_id']==sa['segment_id']==id
        source=lookup[id];prior=[next(x for x in mineout if x['segment_id']==id and x['arm']==key)['raw_text'] for key in ['G_parent','batch2_dpo']]
        dm.append([i,source['source'],source['target'],*prior,a['raw_text'],b['raw_text'],'是' if id in selected else '否',da['decision'],sa['decision'],da['reason_zh'],sa['reason_zh'],sa['remaining_error_or_uncertainty'],id,a['group_id'],sr[id]['already_in_6928_SFT'],a['stop_reason'],b['stop_reason'],None,None])
    put(4,'A5:T34',dm);sheets[4]['tables']=[{'name':'Refresh53GreedyDiagnostics','range':'A4:T34'}]
    sheets[4]['manual']=[{'range':'S5:T34','validation':'S5:S34','labels':['判断成立','需要游戏上下文','助手判断有误','均需修改']}]
    cases=read(REPORT/'selected-cases.json')['rows'];assert len(cases)==44
    title(5,'44条完整样例与助手观察','固定旧样例+新极端/结构线索，非随机总体样本；J/K人工评价，助手观察不是金标。')
    put(5,'A4:O4',[['序号','英文原文','项目参考','G750','同53DPO','刷新负例','DeepSeek第1轮','观察类别','助手原文依据','我的偏好','我的评价','范围','抽样原因','条目ID','刷新DPO减DPO COMET']])
    put(5,'A5:O48',[[i+1,r['source'],r['reference'],*[r['translations'][k] for k in ['G_parent','deployment53_dpo','refreshed53_dpo','DS_01']],n['observation_type'],n['observation_zh'],None,None,r['split'],r['selection_reason'],r['segment_id'],r['COMET']['refreshed53_dpo']-r['COMET']['deployment53_dpo']] for i,(r,n) in enumerate(zip(cases,reviewed['rows']))])
    sheets[5]['tables']=[{'name':'Refresh53Cases','range':'A4:O48'}]
    sheets[5]['manual']=[{'range':'J5:K48','validation':'J5:J48','labels':['G750','53DPO','刷新DPO','DeepSeek','并列','均需修改']}]
    sources=[REPORT/'independent-audit.json',REPORT/'summary.json',REPORT/'selected-cases.json',REPORT/'case-review.json',ROOT/'configs/negative_refresh_v2_20261008.json',oldrun/'logs/train_steps.jsonl',newrun/'logs/train_steps.jsonl',diag_old/'semantic-review.json',diag_new/'semantic-review.json',diag_old/'generated-candidates.jsonl',diag_new/'generated-candidates.jsonl',ROOT/'reports/deployment-error-mining-20261008/source-candidates.json',ROOT/'reports/deployment-error-mining-20261008/source-review.json',ROOT/'reports/deployment-error-mining-20261008/generated-candidates.jsonl']
    sources += [REPORT/(s+'.comparison.json') for s in ['dev200','regression300']]
    sources += [run/f'outputs/valid_step_{n:04}.json' for run in [oldrun,newrun] for n in [0,22,44]]
    p=QUEUE/'archive-data.json';assert not p.exists();p.write_text(json.dumps({'status':'SOURCE_BACKED_APPEND_DATA_PREPARED_NOT_WORKBOOK_COMMITTED','utc':datetime.now(timezone.utc).isoformat(),'sheets':sheets,'sources':[inventory(p) for p in sources],'new_manual_cells':1148,'actual_new500_evaluation_and_new30_刷新DPOdiagnostic':True,'manual_review_not_human_gold':True},ensure_ascii=False,indent=2)+'\n')
    print({'status':'ARCHIVE_DATA_PREPARED_NOT_COMMITTED','new_tabs':6,'new_manual_cells':1148})


if __name__ == '__main__': main()
