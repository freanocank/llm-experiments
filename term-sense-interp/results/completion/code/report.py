from pathlib import Path
import sys,json,hashlib,collections,csv,datetime,statistics,math
ROOT=Path(__file__).resolve().parents[3]; BASE=ROOT/'results/completion'
sys.path.insert(0,str(ROOT/'scripts'))
from _evaluation import classify_literal
from _readout import atomic_write_jsonl

def read(p): return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def key(r): return (r['term'],r['condition'])
def main():
    (BASE/'summaries').mkdir(exist_ok=True)
    hashes=json.loads((BASE/'evidence/historical_hashes.json').read_text())
    changed=[p for p,h in hashes.items() if sha(ROOT/p)!=h]
    (BASE/'evidence/historical_hash_check.json').write_text(json.dumps({'checked_at':datetime.datetime.now().astimezone().isoformat(),'changed':changed,'n_files':len(hashes)},indent=2))
    if changed: raise RuntimeError('Historical source changed: '+str(changed))
    ds=read(ROOT/'data/processed/dataset.jsonl'); excluded={'burst','push','flash','skip','tempo','drop','lock','life'}
    expected={key(r) for r in ds if r['term'] not in excluded}
    old=ROOT/'results/analysis/freegen_freegen-14bi.jsonl'; new=ROOT/'results/analysis/freegen_completion-14bi-missing1353-v1.jsonl'
    oldrows=read(old); newrows=read(new); manifest=new.with_suffix('.run.json')
    verified=False
    if manifest.exists():
        m=json.loads(manifest.read_text()); actual=[key(r) for r in newrows]; planned={tuple(k) for k in m['identity']['expected_keys']}
        verified=m['status']=='complete' and len(actual)==len(set(actual)) and set(actual)==planned
    coverage={'old_keys':len({key(r) for r in oldrows}),'new_keys':len({key(r) for r in newrows}),
              'intersection':len({key(r) for r in oldrows}&{key(r) for r in newrows}),
              'union':len({key(r) for r in oldrows+newrows}), 'expected':len(expected),
              'complete':set(map(key,oldrows+newrows))==expected and verified,
              'new_manifest_complete':verified}
    (BASE/'evidence/freegen_coverage.json').write_text(json.dumps(coverage,indent=2))
    summaries={}
    # Separate provenance strata; never pool old/new into one rate.
    for p,identity in [(old,'legacy_not_verified'),(new,'verified_run_identity' if verified else 'in_progress')]:
        rows=read(p); grouped=collections.defaultdict(list)
        for r in rows: grouped[r['condition']].append(classify_literal(r['gen'],r['cand_everyday'],r['cand_gaming']))
        summaries[p.name]={'source_sha256':sha(p) if p.exists() else None,'run_identity':identity,'n':len(rows),
             'conditions':{c:dict(collections.Counter(x['literal_label'] for x in rs)) for c,rs in grouped.items()}}
    if coverage['complete']:
        combined=[]
        for p,rs,identity in [(old,oldrows,'legacy_not_verified'),(new,newrows,'verified_run_identity')]:
            for i,r in enumerate(rs,1):
                combined.append({**r,**classify_literal(r['gen'],r['cand_everyday'],r['cand_gaming']),
                                 'source_file':str(p.relative_to(ROOT)),'source_line':i,'source_sha256':sha(p),
                                 'run_identity':identity,'run_signature':m['signature'] if p==new else None})
        assert len(combined)==1653 and coverage['intersection']==0
        atomic_write_jsonl(BASE/'freegen_14bi_combined_view.literal-v2.jsonl',combined)
    (BASE/'summaries/freegen_literal_v2.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2))
    # Saved generations allow pure relabelling; no new model run required.
    for p in (ROOT/'results/analysis').glob('wordlevel_exp224*.jsonl'):
        rows=read(p)
        if not any('gen' in r for r in rows): continue
        revised=[]
        for i,r in enumerate(rows,1):
            rec=next(d for d in ds if key(d)==key(r))
            e=classify_literal(r['gen'],rec['cand_everyday'],rec['cand_gaming'])
            revised.append({**r,**e,'legacy_gen_pick':r.get('gen_pick'),'gen_pick':e['literal_label'],
                            'source_file':str(p.relative_to(ROOT)),'source_line':i,'source_sha256':sha(p),'run_identity':'legacy_not_verified'})
        atomic_write_jsonl(BASE/'summaries'/f'{p.stem}.literal-v2.jsonl',revised)
    # Means within each model, metric and condition; never label as accuracy.
    measures=[]
    for p in BASE.glob('score-*.jsonl'):
        if 'smoke' in p.name: continue
        grouped=collections.defaultdict(list)
        for r in read(p):
            if r['term'] in excluded: continue
            for field in ('margin_first_soft','margin_seq_norm','margin_word_raw'):
                if isinstance(r.get(field),(int,float)): grouped[(r['condition'],field)].append(r[field])
        for (c,f),v in grouped.items(): measures.append({'source':p.name,'condition':c,'metric':f,'n':len(v),'mean':statistics.mean(v),'positive_fraction':sum(x>0 for x in v)/len(v)})
    if measures:
        with (BASE/'summaries/candidate_scores.csv').open('w') as f:
            w=csv.DictWriter(f,fieldnames=list(measures[0])); w.writeheader(); w.writerows(measures)
    patches={}
    for p in (ROOT/'results/patching').glob('completion-*.jsonl'):
        rows=read(p); groups=collections.defaultdict(list); by=collections.defaultdict(dict)
        for r in rows:
            by[(r['term'],r['layer'])][r['mode']]=r
            if r.get('usable_layer'): groups[(r['layer'],r['mode'])].append(r['shift'])
        ratios=[]
        for modes in by.values():
            d=modes['term_src']['interv_dist']
            if d>0:
                ratios.extend(modes[x]['interv_dist']/d for x in ('term_rand_delta','term_donor_delta'))
        patches[p.name]={'rows':len(rows),'self_patch_max_abs_shift':max([abs(r['shift']) for r in rows if r['mode']=='term_self'],default=0),
                          'matched_distance_ratio_range':[min(ratios),max(ratios)] if ratios else None,
                          'excluded_final_layer_rows':sum(not r['usable_layer'] for r in rows),
                          'means':[{'layer':l,'mode':mode,'n':len(v),'mean_shift':statistics.mean(v)} for (l,mode),v in sorted(groups.items())]}
    (BASE/'summaries/patching.json').write_text(json.dumps(patches,ensure_ascii=False,indent=2))
    state=json.loads((BASE/'status.json').read_text()) if (BASE/'status.json').exists() else {}
    jobs=state.get('jobs',[])
    lines=['# 实验补完状态与证据','',f"更新：{datetime.datetime.now().astimezone().isoformat()}",'',
           f"14B-Instruct：新 {coverage['new_keys']}/1353，旧 {coverage['old_keys']}/300；并集 {coverage['union']}/1653，交集 {coverage['intersection']}。新旧分层汇总，不计算混合准确率。",
           f"历史 {len(hashes)} 个文件哈希检查：{'通过' if not changed else '失败'}。",'',
           '| 计划项 | 状态 | 已有唯一键 / 计划键 | 日志 |','|---|---|---:|---|']
    for j in jobs: lines.append(f"| {j['name']} | {j.get('state','pending')} | {j.get('actual_keys',0)} / {j.get('expected_keys','?')} | {j.get('log','')} |")
    lines.extend(['','## 可用于博客的范围','',
      '- 新结果仅在运行指纹标记 complete 且覆盖核验通过后可引用；candidate_scores.csv 是同模型、同指标的条件比较。',
      '- 自由生成只能描述与候选字面一致；旧300条身份未验证，和新1353条分别报告。组合视图仅便于查找，逐行保留来源。',
      '- 新 patching 使用等距离对照，末层不进入汇总。即使发生输出变化，也不自动证明语义机制。',
      '- 旧 big 逐层曲线和旧软候选图表在对应重跑通过之前不可沿用。既有主读数与这些字段分开。',
      '- item均值修复复用 results/repair_20260917/dsh002/evidence/claim_recheck.json，不额外推理。',
      '- cond6−cond7只能称条件差值。候选语义（如 bomb、tank）及 needs_review 仍需人工判断；未进行独立人工盲审。',
      '- 旧整词输出已在 summaries/wordlevel_*.literal-v2.jsonl 直接重判；没有重新生成，历史运行身份仍未验证。',
      '- 所有运行保持本地现有权重、原定精度、单模型串行；未调用DSH、未下载模型、未新增费用。'])
    (BASE/'REPORT.md').write_text('\n'.join(lines)+'\n')
    print('report refreshed',coverage,flush=True)
if __name__=='__main__': main()
