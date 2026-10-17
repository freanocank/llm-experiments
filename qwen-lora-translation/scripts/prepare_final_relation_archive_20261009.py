from final_relation_support_20261009 import *
import json
R=ROOT/'reports/final-relation-sft-evaluation-v2-20261009';D=ROOT/'reports/final-relation-greedy-20261009';K='relation14_sft'
def main():
 assert read(QUEUE/'full500-independent-audit.json')['status']=='PASS'
 rev=read(R/'semantic-review.json');dr=read(D/'semantic-review.json');assert len(rev['rows'])==24 and len(dr['rows'])==27
 sr=read(ROOT/'reports/relation-family-coverage-20261009/semantic-review.json');assert len(sr['rows'])==31
 review={r['segment_id']:r['assistant_review'] for r in rev['rows']};diagrevs={r['segment_id']:r for r in dr['rows']}
 ss={s:read(R/f'{s}.summary.json') for s in ['dev200','regression300']}
 summary=[]
 for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
  s=ss[split]
  for key,name in [('G_parent','G750起点'),(K,'最后关系14 SFT'),('batch2_dpo','冻结44对DPO'),('DS10','DeepSeek十轮均值')]:
   vals=[s['comparisons'][m]['DeepSeek10_mean'] if key=='DS10' else s['metrics'][m][key] for m in ['COMET','BLEU','chrF']]
   note='既有缓存，未重跑' if key!=K else '本轮固定7步；不晋级'
   if split=='regression300' and key in ['G_parent',K]:note='COMET整组缺失；同一重复输出达512上限；BLEU/chrF用完整300条'
   summary.append([label,name,*vals,None,None,note])
 order=read(PACKAGE/'training-order.json')['groups'];loc={sid:i for i,g in enumerate(order,1) for sid in g};tokens={r['segment_id']:r for r in read(PACKAGE/'tokens.json')}
 data=[]
 for r in sr['rows']:
  sid=r['segment_id'];tok=tokens.get(sid)
  data.append([sid,r['family'],r['source'],r['project_target'],r['decision'],r['reason'],loc.get(sid),tok['target_tokens'] if tok else None,r['group_id'],'\n'.join(r['training_memberships']),json.dumps(r['original_record'],ensure_ascii=False),json.dumps(tok,ensure_ascii=False) if tok else '', '', ''])
 comparisons=[];cases=[]
 for split in ss:
  rows=read(R/f'{split}.comparison.json');raw={r['segment_id']:r for r in read_jsonl(generation_path('sft',7,split))}
  for r in rows:
   sid=r['segment_id'];g=raw[sid]
   comparisons.append([split,sid,r['source'],r['reference'],*[r['translations'][k] for k in ['G_parent',K,'batch2_dpo','DS_01']],*[r['COMET'][k] for k in ['G_parent',K,'batch2_dpo','DS_01']],'','',g['stop_reason'],json.dumps(g['generated_token_ids']),str(generation_path('sft',7,split)),review.get(sid,'未作逐条语义复核；保留全文供人工评价')])
 for r in read(R/'selected-cases.json')['rows']:
  cases.append([r['split'],r['segment_id'],r['source'],r['reference'],*[r['translations'][k] for k in ['G_parent',K,'batch2_dpo','DS_01']],json.dumps({k:r['COMET'][k] for k in ['G_parent',K,'batch2_dpo','DS_01']}),' / '.join(r['selection_reason']),review[r['segment_id']],'助手全文复核；非人工金标','',''])
 diagnostics=[]
 for r in read(D/'comparison.json')['rows']:
  diagnostics.append([r['segment_id'],r['source'],r['reference'],r['outputs']['G_parent']['raw_text'],r['outputs']['batch2_dpo']['raw_text'],r['outputs'][K]['raw_text'],diagrevs[r['segment_id']]['assistant_review'],'','',json.dumps({k:v['generated_token_ids'] for k,v in r['outputs'].items()}),r['outputs'][K]['stop_reason'],diagrevs[r['segment_id']]['target_result']])
 sheets=[dict(name='最后一轮结果',title='最后一轮｜未形成可靠整体提升',subtitle='定时已关闭。本轮从G750使用14条原项目译文训练7步；完整开发200 + 已暴露回归300。两集合均非独立测试。',headers=['集合','系统','COMET','BLEU','chrF','ΔCOMET vs G750','ΔBLEU vs G750','说明'],rows=summary,widths=[20,26,17,17,17,22,22,88],formats={'C':'0.000000','D':'0.0000','E':'0.0000'}),
 dict(name='最后一轮数据',title='原文覆盖复核与最后14条训练',subtitle='31候选全部复核：14保留、7误命中、10隔离；保留项目原译，不改写、不作为人工金标。仅14保留条目参与一遍训练。',headers=['词条ID','检索类别','完整原文','未改写项目译文','助手筛选','完整理由','实际更新步','监督token','分组ID','训练来源','原字典全文JSON','实际训练tokenJSON','人工判定','人工备注'],rows=data,widths=[34,26,110,100,20,82,14,16,34,50,120,110,18,65],manual_columns=['M','N']),
 dict(name='最后一轮500对照',title='完整500条｜逐项对照与人工评价',subtitle='DS_01是十轮中固定第一轮展示；全部十轮缓存仍保留。回归新模型/G750的COMET全列为空：1条超容量导致整组不可评分，不是0分。完整重复与cap照留。',headers=['集合','词条ID','完整原文','项目参考译文','G750全文','最后14 SFT全文','44DPO全文','DeepSeek第1轮全文','G750 COMET','本轮COMET','44DPO COMET','DS01 COMET','人工判定','人工备注','本轮停止原因','本轮实际token IDs','原始输出来源','助手已读案例意见'],rows=comparisons,widths=[22,34,110,100,120,120,120,120,17,17,17,17,18,65,20,120,80,95],formats={c:'0.000000' for c in ['I','J','K','L']},manual_columns=['M','N']),
 dict(name='最后一轮案例',title='24条全文复核｜保留改善与反例',subtitle='开发按固定COMET极端/随机及结构候选；回归COMET不可用，保留固定随机及全部结构候选，不编造COMET排名。四系统全文已读；助手意见不等于人工金标。',headers=['集合','词条ID','完整原文','参考全文','G750全文','最后14 SFT全文','44DPO全文','DS01全文','COMET原值JSON','入选依据','助手复核意见','性质','人工判定','人工备注'],rows=cases,widths=[22,34,110,100,120,120,120,120,70,55,100,24,18,65],manual_columns=['M','N']),
 dict(name='最后一轮27诊断',title='27条训练侧探针｜不作独立准确率',subtitle='同27旧训练侧词条不进入新14；27本轮+54旧缓存全文已读，全部EOS。8个旧目标仍7处有错，神名1处维持原本正确；0新增目标修复。',headers=['词条ID','完整原文','项目参考','G750全文','44DPO全文','最后14 SFT全文','助手复核意见','人工判定','人工备注','三系统原始token IDs','本轮停止','旧目标判定'],rows=diagnostics,widths=[34,110,100,110,110,110,100,18,65,125,20,40],manual_columns=['H','I'])]
 logs=read_jsonl(ROOT/'runs/2026-10-09_final_relation_sft_01/logs/train_steps.jsonl');res=read(ROOT/'runs/2026-10-09_final_relation_sft_01/outputs/result.json');vl=read(ROOT/'runs/2026-10-09_final_relation_sft_01/outputs/valid_step_0007.json');validtokens=sum(r['target_tokens'] for r in vl['rows'])
 sources=[PROTOCOL,QUEUE/'full500-independent-audit.json',QUEUE/'evaluation-recovery-v2-plan.json',ROOT/'reports/relation-family-coverage-20261009/semantic-review.json',R/'semantic-review.json',R/'selected-cases.json',D/'comparison.json',D/'semantic-review.json',D/'independent-token-audit.json',PACKAGE/'tokens.json',PACKAGE/'training-order.json',ROOT/'runs/2026-10-09_final_relation_sft_01/outputs/result.json',ROOT/'runs/2026-10-09_final_relation_sft_01/logs/train_steps.jsonl']+[R/f'{s}.{x}.json' for s in ss for x in ['comparison','summary']]
 out=dict(review_complete=True,sources=[item(p) for p in sources],sheets=sheets,conclusion='不晋级、不再开下一轮。开发三项对G750点值微升，但差值区间跨零；回归BLEU近乎持平、chrF微降，重复失控未修复。没有全面或稳定超过DeepSeek的证据。',training_headers=['更新步','本批参考NLL','裁剪前梯度范数','监督token','更新秒','累计Metal峰值GiB','学习率'],training=[[x['step'],x['loss'],x['gradient_norm_before_clip'],x['chosen_tokens'],x['seconds'],x['peak_metal_GiB'],x['learning_rate']] for x in logs],validation=[[0,res['initial_valid_loss'],validtokens],[7,res['final_valid_loss'],validtokens]],manual_cells=sum(2*len(s['rows']) for s in sheets[1:]),notes=[
'预算：14条/14组、仅一遍、batch2、7次更新、484监督token。rank16/全32层/scale20/LR1e-6/freshAdam。固定7步，不按结果挑点。',
'样本与预算不同于旧53/61试验，不作严格隔离数据覆盖的因果推断。完整技术探针、保存重载、首步全LoRA/Adam复算与全文审计已通过。',
'开发ΔCOMET +0.000471，95%描述区间[-0.000693,+0.001613]；ΔBLEU +0.0139、ΔchrF +0.0913，三项区间均跨零。',
'回归ΔBLEU +0.0084、ΔchrF -0.0550，区间跨零。新模型和G750同条重复至512上限；完整MT为881 COMET token，原生容量510。',
'未通过截断、删条、299条子集或任意罚分补齐COMET。新模型整组300 COMET缺失；BLEU/chrF完整300。原失败日志和两次审计环境失败保留。',
'开发临时候选决定在回归生成之前冻结；回归后不晋级。病例：牛头人教派/氏族方向倒置虽COMET升；27诊断新增把祭司处理者改自己。',
'本轮所有500生成、原始token/停止与分数链接核验；24案例四系统全文、27探针三系统全文已读。未称全500语义逐条审完。',
'原主表、全部历史曲线、失败结果和人工评价保留。主表M/N及诊断H/I可填新评价；助手意见不是人工金标。',
'定时automation-2已删除；本轮之后不再启动训练/标注/自动跟进。最终challenge正文未打开，无新API费用。'])
 save(QUEUE/'archive-data.json',out,exclusive=True);print(json.dumps(dict(sheets=5,rows=[len(s['rows']) for s in sheets],manual=out['manual_cells'])))
if __name__=='__main__':main()
