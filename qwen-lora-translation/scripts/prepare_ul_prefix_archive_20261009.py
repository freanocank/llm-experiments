"""Interpret the four actually read cases, preserving complete frozen texts."""
from pathlib import Path
import json, hashlib, datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/ul-prefix-coverage-20261009'
def read(p):return json.loads(Path(p).read_text())
def item(p):return {'path':str(p),'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest()}
def save(p,d):
    with Path(p).open('x') as f:f.write(json.dumps(d,ensure_ascii=False,indent=2)+'\n')

result=read(Q/'result.json');audit=read(Q/'independent-audit.json')
assert audit['status']=='PASS' and item(Q/'result.json')['sha256']==audit['result_sha256']
notes=[
 '凡人仍缩为人类。原“现在是”变为“现在已成为”，错误token仍是“的人类”；完整前缀不同，公共起始3 token。这只说明两次条件输入不同。',
 '已经到来仍无原文依据。原负例和实际生成在该错误之前22个回答token及prompt完全相同，错误两token也相同。不能用前缀没覆盖解释这一例。实际输出还丢失AltPriestTermPlural动态字段，另保留为退化。',
 '实际用仆人替代侍女，字面目标不再出现。这一变化在UL前已发生，是保留控制，不是本轮新增修复；不为其虚构错误位置或新负例。',
 '未获许可仍误作没来得及。先前地名和首句改写导致前缀不同；受罚词元仍是“还没来得及”。实际输出把“退去的不是水”改成“这里没有水”，也不能当整体改善。'
]
interpretation={'status':'ALL_FOUR_FULL_TEXTS_ACTUALLY_READ','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'rows':[{'segment_id':r['segment_id'],'finding':n,'human_gold':False} for r,n in zip(result['rows'],notes)],
 'conclusion':'Two persistent errors occur under changed prefixes; one persists under the exact trained prefix. Mismatch cannot be a complete explanation or causal proof.',
 'next_bounded_direction':'Only replace the UL conditioning sequences for the two mismatched cases with their already cached genuine outputs; preserve DPO61, all four masks by meaning, alpha and budget. Register separately before execution.',
 'forbidden_inferences':['No new accuracy estimate','No prefix-mismatch causality','No newly generated or rewritten reference','No automatic alpha or epoch increase']}
save(Q/'interpretation.json',interpretation)
headers=['条目ID','错误核心','原前缀token','现前缀token','共同起始token','完整前缀相同','错误词元相同','实际出现次数','原覆盖文本','现覆盖文本','核查解释','人工判定','人工备注']
rows=[];case_rows=[];chart=[['错误核心','原负例前缀','实际生成前缀','共同起始前缀']]
for r,note in zip(result['rows'],notes):
 old=r['original_masked_occurrence'];actual=r['actual_all_occurrences'];assert len(actual)<=1
 new=actual[0] if actual else None
 rows.append([r['segment_id'],r['core_text'],len(old['prefix_ids']),len(new['prefix_ids']) if new else None,
  new['answer_prefix_common_token_count'] if new else None,('是' if new['answer_prefix_ids_equal'] else '否') if new else '不适用',
  ('是' if new['masked_token_ids_equal'] else '否') if new else '不适用',len(actual),old['covered_text'],new['covered_text'] if new else '未出现',note,'',''])
 case_rows.append([r['segment_id'],r['source'],r['project_target'],r['original_negative'],r['actual_output'],old['prefix_text'],
  new['prefix_text'] if new else '目标未出现；没有对应错误前缀',note,
  '保留原始token边界携带字；未重新分词替代生成token。'+('覆盖“'+new['covered_text']+'”。' if new else '不虚构token位置。'),'',''])
 if new:chart.append([r['core_text'],len(old['prefix_ids']),len(new['prefix_ids']),new['answer_prefix_common_token_count']])
data={'result_headers':headers,'rows':rows,'case_headers':['条目ID','英文原文','项目原译','原完整负例','UL44实际完整输出','原错误前缀','现错误前缀','复核解释','边界与限制','人工判定','人工备注'],
 'case_rows':case_rows,'chart':chart,
 'notes':['同四条训练侧案例：3处错误核心仍出现，1条未出现。字面消失不等于全句正确，也不是独立准确率。',
  '3处错误词元全部相同；1处完整前缀相同，2处不同。“已经到来”是同前缀仍错的反例。',
  '图仅列实际出现的3处。侍女未出现保留在表中，不把缺失上下文画成0。单位为回答token，不含共同prompt。',
  '全部原文、原译、负例和输出逐字保留。零模型加载、零GPU、零更新、零新生成或评分。',
  '后续只登记两处真实UL上下文刷新小试，不提高alpha或轮数。它不能证明所有问题来自上下文。'],
 'sources':[item(Q/x) for x in ['plan.json','inputs.json','result.json','independent-audit.json','full-review.json','interpretation.json']]}
save(Q/'archive-data.json',data)
plt.rcParams['font.family']='Arial Unicode MS'
fig,ax=plt.subplots(figsize=(9.2,4.5));x=np.arange(3);width=.24
for j,(label,color) in enumerate(zip(chart[0][1:],['#2D5278','#B4872A','#6B8F7A'])):
 values=[r[j+1] for r in chart[1:]];b=ax.bar(x+(j-1)*width,values,width,label=label,color=color);ax.bar_label(b,padding=3,fontsize=10)
ax.set_xticks(x,[r[0] for r in chart[1:]]);ax.set_ylabel('回答前缀 token 数');ax.set_ylim(0,60)
ax.set_title('错误之前的真实词元前缀');ax.legend(frameon=False,loc='upper left');ax.spines[['top','right']].set_visible(False)
fig.text(.5,.015,'侍女未出现，未绘制虚构的0值；不同前缀不证明因果。',ha='center',fontsize=10);fig.tight_layout(rect=(0,.05,1,1))
fig.savefig(Q/'prefix_lengths.png',dpi=160);fig.savefig(Q/'prefix_lengths.svg');plt.close(fig)
print(json.dumps({'four_full_cases_reviewed':4,'rows':4,'charts':1,'human_cells':16}))
