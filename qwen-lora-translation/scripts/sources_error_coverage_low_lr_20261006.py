"""Approved compact result-only Sources payload, no paths or secrets."""
from error_coverage_low_lr_support_20261006 import *


def main():
    summary=read(REPORT/'summary.json');audit=read(REPORT/'independent-audit.json')
    assert audit['status']==read(REPORT/'high-low-equivalence-audit.json')['status']=='PASS'
    rows=[]
    for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
        d=summary['splits'][split]
        for key,name in [('expanded58_dpo','58对LR1e-6'),('lower_lr58_dpo','58对LR5e-7')]:
            rows.append({'population':label,'system':name,**{m:d['metrics'][m][key] for m in ['COMET','BLEU','chrF']}})
        rows.append({'population':label,'system':'DeepSeek十轮均值',**{m:d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']}})
    payload={'schemaVersion':1,'items':[{'id':'same58-half-lr','title':'同58对DPO的学习率对照','queries':[{'id':'full-populations','source':{
        'label':'千问游戏翻译实验','executedAt':audit['utc'],
        'files':[{'label':x} for x in ['summary.json','independent-audit.json','high-low-equivalence-audit.json','review-conclusion.json']],
        'metricDefinitions':[
            {'label':'COMET','definition':'COMET是同一冻结评分器对完整原文、参考与译文评分的平均值，不是翻译正确率。'},
            {'label':'BLEU','definition':'BLEU按中文分词设置，对完整语料和同一项目参考译文计算。'},
            {'label':'chrF','definition':'chrF对完整语料使用字符六阶、词阶零、beta2。'}],
        'filters':['开发集固定200条。','已暴露回归集固定300条。','两条件都固定44次更新，22步仅诊断。'],
        'caveats':['开发和回归均已反复探索，不是新独立测试。','项目参考和助手偏好判断不是独立人工金标。','两个条件只验证一个相同起点与样本顺序种子，不能证明稳定高分。','高率条件和DeepSeek十轮使用原冻结缓存，不能算新增随机重复。','挑战100正文保持封存，不能据此声称最终全面超过DeepSeek。','COMET已出现语义退化却加分的反例，所有评分保留并结合逐条分析。'],
        'evidenceFlow':[
            {'kind':'validation','title':'比较条件','detail':'同58原始数据、88样本曝光、7557chosen和7312rejected token、44组更新、G750与58固定参考常量完全一致；初始损失、样本输出和未裁剪梯度范数一致。仅学习率从1e-6减到5e-7。'},
            {'kind':'calculation','title':'质量差值','detail':'同条目继承分组配对重采样2000次；与DeepSeek十轮均值比较还重采样轮次。报告95%描述区间，保留全部译文与失败。'},
            {'kind':'validation','title':'评分与来源','detail':'500条新完整译文、ID、原文/参考及逐条全文COMET对应关系核验；全部语料指标与区间复算、三个重采样抽签交叉检查；原缓存逐条不变。'}]},
        'columns':[{'field':'population','label':'范围'},{'field':'system','label':'系统'},{'field':'COMET','label':'COMET'},{'field':'BLEU','label':'BLEU'},{'field':'chrF','label':'chrF'}],
        'rows':rows,'preview':{'kind':'aggregate','note':'完整200与300条的系统汇总；不代表逐条人工准确率。','totalRows':6}}]}]}
    p=Path('/home/researcher/.codex/visualizations/2026/09/21/export-04/error-coverage-low-lr-20261006.json')
    save(p,payload,exclusive=True);print(p)


if __name__=='__main__':main()
