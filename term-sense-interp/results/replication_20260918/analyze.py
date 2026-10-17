from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from _run_guard import _save, digest


def read_rows(path):
    return [json.loads(s) for s in path.read_text().splitlines() if s.strip()] if path.exists() else []


def cluster_interval(values):
    if not values:
        return dict(n_terms=0,mean=None,interval95=None)
    x=np.asarray(values,dtype=float)
    rng=np.random.default_rng(20260918)
    samples=rng.choice(x,size=(5000,len(x)),replace=True).mean(axis=1)
    return dict(n_terms=len(x),mean=float(x.mean()),interval95=np.quantile(samples,[.025,.975]).tolist(),
                positive_terms=int((x>0).sum()),interval_scope='pointwise_terms_not_multiple_comparisons_corrected')


def write_csv(path, rows, columns):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def main():
    variants=json.loads((OUT/'frozen/variants.json').read_text())
    rubric={r['term']:r for r in json.loads((OUT/'frozen/rubric.json').read_text())}
    labels_path=OUT/'review/labels.json'
    labels=json.loads(labels_path.read_text()) if labels_path.exists() else {}
    summary, validation, cases, joins, flat, craft, patch_rows = {}, {}, {}, [], [], [], []
    for variant in variants:
        tag=variant['tag']; folder=OUT/'runs'/tag
        observed=read_rows(folder/'observations.jsonl')
        patches=read_rows(folder/'patches.jsonl')
        checks={}; errors=[]
        for stage,rows in [('observations',observed),('patches',patches)]:
            frozen=OUT/'frozen'/f'{tag}{".patches" if stage=="patches" else ""}.jsonl'
            expected=read_rows(frozen); expected_ids={r['record_id'] for r in expected}
            actual_ids=[r['record_id'] for r in rows]
            checks[stage+'_coverage_complete']=set(actual_ids)==expected_ids and len(actual_ids)==len(expected_ids)
            if len(actual_ids)!=len(set(actual_ids)) or not set(actual_ids)<=expected_ids:
                errors.append(stage+': duplicate or unexpected keys')
            manifest_path=folder/f'{stage}.run.json'
            if manifest_path.exists():
                manifest=json.loads(manifest_path.read_text())
                identity=manifest['identity']
                checks[stage+'_inputs_unchanged']=identity['records_sha256']==digest(expected)
                checks[stage+'_code_unchanged']=all(hashlib.sha256((OUT/'code'/n).read_bytes()).hexdigest()==h for n,h in identity['sources_sha256'].items())
                checks[stage+'_helpers_unchanged']=all(hashlib.sha256((ROOT/'scripts'/n).read_bytes()).hexdigest()==h for n,h in identity['settings']['helper_sha256'].items())
                checks[stage+'_manifest_complete']=manifest.get('status')=='complete'
            for r in rows:
                if r['first']['margin']!=r['first']['gaming_logit']-r['first']['everyday_logit']:
                    errors.append(r['record_id']+': margin arithmetic')
                if r['generated_token_ids']!=[t['token_id'] for t in r['trace']] or r['hook_calls']!=1:
                    errors.append(r['record_id']+': generation alignment or hook count')
                if r['prompt_token_sha256']!=hashlib.sha256(json.dumps(r['prompt_token_ids'],ensure_ascii=False,sort_keys=True).encode()).hexdigest():
                    errors.append(r['record_id']+': prompt token hash')
                if any(t['selection_logit']!=t['raw_logit'] or not math.isfinite(t['raw_logit']) for t in r['trace']):
                    errors.append(r['record_id']+': score modification or nonfinite')
                if stage=='observations':
                    if [l['block'] for l in r['layer_readouts']]!=list(range(1,variant['layer_count']+1)):
                        errors.append(r['record_id']+': layer coverage')
                    path=folder/'vectors'/f'{r["record_id"]}.pt'
                    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=r['vector_sha256']:
                        errors.append(r['record_id']+': saved vector hash')
                    for sc in r['candidate_sequence_scores'].values():
                        if len(sc['token_ids'])!=len(sc['logprobs']) or abs(sum(sc['logprobs'])-sc['total_logprob'])>1e-6 or abs(sc['mean_logprob']*len(sc['token_ids'])-sc['total_logprob'])>1e-5:
                            errors.append(r['record_id']+': sequence score arithmetic')
        by_id={r['record_id']:r for r in observed}
        groups=defaultdict(list)
        for r in observed:
            groups[r['condition']].append(r)
        effects={}
        for sentence_set in ['s0','s1','s2','fresh_combined']:
            by_term=defaultdict(list)
            sets=['s1','s2'] if sentence_set=='fresh_combined' else [sentence_set]
            for term in rubric:
                differences=[]
                for s in sets:
                    a=by_id.get(f'{term}__game_{s}_everyday'); b=by_id.get(f'{term}__game_{s}_balanced')
                    if a and b:
                        differences.append(b['first']['margin']-a['first']['margin'])
                if len(differences)==len(sets):
                    by_term[term]=sum(differences)/len(differences)
            effects[sentence_set]={**cluster_interval(list(by_term.values())),'per_term':dict(by_term)}
        all_game=[r for r in observed if r['condition']!='daily_original']
        condition_summaries={k:dict(n=len(v),mean_margin=sum(r['first']['margin'] for r in v)/len(v),
             negative_n=sum(r['first']['margin']<0 for r in v),extra_lines=sum(r['has_extra_lines'] for r in v),
             incomplete_first_lines=sum(not r['first_line_complete'] for r in v)) for k,v in groups.items()}
        self_rows=[r for r in patches if r['patch']['kind']=='self']
        checks['self_replacement_count']=len(self_rows)
        checks['self_replacement_equal']=all(r['same_output_as_baseline'] and r['margin_change']==0 for r in self_rows)
        matched=[r for r in patches if r['patch']['kind'] in ['cross_game','random'] and r['patch']['reference_distance']>0]
        ratios=[r['intervention_distance']/r['patch']['reference_distance'] for r in matched]
        checks['matched_controls_count']=len(matched)
        checks['distance_matching']=all(.95<=x<=1.05 for x in ratios)
        for r in observed+patches:
            if r['condition']=='daily_original':
                continue
            content=dict(term=r['term'],sentence=r['sentence'],answer_first_line=r['gen_first_line'],
                         first_line_complete=r['first_line_complete'],criterion=rubric[r['term']]['gaming_criterion'])
            case_id=hashlib.sha256(json.dumps(content,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:16]
            cases[case_id]=dict(case_id=case_id,**content)
            joins.append(dict(case_id=case_id,variant=tag,record_id=r['record_id'],source='patches' if 'patch' in r else 'observations'))
            verdict=labels.get(case_id,{}).get('verdict','not_reviewed')
            flat.append(dict(variant=tag,record_id=r['record_id'],term=r['term'],condition=r['condition'],sentence=r['sentence'],
                             margin=r['first']['margin'],answer=r['gen_first_line'],semantic_verdict=verdict,
                             extra_lines=r['has_extra_lines'],first_line_complete=r['first_line_complete'],case_id=case_id))
            if 'patch' in r:
                spec=r['patch']; source=by_id.get(spec['source_record_id'],{}); target=by_id.get(spec['target_record_id'],{})
                patch_rows.append(dict(variant=tag,term=r['term'],condition=r['condition'],kind=spec['kind'],source_id=spec['source_record_id'],
                    source_answer=source.get('gen_first_line'),target_answer=target.get('gen_first_line'),answer=r['gen_first_line'],
                    baseline_margin=r['baseline_margin'],margin=r['first']['margin'],margin_change=r['margin_change'],
                    output_changed=not r['same_output_as_baseline'],semantic_verdict=verdict,case_id=case_id))
            if r['term']=='craft' and 'patch' not in r:
                entries=[dict(text=r['cand_'+role],token_ids=r['candidate_token_ids'][role],first_token=r['first'][role+'_token'],
                              first_logit=r['first'][role+'_logit'],single_token=len(r['candidate_token_ids'][role])==1)
                         for role in ['everyday','gaming']]+r['first']['diagnostic_candidates']
                for entry in entries:
                    seq=next(s for s in r['candidate_sequence_scores'].values() if s['text']==entry['text'])
                    craft.append(dict(variant=tag,condition=r['condition'],sentence=r['sentence'],answer=r['gen_first_line'],**entry,
                                      total_logprob=seq['total_logprob'],mean_logprob=seq['mean_logprob']))
        summary[tag]=dict(model=variant['model'],prompt_style=variant['prompt_style'],observations=len(observed),patches=len(patches),
                         conditions=condition_summaries,balanced_example_effects=effects,
                         game_first_line_complete=sum(r['first_line_complete'] for r in all_game),
                         game_extra_lines=sum(r['has_extra_lines'] for r in all_game))
        validation[tag]=dict(checks=checks,errors=errors,matched_distance_ratio_range=[min(ratios),max(ratios)] if ratios else None)
    review=OUT/'review'; review.mkdir(exist_ok=True)
    packet=list(cases.values()); random.Random(20260918).shuffle(packet)
    (review/'anonymous_cases.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in packet))
    (review/'private_join.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in joins))
    write_csv(OUT/'observation_and_patch_table.csv',flat,['variant','record_id','term','condition','sentence','margin','answer','semantic_verdict','extra_lines','first_line_complete','case_id'])
    write_csv(OUT/'craft_candidate_diagnostics.csv',craft,['variant','condition','sentence','answer','text','first_token','first_logit','single_token','total_logprob','mean_logprob','token_ids'])
    write_csv(OUT/'patch_comparisons.csv',patch_rows,['variant','term','condition','kind','source_id','source_answer','target_answer','answer','baseline_margin','margin','margin_change','output_changed','semantic_verdict','case_id'])
    complete=all(s['observations']==140 and s['patches']==48 for s in summary.values())
    passed=complete and all(not v['errors'] and all(c for key,c in v['checks'].items() if not key.endswith('_count')) for v in validation.values())
    _save(OUT/'summary.json',dict(updated_utc=datetime.now(timezone.utc).isoformat(),complete=complete,variants=summary,
        review_cases=len(cases),reviewed_cases=len(set(cases)&set(labels)),semantic_review='provisional_agent_not_independent_not_blind' if labels else 'not_reviewed'))
    _save(OUT/'validation.json',dict(complete=complete,passed=passed,variants=validation,independent_human_review=False))
    lines=['# 多语境与模型对比：计算汇总','',
        f'当前计算状态：{"完成" if complete else "进行中，不能作为完整结论"}。技术验收：{"通过" if passed else "尚未通过或尚未齐全"}。',
        '语义标签须另外复核；候选分数提高不能直接解释为译文改善。','',
        '| 模型/格式 | 观察 | 干预 | 原游戏句：均衡示例引起的平均变化 | 两组新句：按词平均变化及95%逐点区间 |','|---|---:|---:|---:|---|']
    for tag,s in summary.items():
        old=s['balanced_example_effects']['s0']; fresh=s['balanced_example_effects']['fresh_combined']
        old_text=f'{old["mean"]:.3f}' if old['mean'] is not None else '待完成'
        fresh_text=f'{fresh["mean"]:.3f} [{fresh["interval95"][0]:.3f}, {fresh["interval95"][1]:.3f}], {fresh["n_terms"]}词' if fresh['mean'] is not None else '待完成'
        lines.append(f'| {tag} | {s["observations"]}/140 | {s["patches"]}/48 | {old_text} | {fresh_text} |')
    lines += ['', '这里每项是同一模型内、相同句子的“均衡示例分数差－日常示例分数差”。区间按词重抽样5000次，同一词的两条新句先取平均；没有把40条新句当成40个独立术语。区间未作多重比较校正，也不能让探索性词表代表所有游戏文本。不同模型的幅度不用于能力排名。', '',
        '## 可核查材料','',
        '- [设计与停止规则](frozen/design.json) · [技术一致性](validation.json) · [完整汇总](summary.json)',
        '- [逐条观察与干预](observation_and_patch_table.csv) · [供体和目标的对照](patch_comparisons.csv)',
        '- [craft其他候选的真实分数](craft_candidate_diagnostics.csv)；首token分数来自同一次实际生成的最终分数表，整串概率另用教师强制计算，BF16数值可能有细小差异。',
        '- [匿名首行语义复核材料](review/anonymous_cases.jsonl)：隐藏模型、条件、D值和操作类型；只提供原句、术语、完整首行及事前规则。映射另存，未开展独立人工复核。',
        '', '原始结果位于runs下各模型组合目录。旧首轮80条观察＋54条干预单独保留，不并入本轮分母。']
    (OUT/'COMPUTATION_REPORT.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(complete=complete,technical_passed=passed,observations=sum(s['observations'] for s in summary.values()),patches=sum(s['patches'] for s in summary.values()),review_cases=len(cases)),ensure_ascii=False))


if __name__=='__main__':
    main()
