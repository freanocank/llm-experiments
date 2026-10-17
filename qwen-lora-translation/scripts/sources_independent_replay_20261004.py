"""Small reviewed Sources payload for the native final answer; no absolute paths or secrets."""
from independent_replay_support_20261004 import *

def main():
    summary=read(REPORT/'summary.json');audit=read(REPORT/'independent-audit.json');control=read(QUEUE/'control-reproduction-audit.json')
    assert audit['status']==control['status']=='PASS'
    rows=[]
    for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
        d=summary['splits'][split]
        for key,name in [('batch2_dpo','纯DPO'),('mixed','DPO＋独立原译回放')]:
            rows.append({'population':label,'system':name,**{m:d['metrics'][m][key] for m in ['COMET','BLEU','chrF']}})
        rows.append({'population':label,'system':'DeepSeek十轮均值',**{m:d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']}})
    receipt={'schemaVersion':1,'items':[{'id':'independent-replay-result','title':'独立原译回放的完整对照结果','queries':[{
        'id':'paired-full-population','source':{'label':'千问游戏翻译实验','executedAt':audit['utc'],
            'files':[{'label':n} for n in ['summary.json','independent-audit.json','control-reproduction-audit.json','review-and-isolation.json']],
            'metricDefinitions':[
                {'label':'COMET','definition':'COMET为冻结评分器在完整原文、参考和译文上的逐条分数均值，不是翻译正确率。'},
                {'label':'BLEU','definition':'BLEU使用同一项目参考译文，按中文分词设置计算完整语料级分数。'},
                {'label':'chrF','definition':'chrF使用字符六阶、词阶零和beta2计算完整语料级分数。'}],
            'filters':['开发集：固定200条。','暴露回归集：固定300条。','终点：44次更新，22步仅作训练诊断。'],
            'caveats':['开发和回归均已多次探索，不能当作新独立测试。','助手阅读和项目原译没有独立人工金标确认。','回放条件增加44条原译、1661监督token和计算量，不能单独归因于算法机制。','纯DPO精确复算后复用旧500条译文，不能计为新增随机重复。','超容量时保留全文并暂缺整个系统COMET，不能删行或截断后平均。','挑战100保持关闭，结果不能证明稳定全面超过DeepSeek。'],
            'evidenceFlow':[
                {'kind':'validation','title':'原始输出与对照复算','detail':f'混合条件500条新全文与{summary["actual_new_COMET_scores"]}个新COMET分数逐条核对。纯DPO44次更新loss/梯度范数及22/44步全部496个适配器、994个Adam状态张量精确重现。'},
                {'kind':'calculation','title':'配对比较','detail':'同条目按继承分组配对重采样2000次。与DeepSeek十轮均值比较时同时重采样轮次，报告差值与95%描述区间。'},
                {'kind':'validation','title':'训练数据隔离','detail':'44条独立回放与偏好44、开发200、暴露回归300的ID、分组和规范化原文交集均为空。'}]},
        'columns':[{'field':'population','label':'范围'},{'field':'system','label':'系统'},{'field':'COMET','label':'COMET'},{'field':'BLEU','label':'BLEU'},{'field':'chrF','label':'chrF'}],
        'rows':rows,'preview':{'kind':'aggregate','note':'完整200条与300条的系统汇总，非逐条人工正确率。','totalRows':6}}]}]}
    path=Path('/home/researcher/.codex/visualizations/2026/09/21/export-04/independent-replay-completed-20261004.json')
    save(path,receipt,exclusive=True);print(path)

if __name__=='__main__':main()
