"""只读复算已完成结果；仅向本目录写分析表，不加载模型。"""
import csv, hashlib, json, math, statistics
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
EXCLUDE = set('burst push flash skip tempo drop lock life'.split())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name, obj): (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def table(name, rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader();w.writerows(rows)
index=json.loads((ROOT/'results/completion/evidence/final_source_index.json').read_text())
checks=[]; paired=[]; sources=[]; original={}
comparisons=[('context','cond2_gaming','cond1_default'),('glossary','cond3_glossary','cond2_gaming'),('frame','cond5_frame_gaming','cond4_frame_everyday'),('condition_difference_not_copying','cond6_glossary_explain','cond7_glossary_clean')]
for item in index:
    path=ROOT/item['output']; actual=digest(path)
    assert actual==item['sha256'],path
    sources.append({'path':item['output'],'sha256':actual})
    if not (item['name'].startswith('score-') and 'smoke' not in item['name'] or item['name'].startswith('completion-') and ('fields' in item['name'] or 'lens' in item['name'])):continue
    rows=[json.loads(l) for l in path.open() if l.strip()]
    keys=[(r['term'],r['condition']) for r in rows];assert len(keys)==len(set(keys))
    score=item['name'].startswith('score-')
    if score:
        maxerr=0
        for r in rows:
            e,g=r['everyday_logprobs'],r['gaming_logprobs']
            values={'margin_first_soft':g[0]-e[0],'margin_seq_norm':statistics.mean(g)-statistics.mean(e),'margin_word_raw':sum(g)-sum(e)}
            for k,v in values.items():
                assert math.isfinite(v) and math.isfinite(r[k]);maxerr=max(maxerr,abs(v-r[k]))
        assert maxerr<0.0001,(path,maxerr)
        checks.append({'file':path.name,'rows':len(rows),'max_recalculation_error':maxerr})
    metrics=['margin_first_soft','margin_seq_norm','margin_word_raw'] if score else ['margin_readout']
    for metric in metrics:
        groups={}
        for r in rows:
            if r['term'] in EXCLUDE:continue
            assert math.isfinite(r[metric]);groups.setdefault(r['condition'],{})[r['term']]=r[metric]
        for label,a,b in comparisons:
            if a not in groups or b not in groups:continue
            terms=sorted(groups[a].keys() & groups[b].keys()); ds=[groups[a][t]-groups[b][t] for t in terms]
            paired.append({'source':path.name,'metric':metric,'comparison':label,'n_paired_terms':len(terms),'mean_difference':statistics.mean(ds),'median_difference':statistics.median(ds),'positive_terms':sum(d>0 for d in ds)})
        for cond,vals in groups.items():original[(path.name,cond,metric)]=(len(vals),statistics.mean(vals.values()),sum(v>0 for v in vals.values())/len(vals))
for r in csv.DictReader((ROOT/'results/completion/summaries/candidate_scores.csv').open()):
    n,m,pos=original[(r['source'],r['condition'],r['metric'])]
    assert n==int(r['n']) and abs(m-float(r['mean']))<1e-8 and abs(pos-float(r['positive_fraction']))<1e-8
for r in csv.DictReader((ROOT/'results/completion/summaries/primary_readout.csv').open()):
    n,m,_=original[(r['source'],r['condition'],'margin_readout')];assert n==int(r['n']) and abs(m-float(r['mean_margin']))<1e-8
for r in csv.DictReader((ROOT/'results/completion/summaries/paired_condition_differences.csv').open()):
    q=next(x for x in paired if x['source']==r['source'] and x['metric']=='margin_readout' and x['comparison']==r['comparison'])
    assert q['n_paired_terms']==int(r['n_paired_terms']) and abs(q['mean_difference']-float(r['mean_difference']))<1e-8
# 所有计数都是同词配对；没有把不同模型的分数合并成一个量表。
table('paired_recomputed.csv',paired)
dump('verification.json',{'source_hashes':sources,'candidate_checks':checks,'existing_summary_tables_match':True,'excluded_terms':sorted(EXCLUDE),'analysis_script_sha256':digest(Path(__file__))})
print('15份来源哈希一致；候选逐token复算、三份汇总表独立复核通过。')
print('模型 | 游戏语境−日常语境 | 直接术语表−游戏语境 | 指标：长度归一整串候选分数差')
for model in ['05b','15b','7b','14b']:
    rs=[r for r in paired if r['source']==f'score-{model}-v1.jsonl' and r['metric']=='margin_seq_norm']
    a=next(r for r in rs if r['comparison']=='context');b=next(r for r in rs if r['comparison']=='glossary')
    print(f"{model:4s} | {a['mean_difference']:+.4f} ({a['positive_terms']}/{a['n_paired_terms']}词上升) | {b['mean_difference']:+.4f} ({b['positive_terms']}/{b['n_paired_terms']}词上升)")
