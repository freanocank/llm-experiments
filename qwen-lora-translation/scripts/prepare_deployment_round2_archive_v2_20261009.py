"""Prepare source-backed spreadsheet append content; does not edit the workbook."""
from pathlib import Path
import ast
import json
import hashlib
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/deployment-round2-v2-queue-20261008'
REPORT = ROOT / 'reports/deployment-round2-v2-20261008'


def read(p): return json.loads(p.read_text())
def rows(p): return [json.loads(x) for x in p.read_text().splitlines()]
def inventory(p):
    b = p.read_bytes()
    return {'path': str(p), 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}


def main():
    audit = read(REPORT / 'independent-audit.json')
    assert audit['status'] == 'PASS' and inventory(REPORT/'summary.json')['sha256'] == audit['summary']['sha256']
    reviewed = read(REPORT/'case-review.json')
    assert len(reviewed['rows']) == 49 and all(x['full_source_reference_original53_and_new61_actually_read'] for x in reviewed['rows'])
    summary, cfg = read(REPORT/'summary.json'), read(ROOT/'configs/deployment_round2_v2_20261008.json')
    names = ['部署扩容结果', '部署扩容训练', '部署扩容开发逐条', '部署扩容回归逐条', '部署扩容诊断', '部署扩容案例', '部署扩容训练数据', '第二批原译复核']
    sheets = [{'name': name, 'values': [], 'formulas': [], 'tables': [], 'manual': []} for name in names]

    def put(si, address, matrix): sheets[si]['values'].append({'range': address, 'values': matrix})
    def formulas(si, address, matrix): sheets[si]['formulas'].append({'range': address, 'formulas': matrix})
    def title(si, t, sub): put(si, 'A1', [[t]]); put(si, 'A2', [[sub]])

    title(0, '原53对加8条真实部署错误：61对DPO', '同G750／LR1e-6／44更新88曝光；原53逐字保留，新增8对；重复频率与token预算不同。')
    systems = ['G_parent','batch2_dpo','deployment53_sft','refreshed53_dpo','deployment53_dpo','deployment61_dpo']
    labels = ['冻结G750','旧44对DPO','同53原译SFT','刷新2负例DPO','部署53对DPO','新61对DPO']
    for split, start in [('dev200',4),('regression300',18)]:
        d = summary['splits'][split]
        put(0, f'A{start}:H{start}', [[('开发200条' if split == 'dev200' else '已暴露回归300条'),'COMET','BLEU','chrF','长度截止','空输出','结构待审','变量重复']])
        put(0, f'A{start+1}:H{start+6}', [[label,*[d['metrics'][m][key] for m in ['COMET','BLEU','chrF']],*[d['diagnostics'][key][m] for m in ['caps','empty','syntax_review_candidates','large_dynamic_repetition']]] for key,label in zip(systems,labels)])
        put(0, f'A{start+7}:H{start+7}', [['DeepSeek十轮均值',*[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']],None,None,None,None]])
    put(0, 'A30', [['开发既定门槛：未通过。BLEU低于G750起点，44步固定末点不晋级。']])
    put(0, 'A31', [['本轮500条均正常EOS，无空译、上限截止或大规模动态重复；回归三指标较原53点值下降；全部区间跨零。']])
    put(0, 'A32', [['历史G750整组COMET空白因超容量，不是零分或本轮漏评。']])
    put(0, 'A34:F34', [['范围','比较','指标','差值','95%下限','95%上限']])
    contrasts = [('deployment61_dpo_minus_deployment53_dpo','新61DPO−同53DPO'),('deployment61_dpo_minus_deployment53_sft','新61DPO−同53SFT'),('deployment61_dpo_minus_G_parent','新61DPO−G750'),('deployment61_dpo_minus_DeepSeek10','新61DPO−DeepSeek')]
    intervalrows = []
    for split in ['dev200','regression300']:
        for key, label in contrasts:
            for metric in ['COMET','BLEU','chrF']:
                x = summary['splits'][split]['comparisons'][metric]['pairs'][key]
                intervalrows.append([('开发' if split == 'dev200' else '暴露回归'),label,metric,x['delta'],*(x['ci95'] or [None,None])])
    put(0,'A35:F58',intervalrows)
    notes = ['原G750重起；61条原译／LR1e-6／beta.1／44更新88曝光；原53不改，新增8对。', '新8来自7个G750负例和1个旧44DPO负例。原译7961、负例7788 token，旧53为7731/7533，非等算力。', '开发BLEU低于G750；相对原53回归三指标点值下降，所有差区间跨零，不晋级。', '四单对／三平均梯度／有限性／重载重置／首更新与最终200验证实际通过，44固定22只诊断。', '500条全文token独立审计PASS，输出均EOS、无cap空译或大规模重复，结构问题保留。', '开发和300回归已反复探索，非独立确认；DeepSeek十轮缓存不变，challenge正文封存。', '49例完整原文／参考／原53与新61实际阅读；其他系统全文保留，不冒称全重读。', '同27训练侧greedy：8目标错误3消失5仍在；其中神名G750本来正确，非3个新增能力。', '求见方向、未来末日、印章工具、凡人与人类、禁止靠岸仍错；狼被熊阻止与侍从性别修复。', '人工列：开发/回归L-M、诊断Q-R、案例J-K、训练数据L-M、原译复核J-K。', 'Metal I/J十进制GB，AI/AJ转GiB；含技术探针，柱图0–48GiB。旧132页214图及评价保留。', '新增8曝光10次，原53曝光78次；误差覆盖增加没有整体收益，下一方向先诊断目标与生成的差距。']
    for i, note in enumerate(notes, 62): put(0, f'A{i}', [[note]])
    title(1,'原53与新61的DPO训练轨迹','六张可编辑图；两组均DPO，原生验证口径一致。')
    put(1,'A4:W4', [['更新步','新61DPO原译token','DPO目标损失','新61DPO目标损失','DPO梯度范数','新61DPO梯度范数','DPO更新秒','新61DPO更新秒','DPO峰值GB','新61DPO峰值GB','DPO原译token','新61DPO原译token','DPO9步均值','新61DPO9步均值','DPO累计秒','新61DPO累计秒','DPO累计原译token','新61DPO累计原译token','验证节点','DPO验证loss','新61DPO验证loss','新61DPO优化负例token','DPO优化负例token']])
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
    put(1,'AI4:AJ4',[['DPO峰值 GiB','新61DPO峰值 GiB']])
    for si, split, n, table in [(2,'dev200',200,'Coverage61Dev'),(3,'regression300',300,'Coverage61Reg')]:
        rs=read(REPORT/(split+'.comparison.json')); assert len(rs)==n
        title(si,('部署扩容开发逐条' if si==2 else '部署扩容暴露回归逐条'),'L列选偏好，M列写评价；完整原文和各系统实际译文保留。')
        put(si,'A4:R4',[['序号','英文原文','项目参考','G750','同53DPO','部署扩容','旧44DPO','DeepSeek第1轮','53DPO COMET','新61DPO COMET','新61DPO减DPO','我的偏好','我的评价','DeepSeek COMET','条目ID','分组ID','模块','结构待审系统']])
        keys=['G_parent','deployment53_dpo','deployment61_dpo','batch2_dpo','DS_01']
        put(si,f'A5:R{n+4}',[[i+1,r['source'],r['reference'],*[r['translations'][k] for k in keys],r['COMET']['deployment53_dpo'],r['COMET']['deployment61_dpo'],None,None,None,r['COMET']['DS_01'],r['segment_id'],r['group_id'],r['module'],', '.join(k for k in keys if r['checks'][k]['syntax_review_flags'])] for i,r in enumerate(rs)])
        formulas(si,f'K5:K{n+4}',[[f'=J{i}-I{i}'] for i in range(5,n+5)])
        sheets[si]['tables']=[{'name':table,'range':f'A4:R{n+4}'}]
        sheets[si]['manual']=[{'range':f'L5:M{n+4}','validation':f'L5:L{n+4}','labels':['G750','53DPO','新61DPO','旧44DPO','DeepSeek','并列','均需修改']}]
    mine=ROOT/'reports/deployment-error-mining-round2-20261008'
    diag=ROOT/'reports/deployment-round2-greedy-diagnostic-v2-20261008'
    assert read(diag/'independent-token-audit.json')['status']=='PASS'
    original=read(mine/'source-candidates.json');lookup={x['row']['segment_id']:x['row'] for x in original}
    sr={x['segment_id']:x for x in read(mine/'source-review.json')['rows']}
    prior={(x['segment_id'],x['arm']):x for x in rows(mine/'generated-candidates.jsonl')}
    newout=rows(diag/'generated-candidates.jsonl');ds=read(diag/'semantic-review.json')['rows']
    assert len(newout)==len(ds)==27
    title(4,'同27训练侧greedy机制诊断','8个特定错误3消失5仍在；神名原G750已正确，非3个新学会。选择样本，不是独立准确率。Q/R人工评价。')
    put(4,'A4:R4',[['序号','英文原文','项目原译','原G750','旧44DPO','新61DPO','进入新8对','特定错误判断','完整原文依据与残余问题','条目ID','分组ID','曾参与6928SFT','原G停止','旧44停止','新61停止','原译准入依据','我的判断','我的评价']])
    dm=[]
    for i,(a,n) in enumerate(zip(newout,ds),1):
        sid=a['segment_id'];assert sid==n['segment_id'];source=lookup[sid];g=prior[(sid,'G_parent')];b=prior[(sid,'batch2_dpo')]
        dm.append([i,source['source'],source['target'],g['raw_text'],b['raw_text'],a['raw_text'],'是' if n['selected_into_new8'] else '否',n['decision'],n['reason_zh'],sid,a['group_id'],sr[sid]['already_in_6928_SFT'],g['stop_reason'],b['stop_reason'],a['stop_reason'],sr[sid]['reason_zh'],None,None])
    put(4,'A5:R31',dm);sheets[4]['tables']=[{'name':'Coverage61GreedyDiagnostics','range':'A4:R31'}]
    sheets[4]['manual']=[{'range':'Q5:R31','validation':'Q5:Q31','labels':['判断成立','需要游戏上下文','助手判断有误','均需修改']}]
    cases=read(REPORT/'selected-cases.json')['rows'];assert len(cases)==49
    title(5,'49条完整样例与助手观察','固定旧44例＋新极端／全部结构线索；本轮实际读原文、参考、原53和新61；J/K人工评价。')
    put(5,'A4:O4',[['序号','英文原文','项目参考','G750','同53DPO','新61DPO','DeepSeek第1轮','观察类别','助手原文依据','我的偏好','我的评价','范围','抽样原因','条目ID','新61减原53 COMET']])
    put(5,'A5:O53',[[i+1,r['source'],r['reference'],*[r['translations'][k] for k in ['G_parent','deployment53_dpo','deployment61_dpo','DS_01']],n['observation_type'],n['observation_zh'],None,None,r['split'],r['selection_reason'],r['segment_id'],r['COMET']['deployment61_dpo']-r['COMET']['deployment53_dpo']] for i,(r,n) in enumerate(zip(cases,reviewed['rows']))])
    sheets[5]['tables']=[{'name':'Coverage61Cases','range':'A4:O53'}]
    sheets[5]['manual']=[{'range':'J5:K53','validation':'J5:J53','labels':['G750','53DPO','新61DPO','DeepSeek','并列','均需修改']}]
    data=ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008'
    pairs=read(data/'preference-pairs.json');order=read(data/'training-order.json')
    from collections import Counter
    exposures=Counter(x['segment_id'] for step in new for x in step['samples'])
    assert len(pairs)==61 and sum(exposures.values())==88
    title(6,'实际61对训练数据：原53逐字保留＋新8','原译和真实完整负例均不改写；助手筛选非人工金标。曝光合计88；L/M人工评价。')
    put(6,'A4:M4',[['序号','英文原文','原项目译文（chosen）','真实模型全文（rejected）','保留依据','来源批次','负例来源','实际曝光次数','条目ID','分组ID','chosen/rejected token数','我的判断','我的评价']])
    pm=[]
    for i,r in enumerate(pairs,1):
        reason=r['review_reason'] if 'review_reason' in r else r['review']['reason_zh']
        provenance=r['rejected_provenance'] if 'rejected_provenance' in r else f"{r['negative_arm']} / output {r['negative_index']}"
        pm.append([i,r['source'],r['project_target'],r['rejected_candidate'],reason,r['coverage_origin'],str(provenance),exposures[r['segment_id']],r['segment_id'],r['group_id'],f"{r['chosen_target_tokens']}/{r['rejected_target_tokens']}",None,None])
    put(6,'A5:M65',pm);sheets[6]['tables']=[{'name':'Coverage61ActualPairs','range':'A4:M65'}]
    sheets[6]['manual']=[{'range':'L5:M65','validation':'L5:L65','labels':['可保留','需游戏上下文','原译有误','负例判断有误']}]
    title(7,'第二批64条原译准入复核','27进入生成、37隔离；全部原文和原译保留不改写，助手判断不作项目金标；J/K人工评价。')
    put(7,'A4:K4',[['序号','英文原文','未改写项目译文','准入判断','具体依据','是否参加6928SFT','英文词数','条目ID','分组ID','我的判断','我的评价']])
    sm=[]
    for i,c in enumerate(original,1):
        r=c['row'];n=sr[r['segment_id']];sm.append([i,r['source'],r['target'],n['decision'],n['reason_zh'],n['already_in_6928_SFT'],n['source_words'],r['segment_id'],n['group_id'],None,None])
    put(7,'A5:K68',sm);sheets[7]['tables']=[{'name':'Round2SourceReview64','range':'A4:K68'}]
    sheets[7]['manual']=[{'range':'J5:K68','validation':'J5:J68','labels':['判断成立','需要游戏上下文','助手判断有误']}]
    sources=[REPORT/f for f in ['independent-audit.json','summary.json','selected-cases.json','case-review.json','figure-visual-check.json','dev200.comparison.json','regression300.comparison.json']]
    sources += [ROOT/'configs/deployment_round2_v2_20261008.json',oldrun/'logs/train_steps.jsonl',newrun/'logs/train_steps.jsonl']
    sources += [diag/f for f in ['semantic-review.json','generated-candidates.jsonl','independent-token-audit.json']]
    sources += [mine/f for f in ['source-candidates.json','source-review.json','generated-candidates.jsonl','accepted-candidates.json']]
    sources += [data/'preference-pairs.json',data/'training-order.json']
    sources += [run/f'outputs/valid_step_{n:04}.json' for run in [oldrun,newrun] for n in [0,22,44]]
    # Every full comparison system is retained here; extended cached systems remain in prior sheets and comparison JSON.
    p=QUEUE/'archive-data.json';assert not p.exists();p.write_text(json.dumps({'status':'SOURCE_BACKED_APPEND_DATA_PREPARED_NOT_WORKBOOK_COMMITTED','utc':datetime.now(timezone.utc).isoformat(),'sheets':sheets,'sources':[inventory(p) for p in sources],'new_manual_cells':1502,'actual_new500_evaluation_and_new27_diagnostic':True,'manual_review_not_human_gold':True},ensure_ascii=False,indent=2)+'\n')
    print({'status':'ARCHIVE_DATA_PREPARED_NOT_COMMITTED','new_tabs':8,'new_manual_cells':1502})


if __name__ == '__main__': main()
