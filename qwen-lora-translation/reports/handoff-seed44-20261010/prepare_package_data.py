import csv
import hashlib
import json
import shutil
from pathlib import Path

PROJECT = Path('/workspace/llm-translation-lab/qwen-lora-translation')
OUT = Path('/workspace/Qwen35-4B-EK2-Research-20261010')


def read(p):
    return json.loads((PROJECT/p).read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def jsonl(p,rows):
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')


valid_path = PROJECT/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl'
raw = [json.loads(l) for l in valid_path.read_text().splitlines() if l.strip()]
comp_path = PROJECT/'reports/grpo-half-lr-seed44-20260927/comparison.local.json'
comp = {r['segment_id']:r for r in json.loads(comp_path.read_text())}
assert len(comp)==len(raw)==200
rows=[]
historical=[]
for r in raw:
    c=comp[r['segment_id']]
    assert (r['source'],r['target'],r['module']) == (c['source'],c['reference'],c['module'])
    rows.append({k:r[k] for k in ['segment_id','key','module','context','source']} | {'reference':r['target']})
    historical.append({'segment_id':r['segment_id'],'base_translation':c['base'],
        'initial_sft_translation':c['sft'],'strong_sft_translation':c['S'],
        'seed44_translation':c['G'],'deepseek_original_single_round':c['deepseek'],
        'historical_mlx_seed44_COMET':c['G_COMET'],'historical_mlx_base_COMET':c['base_COMET'],
        'historical_mlx_strong_sft_COMET':c['S_COMET'],'historical_deepseek_original_single_round_COMET':c['deepseek_COMET']})
jsonl(OUT/'examples/dev200.jsonl',rows)
jsonl(OUT/'historical/dev200-translations.jsonl',historical)
shutil.copy2(PROJECT/'data/prepared/ek2-expanded-sft-v2-lore-ui/prompt.json', OUT/'prompt.json')

selected=[]
reasons={}
def add(row,reason):
    if row['segment_id'] not in reasons:
        selected.append(row)
        reasons[row['segment_id']]=reason

for module in sorted({r['module'] for r in rows}):
    group=sorted([r for r in rows if r['module']==module],key=lambda r:(len(r['source'].split()),r['segment_id']))
    add(group[len(group)//2],'该文本模块按英文词数排序的中位条目')
ordered=sorted(rows,key=lambda r:(len(r['source'].split()),r['segment_id']))
add(ordered[0],'200条中最短文本；相同长度按ID排序')
add(ordered[-1],'200条中最长文本；相同长度按ID排序')
ranked=sorted(rows,key=lambda r:(comp[r['segment_id']]['G_COMET']-comp[r['segment_id']]['S_COMET'],r['segment_id']))
add(ranked[0],'seed44相对较强SFT的历史COMET降幅最大；保留反例，不等同人工判错')
add(ranked[-1],'seed44相对较强SFT的历史COMET升幅最大；不等同人工认证')
for i in range(12):
    if len(selected)==12: break
    add(ordered[round(i*199/11)],'补足12条的固定长度分位样例')
assert len(selected)==12
jsonl(OUT/'examples/demo12.jsonl',selected)
smoke=sorted(selected,key=lambda r:(len(r['source'].split()),r['segment_id']))[:3]
jsonl(OUT/'examples/smoke3.jsonl',smoke)
write(OUT/'examples/selection.json',{'records':12,'selection_before_converted_model_generation':True,
    'purpose':'覆盖8个模块及长短文、保留历史指标改善与下降例；非随机盲测，不用于估计总体准确率。',
    'reference_status':'原项目译文，未宣称独立人工金标；source-side context原样保留。',
    'items':[{'segment_id':r['segment_id'],'reason':reasons[r['segment_id']]} for r in selected]})

head=['ID','类型','英文原文','项目参考译文','原版MLX','较强SFT_MLX','Seed44_MLX','DeepSeek_历史单轮','人工评价','备注']
def review(p,items):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(head)
        for r in items:
            c=comp[r['segment_id']]
            w.writerow([r['segment_id'],r['module'],r['source'],r['reference'],c['base'],c['S'],c['G'],c['deepseek'],'',''])
review(OUT/'historical/历史对照200条_可填写.csv',rows)
review(OUT/'examples/代表样例12条_可填写.csv',selected)

dev=read('reports/grpo-half-lr-seed44-20260927/summary.json')
three=read('reports/grpo-half-lr-replication-queue-20260927/three-seed-summary.json')
test=read('reports/independent-test300-20260927/summary.json')
metric_rows=[]
for key,label in [('A','原版'),('B','首次SFT'),('S','较强SFT'),('G','本包原MLX Seed44')]:
    metric_rows.append({'split':'开发200','system':label,**{m:dev['aggregate_metrics'][m][key] for m in ['COMET','BLEU','chrF']}})
metric_rows.append({'split':'开发200','system':'DeepSeek十轮均值',**{m:three['DeepSeek_ten_round_statistics'][m]['mean'] for m in ['COMET','BLEU','chrF']}})
for key,label in [('G_seed44','本包原MLX Seed44'),('SFT_S','较强SFT')]:
    metric_rows.append({'split':'首次独立300（后来已暴露）','system':label,**{m:test['metrics'][m][key] for m in ['COMET','BLEU','chrF']}})
metric_rows.append({'split':'首次独立300（后来已暴露）','system':'DeepSeek十轮均值',**{m:test['comparisons'][m]['DeepSeek_mean'] for m in ['COMET','BLEU','chrF']}})
with (OUT/'historical/结果摘要.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['split','system','COMET','BLEU','chrF']);w.writeheader();w.writerows(metric_rows)
write(OUT/'historical/metrics.json',{'scope':'ORIGINAL_MLX_HISTORICAL_ONLY_NOT_HF_EXPORT_SCORES','metrics':metric_rows,
    'BLEU_signature':dev['signatures']['BLEU'],'chrF_signature':dev['signatures']['chrF'],
    'selected_seed':44,'selected_step':500,'checkpoint_selection':'Original minimum validation MetricX among fixed nodes',
    'single_metric_peak_other_checkpoint':three['seeds'][1],
    'source_report_hashes':{p:sha(PROJECT/p) for p in ['reports/grpo-half-lr-seed44-20260927/summary.json','reports/independent-test300-20260927/summary.json','reports/grpo-half-lr-replication-queue-20260927/three-seed-summary.json']},
    'limitations':['开发集参与过选点与多轮探索，不是独立质量证明。','300条首次评测时独立，后来多次用于回归，不可继续称全新独立。','没有稳定全面超过DeepSeek的证据。','单条对照的DeepSeek是历史原始单轮，汇总是十轮均值，两者不可混同。','本包格式转换可能改变输出，历史指标不直接转移到HF模型。']})
adapter=PROJECT/'adapters/2026-09-27_metricx_half_lr_seed44_train_01/step-0500'
for name in ['adapters.safetensors','adapter_config.json']:
    shutil.copy2(adapter/name,OUT/'adapter-mlx-original'/name)
shutil.copy2('/home/researcher/venvs/mlx-vlm/lib/python3.14/site-packages/transformers-5.17.0.dist-info/licenses/LICENSE',OUT/'licenses/APACHE-2.0.txt')
shutil.copy2('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit/README.md',OUT/'licenses/原量化基座模型卡.md')
write(OUT/'verification/data-preparation.json',{'status':'PASS','records':200,'demo_records':12,'smoke_records':3,
    'source_and_reference_exactly_matched':True,'training_corpus_bundled':False,'challenge_bundled':False,
    'canonical_valid_sha256':sha(valid_path),'comparison_sha256':sha(comp_path),
    'new_API_calls':0,'synthetic_training_or_test_data':False})
print(json.dumps({'status':'PASS','demo_ids':[r['segment_id'] for r in selected],'modules':sorted({r['module'] for r in selected})}))
