"""复核原研究问题：逐层读数、答案位置干预及对照。只读原数据，不加载模型。"""
from pathlib import Path
import csv, hashlib, json, math, statistics, datetime
from collections import defaultdict
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
EXCLUDE=set('burst push flash skip tempo drop lock life'.split())
FLAGGED={'bomb','tank'}  # 先前30条复核提出的候选问题，仅做事后敏感性检查。
SEED=20260917; B=5000
MODES=['term_src','term_rand_delta','term_donor_delta','term_self','term_zero']
CONDITIONS=['cond1_default','cond2_gaming','cond4_frame_everyday','cond5_frame_gaming']
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return [json.loads(l) for l in p.open() if l.strip()]
def dump(name,d): (OUT/name).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def csvout(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
weights={}
def describe(values):
    a=np.asarray(values,dtype=np.float64); assert a.ndim==1 and len(a)>1 and np.isfinite(a).all()
    n=len(a)
    if n not in weights: weights[n]=np.random.default_rng(SEED+n).multinomial(n,np.full(n,1/n),size=B)/n
    boot=weights[n]@a
    lo,hi=np.quantile(boot,[.025,.975])
    return dict(n=n,mean=float(a.mean()),median=float(np.median(a)),sd=float(a.std(ddof=1)),ci_low=float(lo),ci_high=float(hi),positive=int((a>0).sum()),negative=int((a<0).sum()),zero=int((a==0).sum()))

index=json.loads((ROOT/'results/completion/evidence/final_source_index.json').read_text())
index={x['output']:x for x in index};sources=[];validation={}
# 存下原数据和推理代码哈希，结束后重复核对；不会通过改原数据消除不一致。
protected={str(p.relative_to(ROOT)):sha(p) for base in ['scripts','data','tests'] for p in (ROOT/base).rglob('*') if p.is_file() and '__pycache__' not in str(p) and p.suffix in {'.py','.json','.jsonl','.yaml','.toml'}}
def source(rel):
    p=ROOT/rel; assert sha(p)==index[rel]['sha256'],rel
    run=p.with_suffix('.run.json');manifest=json.loads(run.read_text());assert manifest['status']=='complete',manifest['status']
    for name in [manifest['identity']['entrypoint'],'_readout.py','_lens.py','_patch_controls.py']:
        if name in manifest['identity']['sources_sha256']:
            assert sha(ROOT/'scripts'/name)==manifest['identity']['sources_sha256'][name],name
    sources.append(dict(path=rel,sha256=sha(p),run_manifest=str(run.relative_to(ROOT)),manifest_sha256=sha(run),signature=manifest['signature']))
    return read(p),manifest

dataset=read(ROOT/'data/processed/dataset.jsonl'); ds={(r['term'],r['condition']):r for r in dataset};assert len(ds)==len(dataset)
terms=sorted({r['term'] for r in dataset}-EXCLUDE); assert len(terms)==216
for t in terms:
    a,b=ds[t,'cond4_frame_everyday'],ds[t,'cond5_frame_gaming']
    assert a['sentence']==b['sentence']
    assert a['prompt'].replace('下面是一句日常对话。','<FRAME>')==b['prompt'].replace('下面是一句游戏里的台词。','<FRAME>')
validation['frame_only_text_difference_terms']=len(terms)

lens_stats=[];lens_diffs=[];lens_units=[];latent=[];lastread=[];lens_lookup={}
for model in ['7b','14b']:
    rows,run=source(f'results/baseline/completion-{model}-lens-v1.jsonl')
    keys={(r['term'],r['condition']):r for r in rows};assert len(keys)==len(rows)==1717
    assert set(keys)==set(ds)
    chosen={k:r for k,r in keys.items() if k[0] in terms};lens_lookup[model]=chosen
    layers=chosen[terms[0],'cond1_default']['lens_layers'];depth=layers[-1]
    for r in chosen.values():
        assert r['lens_layers']==layers and len(r['margin_by_layer'])==len(layers)
        assert np.isfinite(r['margin_by_layer']).all() and math.isfinite(r['margin_readout'])
        assert r['readout_pos']==r['prompt_len']-1
        assert r['term_end']<r['readout_pos']
        for L,v in zip(layers,r['margin_by_layer']):
            lens_units.append(dict(model=model,term=r['term'],condition=r['condition'],completed_blocks=L,margin=v))
    # 原汇总独立复核；其口径恰为既有216词（cond7为141）。
    old=list(csv.DictReader((ROOT/'results/completion/summaries/lens_curves.csv').open()))
    maxerr=0
    for r in old:
        if r['source']!=f'completion-{model}-lens-v1.jsonl':continue
        vals=[q['margin_by_layer'][layers.index(int(r['layer']))] for q in chosen.values() if q['condition']==r['condition']]
        assert len(vals)==int(r['n']);maxerr=max(maxerr,abs(statistics.mean(vals)-float(r['mean_margin'])))
    assert maxerr<1e-8
    for c in CONDITIONS:
        arr=np.array([chosen[t,c]['margin_by_layer'] for t in terms])
        for j,L in enumerate(layers):lens_stats.append(dict(model=model,condition=c,completed_blocks=L,**describe(arr[:,j])))
    for name,a,b in [('context','cond2_gaming','cond1_default'),('frame','cond5_frame_gaming','cond4_frame_everyday')]:
        dif=np.array([np.array(chosen[t,a]['margin_by_layer'])-np.array(chosen[t,b]['margin_by_layer']) for t in terms])
        for j,L in enumerate(layers):lens_diffs.append(dict(model=model,comparison=name,completed_blocks=L,**describe(dif[:,j])))
        # 模型真实末层输出与归一化探针读数区别保留，不强行混成同一数。
        lastread.append(dict(model=model,comparison=name,**describe([chosen[t,a]['margin_readout']-chosen[t,b]['margin_readout'] for t in terms])))
    for c in ['cond0_noctx']+CONDITIONS:
        for threshold in [0,1]:
            rs=[chosen[t,c] for t in terms]
            finalneg=[r for r in rs if r['margin_readout'] < -threshold]
            flip=[r for r in finalneg if max(r['margin_by_layer'][:-1])>threshold]
            latent.append(dict(model=model,condition=c,threshold=threshold,n=len(rs),final_negative=len(finalneg),earlier_positive_final_negative=len(flip),sampled_pre_final_layers=len(layers)-1))
    validation[f'lens_{model}']=dict(rows=len(rows),eligible_rows=len(chosen),terms=len(terms),depth=depth,summary_max_error=maxerr,max_recorded_lens_reconstruction_error=max(r['lens_error'] for r in rows),max_final_margin_difference=max(abs(r['margin_by_layer'][-1]-r['margin_readout']) for r in chosen.values()),position='last prompt token',layer_convention='number of completed blocks')

patch_stats=[];contrasts=[];patch_units=[];sensitivity=[];patch_lookup={};joins=[]
oldpatch=json.loads((ROOT/'results/completion/summaries/patching.json').read_text())
for model in ['15b','7b']:
    name=f'completion-{model}-patch-v2.jsonl'; rows,run=source('results/patching/'+name)
    keys={(r['term'],r['layer'],r['mode']):r for r in rows};assert len(keys)==len(rows)==8800
    allterms=sorted({r['term'] for r in rows});alllayers=sorted({r['layer'] for r in rows});depth=max(alllayers)+1
    assert len(allterms)==220 and len(alllayers)==8
    assert set(keys)=={(t,L,m) for t in allterms for L in alllayers for m in MODES}
    for r in rows:
        assert r['design_version']=='answer-delta-v2'
        assert r['usable_layer']==(r['layer']<depth-1)
        assert abs((r['margin']-r['base_margin'])-r['shift'])<1e-8
        assert abs((r['clean_margin']-r['base_margin'])-r['recovery_denominator'])<1e-8
        if r['recovery'] is not None: assert abs(r['shift']/r['recovery_denominator']-r['recovery'])<1e-8
        assert np.isfinite([r['shift'],r['margin'],r['base_margin'],r['clean_margin'],r['interv_dist']]).all()
    for rr in oldpatch[name]['means']:
        vals=[r['shift'] for r in rows if r['layer']==rr['layer'] and r['mode']==rr['mode']]
        assert len(vals)==rr['n'] and abs(statistics.mean(vals)-rr['mean_shift'])<1e-8
    layers=[L for L in alllayers if L<depth-1]; chosen=sorted(set(allterms)-EXCLUDE);assert chosen==terms
    ratios=[]
    for t in allterms:
        for L in alllayers:
            r=keys[t,L,'term_src'];baseline=r['base_margin'];clean=r['clean_margin']
            assert all(keys[t,L,m]['base_margin']==baseline and keys[t,L,m]['clean_margin']==clean for m in MODES)
            assert keys[t,L,'term_self']['shift']==0
            assert keys[t,L,'term_self']['interv_dist']==0
            for m in ['term_rand_delta','term_donor_delta']:
                if r['interv_dist']>0:ratios.append(keys[t,L,m]['interv_dist']/r['interv_dist'])
    assert min(ratios)>=.95 and max(ratios)<=1.05
    patch_lookup[model]=keys
    for L in layers:
        for m in MODES:
            rr=[keys[t,L,m] for t in terms]
            patch_stats.append(dict(model=model,completed_blocks=L+1,raw_layer=L,mode=m,**describe([r['shift'] for r in rr])))
            for r in rr:patch_units.append(dict(model=model,term=r['term'],completed_blocks=L+1,mode=m,donor_term=r['donor_term'],shift=r['shift'],base_margin=r['base_margin'],clean_margin=r['clean_margin'],after_margin=r['margin'],interv_dist=r['interv_dist']))
        for comp,m in [('src_minus_random','term_rand_delta'),('src_minus_donor','term_donor_delta')]:
            contrasts.append(dict(model=model,completed_blocks=L+1,comparison=comp,**describe([keys[t,L,'term_src']['shift']-keys[t,L,m]['shift'] for t in terms])))
        # 固定完整样本为主，事后去掉有争议词/供体仅作敏感性，不重写原金标准。
        filters={'main216':terms,'remove_bomb_tank_targets':[t for t in terms if t not in FLAGGED], 'remove_excluded_and_flagged_donors_and_targets':[t for t in terms if t not in FLAGGED and keys[t,L,'term_src']['donor_term'] not in (EXCLUDE|FLAGGED)]}
        for scope,tt in filters.items():
            for comp,m in [('src_minus_random','term_rand_delta'),('src_minus_donor','term_donor_delta')]:
                sensitivity.append(dict(model=model,completed_blocks=L+1,scope=scope,comparison=comp,**describe([keys[t,L,'term_src']['shift']-keys[t,L,m]['shift'] for t in tt])))
    denominators=[keys[t,layers[0],'term_src']['recovery_denominator'] for t in terms]
    validation[f'patch_{model}']=dict(rows=len(rows),raw_terms=220,analysis_terms=216,excluded_targets_present=sorted(set(allterms)&EXCLUDE),usable_raw_layers=layers,analysis_completed_blocks=[L+1 for L in layers],excluded_final_rows=sum(not r['usable_layer'] for r in rows),self_max_shift=max(abs(r['shift']) for r in rows if r['mode']=='term_self'),distance_ratio_min=min(ratios),distance_ratio_max=max(ratios),negative_recovery_denominators=sum(d<0 for d in denominators),near_zero_denominators=sum(abs(d)<=.1 for d in denominators),position='last prompt token',layer_convention='zero-based block output; add 1 for charts',random_directions_per_term_layer=1,donors_per_term=1,valid_targets_with_excluded_donor=sorted(t for t in terms if keys[t,layers[0],'term_src']['donor_term'] in EXCLUDE))
    if model=='7b':
        for t in terms:
            r=keys[t,layers[0],'term_src'];a=lens_lookup['7b'][t,'cond1_default'];b=lens_lookup['7b'][t,'cond2_gaming']
            assert r['term_pos']==a['readout_pos'] and r['source_pos']==b['readout_pos']
            assert abs(r['base_margin']-a['margin_readout'])<1e-8 and abs(r['clean_margin']-b['margin_readout'])<1e-8
        validation['seven_b_patch_lens_join']='216 identical target/source answer positions and baseline output margins'

# ace 是原导读反复使用的示例，先于本轮选定；展示其各条件，不按最大效果挑选。
case=[]
for model in lens_lookup:
    for cond in ['cond0_noctx','cond1_default','cond2_gaming','cond4_frame_everyday','cond5_frame_gaming']:
        r=lens_lookup[model]['ace',cond]
        for L,v in zip(r['lens_layers'],r['margin_by_layer']):case.append(dict(model=model,term='ace',condition=cond,completed_blocks=L,margin=v,final_output_margin=r['margin_readout']))

for rel,h in protected.items(): assert sha(ROOT/rel)==h,rel
for s in sources: assert sha(ROOT/s['path'])==s['sha256']
for name,rs in [('lens_conditions.csv',lens_stats),('lens_contrasts.csv',lens_diffs),('lens_per_term.csv',lens_units),('final_output_contrasts.csv',lastread),('patch_modes.csv',patch_stats),('patch_contrasts.csv',contrasts),('patch_per_term.csv',patch_units),('sensitivity.csv',sensitivity),('early_late_signs.csv',latent),('ace_case.csv',case)]:csvout(name,rs)
dump('verification.json',dict(checked_at=datetime.datetime.now().astimezone().isoformat(),checks=validation,sources=sources,protected_files_unchanged=len(protected),dataset_sha256=sha(ROOT/'data/processed/dataset.jsonl'),analysis_script_sha256=sha(Path(__file__)),bootstrap=dict(seed=SEED,replicates=B,unit='term paired within model',interval='95% pointwise percentile; resampling sensitivity within authored terms, not population coverage; no layer-onset significance claim'),exclusions=sorted(EXCLUDE),flagged_sensitivity_only=sorted(FLAGGED)))
print('核验通过：原数据与推理代码未改，4份原始结果哈希一致，逐层及干预旧汇总独立复算一致。')
print('同词同位置交叉检查：7B的216词，patch基线与来源读数均与lens文件完全一致。')
print('主分析：216词；patch每模型7个有效采样层；图中层号统一为已完成block数。')
for model in ['7b','14b']:
    for c in ['context','frame']:
        rs=[r for r in lens_diffs if r['model']==model and r['comparison']==c]
        a,b=rs[0],rs[-1]; print(f"{model} {c}: 首采样层{a['mean']:+.4f}，末层{b['mean']:+.4f}；末层95%重抽样区间[{b['ci_low']:.4f},{b['ci_high']:.4f}]")
for model in ['15b','7b']:
    print(model,'第25个block之后：')
    for r in patch_stats:
        if r['model']==model and r['completed_blocks']==25: print(f"  {r['mode']}: {r['mean']:+.4f}")
    for r in contrasts:
        if r['model']==model and r['completed_blocks']==25:print(f"  {r['comparison']}: {r['mean']:+.4f} [{r['ci_low']:.4f},{r['ci_high']:.4f}]；{r['positive']}/{r['n']}词为正")
print('原始按词数据、所有有效层、对照、敏感性及检查记录均已保存。')
