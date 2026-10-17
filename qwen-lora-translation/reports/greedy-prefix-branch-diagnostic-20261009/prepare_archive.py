"""Archive interpretation of fixed branch probes; never edit scientific outputs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import math

Q = Path(__file__).resolve().parent
ROOT = Q.parents[1]
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
write = lambda p, x: Path(p).write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n')
summary = read(Q / 'summary.json')
audit = read(Q / 'independent-audit.json')
assert audit['status'] == 'PASS' and audit['prefix_mismatches'] == 0
assert sha(Q / 'summary.json') == audit['summary']['sha256']
models = ['G750', 'uniform61', 'priority61', 'span61']
names = ['G750', '普通61', '重复61', '局部61']
short = ['求见方向', '狼熊正确对照', '动态仆从同字', '动态句后句号', '印章工具', '凡人分词差异', '靠岸许可', '神名同字']
interpretations = [
    '完整实际输出“请求我觐见”倒置求见方向，原译“向我求见”符合源文。局部61首次分歧是“请求”对“向我”，差为−2.750，原译候选排名7。比普通61差0.0625，未翻转。但“请求”后仍可能接正确宾语，首词不是单独的语义判决。',
    '两条完整分支都表达狼被熊阻止。局部61偏向“最”而非“中最”，只是已正确表达的措辞差异。不得把实际分支当负例，不能把原译候选未胜出计为失败。',
    '两条分支逐token完全相同，均保留动态性别占位符和“仆人”。只有同一路径的概率，没有可区分的偏好，不能作为新修复或一次胜利。',
    '根据既有脚本语义复核，WorldDeadline自身返回完整句。原译紧接句号，实际输出追加“已经到来”。局部61句号对“已经”的logp差从普通61的−0.5625变为−0.4375，仍排名5而“已经”排名1。重复61最高项是“会”，也不等于直接闭句。改善局部差距未变成正确greedy选择。',
    '原文的印章是克服普查阻碍的工具，实际全文把它译成雇主“封存的任何东西”。首分歧比较“我们发现”与“我们没有”，涉及整句双重否定句式，不能把排名14称为“印章”词义排名。局部61仍走错误实际整句，当前诊断不能定位唯一因果token。',
    '完整实际输出将mortal缩为人类，原译凡人符合亡灵与凡人的范围区别。共同前缀实际止于“他们与我”。比较的是单token“的人类”与单token“的”，后者排名3541并不等于“凡人”语义排名。top20中的“凡人”排名3，但直接接此前缀会变成“我凡人…”，也不能据此声称已能正确续写。完整分支的不同长度概率仅作指定分词路径描述。',
    '源文not even been allowed to land指未获许可，实际全文“还没来得及靠岸”变成时间不足。分词边界使共同前缀实际止于“甚至”，随后比较“还没来得及”与“还不”。局部61原译指定路径排名29、logp差−5.6875。“没有被”在top5只是另一开头，未验证后续完整许可语义，不计作正确生成。原协议说明里“前缀止于甚至还”是词级位置描述，实际token映射多携带一个“还”；原产物保留，此处明确口径。',
    '两条分支完全同字“莫拉格·巴尔”，G750本来已正确。概率变化不代表新学会神名。全文另有崇拜者与牺牲对象的关系错误，神名探针不能代表整条译文质量。',
]
limitations = [
    '四模型同一局部61真实greedy前缀；并非每个模型自己的自由生成。',
    '首次分歧的logp差=项目候选token−实际候选token；负数只偏向这一个实际token，不等于错误语义的总概率。',
    '两项同字控制没有差值；狼熊两种措辞都正确；不汇总成8项胜率。',
    '凡人和靠岸存在词元边界差异；候选长度不同，整段总分和均值均非全体正确翻译概率。',
    '8条均为训练侧事后诊断；零优化器更新、零新译文、零COMET和API，不改变晋级决定。',
    '完整prompt prefill后单token带cache回放。652次局部61原路径argmax复现无差异；416向量独立复算最大误差1.515e-6。',
]
reviews = []
case_rows = []
detail_rows = []
for i, r in enumerate(summary['rows']):
    review = dict(segment_id=r['segment_id'], label=r['label'], analysis=interpretations[i],
                  full_source_reference_and_deployed_output_read=True,
                  human_gold=False, independent_accuracy=False,
                  probe_status='IDENTICAL_NONDISCRIMINATIVE' if r['identical_control'] else
                  ('BOTH_SEMANTICALLY_CORRECT' if i == 1 else 'PERSISTENT_ERROR_WITH_LITERAL_PATH_LIMIT'),
                  source=r['source'], project_target=r['project_target'],
                  full_deployed_translation=r['full_deployed_translation'],
                  captured_prefix_text=r['captured_prefix_text'],
                  deployment_branch=r['deployed_branch'], project_branch=r['project_branch'])
    reviews.append(review)
    p = r['models']['span61']['primary']
    contrast = '同字，不可区分' if p is None else f"{p['deployment']['text']} / {p['project']['text']}；原译候选排名 {p['project']['rank']}"
    case_rows.append([r['label'], r['segment_id'], r['source'], r['project_target'], r['full_deployed_translation'],
                      r['captured_prefix_text'], r['deployed_branch'], r['project_branch'], contrast,
                      interpretations[i], review['probe_status'], None, None])
    for model, name in zip(models, names):
        z = r['models'][model]; p = z['primary']
        detail_rows.append([short[i], name, p['deployment']['text'] if p else '同字',
                           p['project']['text'] if p else '同字',
                           p['deployment']['logp'] if p else None, p['project']['logp'] if p else None,
                           None, p['deployment']['rank'] if p else None, p['project']['rank'] if p else None,
                           z['deployment_tokens'], z['project_tokens'], z['deployment_sum_logp'],
                           z['project_sum_logp'], z['deployment_mean_logp'], z['project_mean_logp'],
                           review['probe_status'], r['segment_id'], str(Q / 'summary.json'), None, None])
nonident = [i for i, r in enumerate(summary['rows']) if not r['identical_control']]
helper = [[short[i]] + [f'=G{5+i*4+j}' for j in range(4)] for i in nonident]
period_helper = [[name, f'=EXP(E{5+3*4+j})', f'=EXP(F{5+3*4+j})'] for j, name in enumerate(names)]
source_files = [Q/'plan.json', Q/'token-mapping.json', Q/'execution-freeze.json', Q/'complete.json',
                Q/'summary.json', Q/'independent-audit.json', Q/'likelihoods.jsonl', Q/'logical-aliases.jsonl']
review_doc = {'status':'COMPLETE_ALL8_FULLTEXT_READ', 'utc':datetime.now(timezone.utc).isoformat(),
              'rows':reviews, 'limits':limitations,
              'conclusion':'Native replay is exact. Fixed candidate path gaps persist; not evidence for blindly increasing alpha. Tokenization and early construction limit semantic interpretation.',
              'next_direction':'A separate bounded diagnostic of the verified error under its actual later prefix, or a distinct objective on verified original negative continuations. No diagnostic prefix+project combination becomes a training reference.',
              'new_quality_scores':None, 'sources':[{'path':str(p),'sha256':sha(p)} for p in source_files]}
write(Q/'semantic-review.json',review_doc)
sources=source_files+[Q/'semantic-review.json',Path(__file__).resolve()]
write(Q/'archive-data.json', {'case_rows':case_rows,'detail_rows':detail_rows,'helper':helper,
                            'period_helper':period_helper,'notes':limitations,
                            'sources':[{'path':str(p),'sha256':sha(p)} for p in sources]})
now=datetime.now(timezone.utc).isoformat()
state=read(Q/'state.json');state.update(status='NUMERICAL_AUDIT_AND_ALL8_REVIEW_COMPLETE_ARCHIVE_PENDING',pid=None,updated_utc=now,
                                      numerical_audit='PASS',fulltext_review=8,archive='NOT_STARTED')
write(Q/'state.json',state)
status=read(ROOT/'status.json');status.update(stage='GREEDY_PREFIX_DIAGNOSTIC_AUDITED_ARCHIVE_PENDING',active_run=None,active_runs=[],updated_utc=now,last_verified_utc=now)
status['greedy_prefix_branch_diagnostic'].update(status=state['status'],GPU_runs=1,PID=None,numerical_audit='PASS',fulltext_review=8,
    distinct_inputs=56,logical_branch_scores=64,saved_full_vocabulary_vectors=416,peak_metal_gib=4.135288510471582,
    seconds=92.34939575009048,prefix_argmax_mismatches=0,optimizer_updates=0,last_verified_utc=now)
status['next_action']='Archive all8 native cache branch results with literal-token caveats; select separate bounded follow-up only after interpretation. No new training launched.'
write(ROOT/'status.json',status)
print(json.dumps({'reviewed':len(reviews),'case_rows':len(case_rows),'detail_rows':len(detail_rows),'manual_cells':80,'sources':len(sources)}))
