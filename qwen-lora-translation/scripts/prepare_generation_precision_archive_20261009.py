"""Prepare audited numeric tables and actual full-text interpretation for archival."""
from pathlib import Path
import hashlib,json
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/generation-precision-path-20261009'
def read(p):return json.loads(Path(p).read_text())
def item(p):return {'path':str(p.resolve()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
 with p.open('x') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
notes=[
 '变化落在宠物排名、心爱的/可爱的及中最等处；没有在固定求见方向错误处直接翻转。此前分支变化可能影响后续自由生成，现阶段不能判定修复。',
 '唱出/唱起及讲述/讲述了的词法或分词选择变化。狼被熊阻止的关系仍为原本已保留正确控制，不能计为新学会。',
 '四条件完整100token含EOS全部一致。动态性别仆人继续为旧正确控制；动作表达仍须单独判断，0翻转不代表整句无问题。',
 '三替代条件首次翻转都在已经到来之后；固定前缀上这处虚增仍为首选。后续许多/众多、标点、来/来来及留给/留变化，不能当末日语义修复。',
 '变化为随着/越、当你/都在，处在印章论元错误之前。固定错误封存表达未直接改变，但自由生成受前文影响未知，不能把语法变动当修复。',
 '四条件在人类错误处保持相同首选，首次变化到42token才出现；变化在但/但他们及他们/他们的。不能把训练改善不显著简单归咎于该词的精度翻转。',
 '原生关TF32仅在末段引号/残兵附近变动，没来得及仍保持；FP32在Soulrest译名处先翻转，后续固定前缀的变化不能当自由译文。残兵接败可能更糟，保留风险。',
 '四条件95token含EOS全相同。莫拉格神名是既有正确控制，但信徒的路被牺牲仍错；同样不能把0翻转当整句正确。']
plan=read(Q/'plan.json');audit=read(Q/'independent-audit-v2.json');assert audit['status']=='PASS';review=read(Q/'review-inputs.json')['rows']
assert len(review)==len(notes)==8
interpretation={'status':'ALL8_FULL_SOURCE_REFERENCE_CAPTURED_OUTPUT_AND_ALL_CONDITION_CHANGES_ACTUALLY_READ','utc':datetime.now(timezone.utc).isoformat(),'rows':[{'segment_id':r['segment_id'],'assistant_review':n,'fulltext_actually_read':True,'human_gold':False} for r,n in zip(review,notes)],'main_conclusion':'数值路径确实会改变少量选词，但本组不能支持精度是语义顽固错误的统一原因。人类、已经到来在所有固定前缀比较中仍首选。','next_direction':'先登记同27完整自由生成的2x2精度小试，复用native/TF32=1既有缓存，其余3条件共81新输出；先看完整语义，不改历史公平比较或直接训练。'}
save(Q/'interpretation.json',interpretation)
metrics=[];tokens=[];sources=[Q/'plan.json',Q/'inputs.json',Q/'independent-audit-v2.json',Q/'review-inputs.json',Q/'interpretation.json',Q/'audit-repair-v2.json',Q/'margin-audit-failure-diagnosis.json']
summary=[]
for c in plan['conditions']:
 key=c['key'];complete=read(Q/key/'complete.json');sources.append(Q/key/'complete.json');val=audit['conditions'][key]
 summary.append([key,c['promote_fp32'],int(c['MLX_ENABLE_TF32']),8,874,val['argmax_disagreements'],val['argmax_disagreements']/874,val['sequences_with_disagreements'],complete['peak_metal_GiB'],complete['seconds']])
 for index,r in enumerate(review):
  p=Q/key/(r['segment_id']+'.json');x=read(p);sources.append(p)
  metrics.append([r['segment_id'],key,len(x['positions']),x['argmax_disagreements'],x['first_argmax_disagreement'],min(z['top2_logit_margin'] for z in x['positions']),x['seconds'],x['peak_metal_GiB'],notes[index],None,None])
  for z in x['positions']:tokens.append([r['segment_id'],key,z['position'],z['captured_token_id'],z['argmax_token_id'],z['captured_token_rank'],z['captured_token_logp'],z['argmax_logp'],z['top2_logit_margin'],z['captured_argmax_matches'],z['position']==len(x['positions'])-1,x['vectors']['path']])
cases=[]
for r,n in zip(review,notes):
 changes='\n'.join(c['key']+': '+('; '.join(str(z['position'])+': '+z['original_token_text']+' → '+z['alternative_argmax_token_text'] for z in c['changes']) or '无翻转') for c in r['conditions'])
 cases.append([r['segment_id'],r['source'],r['reference'],r['captured_translation'],n,changes,'诊断：后续始终强制原历史；这些替代token不是新生成译文。',None,None])
assert len(metrics)==32 and len(tokens)==3496
payload={'summary_headers':['条件','浮点FP32','TF32标志','序列数','含EOS词元数','首选翻转数','词元翻转比例','有翻转条目数','峰值GiB','含加载读写总秒'],
 'summary':summary,'metric_headers':['词条ID','条件','含EOS词元数','首选翻转数','首翻转位置(从0)','最小前两名差','该序列含读写秒','峰值GiB','助手解释（非金标）','人工判断','人工备注'],'metrics':metrics,
 'case_headers':['词条ID','英文原文','项目原译','原生已存完整译文','助手解释（非金标）','全部条件翻转位置与词元','限制','人工判断','人工备注'],'cases':cases,
 'token_headers':['词条ID','条件','位置从0','原tokenID','当前首选ID','原token排名(并列)','原token logp','首选logp','前两名logit差','首选等于原token','原EOS位置','完整词表向量文件'],'tokens':tokens,
 'notes':['原生TF32=1的874个原token含EOS完全复现；原生关TF32翻转11，FP32两种标志各翻转12。翻转位置比例不是错误率。',
 '三个替代条件各有六条出现变化、两条全一致；同一冻结未晋级末点、八个训练样本，不是独立质量验证。',
 '后续每一步仍强制回放原历史，首处分歧后的概率不是新自由译文的路径概率。',
 '人类和已经到来的固定前缀首选未改变；少量词法/分词变化不构成质量突破。',
 '3496完整词表向量经CPU64独立核查；最大logp差1.73543e-6，原固定容差1e-5保持。',
 '原核查1处以float64减法比float32存值产生9.53674e-7差；失败保留，新版核对精确float32存值后PASS，零GPU重跑。',
 '总秒包含模型加载、参数哈希及完整向量压缩写盘；不作生成速度或算力效率比较。'],
 'sources':[item(p) for p in sources],'new_manual_cells':80}
save(Q/'archive-data.json',payload)
print(json.dumps({'status':'READY_AUDITED_REVIEWED_ARCHIVE_PAYLOAD','full_cases':8,'condition_rows':32,'token_rows':3496,'manual_cells':80}))
