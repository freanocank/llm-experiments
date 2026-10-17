#!/usr/bin/env python3
"""All-cell development metrics; final test/challenge must remain unopened."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import shutil

import numpy as np

from analyze_sft_ablation import paired_metrics
from corpus_rules import syntax_flags
from final_eval_support import (ROOT, check_result_ids, event, file_item, frozen,
    read_jsonl, timestamp, verify_file_list, write_json)
from grpo_reward_worker import Scorer


def comet_aggregate(rows, scores, common):
    groups = sorted({r['group_id'] for r in rows})
    indexes = [[i for i,r in enumerate(rows) if r['group_id'] == group] for group in groups]
    draws = np.random.default_rng(42).integers(0, len(groups), size=(2000,len(groups)))
    counts = np.array([np.bincount(draw, minlength=len(groups)) for draw in draws])
    sizes = np.array([sum(common[i] for i in group) for group in indexes])
    denominators = counts@sizes
    valid = denominators > 0
    if not sum(common):
        return {cell: None for cell in scores}, {cell: None for cell in scores}, 0
    means, boots = {}, {}
    for cell, values in scores.items():
        means[cell] = float(np.mean([values[i] for i,ok in enumerate(common) if ok]))
        totals = np.array([sum(values[i] for i in group if common[i]) for group in indexes])
        boots[cell] = (counts@totals)[valid]/denominators[valid]
    return means, boots, int(valid.sum())


def safe_csv(value):
    value = '' if value is None else str(value)
    return "'"+value if value.startswith(('=','+','-','@','\t','\r')) else value


def analysis(run, output):
    snapshot = frozen(run)
    protocol = json.loads((run/'inputs/final_protocol.json').read_text())
    assert protocol['splits'] == {'valid': 200}
    prompts = read_jsonl(run/'inputs/prompts.local.jsonl')
    assert len(prompts) == 400 and {r['split'] for r in prompts} == {'valid'}
    originals = [p for p in prompts if p['condition'] == 0]
    outputs = {}
    for arm in protocol['systems']:
        complete = json.loads((run/f'outputs/{arm}.completion.json').read_text())
        if complete['status'] != 'COMPLETE':
            raise ValueError('Generation incomplete: '+arm)
        verify_file_list(run, complete['outputs'])
        for condition in (0,1):
            cell = arm+str(condition)
            values = read_jsonl(run/f'outputs/{cell}.local.jsonl')
            check_result_ids(values, prompts, cell)
            if any(r['status'] != 'ok' or not r['raw_text'].strip() for r in values):
                raise ValueError('Unresolved failed/empty output; retain attempt and stop: '+cell)
            outputs[cell] = values
    # References are first consumed after all models and generations are fixed.
    package = ROOT/protocol['dataset']
    references, canonical = {}, {}
    for split in protocol['splits']:
        assert split == 'valid'
        for row in read_jsonl(package/'canonical/valid.jsonl'):
            canonical[row['segment_id']] = row
            references[row['segment_id']] = {'source': row['source'], 'reference': row['target'],
                'reference_status': 'project translation, not certified human gold'}
    rows = []
    for original in originals:
        ref = references[original['segment_id']]
        full = canonical[original['segment_id']]
        if (ref['source'],ref['reference']) != (original['source'],full['target']):
            raise ValueError('Frozen reference alignment differs')
        row = {k:v for k,v in original.items() if k not in ('tokens','messages','condition')}
        row.update(reference=ref['reference'],key=full['key'],reference_status=ref['reference_status'])
        rows.append(row)
    if output.exists():
        raise ValueError('Completed or attempted analysis must not be overwritten')
    output.mkdir(parents=True)
    write_json(output/'analysis-started.json',{'utc':timestamp(),'run':str(run.relative_to(ROOT)),
        'protocol_version':protocol['version'],'rows':len(rows),'cells':len(outputs)})
    scorer = Scorer('mps')
    texts = {cell:[r['raw_text'].strip() for r in values] for cell,values in outputs.items()}
    scores, lengths, fit = {}, {}, {}
    for cell, values in texts.items():
        samples = [{'src':row['source'],'ref':row['reference'],'mt':text} for row,text in zip(rows,values)]
        lens = [scorer.lengths(s) for s in samples]
        allowed = [max(item.values()) <= scorer.input_limit for item in lens]
        if not all(allowed):
            write_json(output/'unscorable-full-text.json',{'cell':cell,
                'ids':[row['segment_id'] for row,ok in zip(rows,allowed) if not ok],
                'comet_token_lengths':lens,'policy':'STOP; user rejected omitted scores and invented penalties'})
            raise ValueError('Full-text scoring is unresolved; no partial-set metric comparison is permitted')
        values_scored = scorer.scores([s for s,ok in zip(samples,allowed) if ok])
        iterator = iter(values_scored)
        scores[cell] = [next(iterator) if ok else None for ok in allowed]
        lengths[cell], fit[cell] = lens, allowed
        write_json(output/f'{cell}.scores.local.json',{'scores':scores[cell],
            'comet_token_lengths':lens,'full_text_scoreable':allowed})
        event(run,'final_scoring',cell=cell,scored=sum(allowed),total=len(rows))
    del scorer
    common = [all(fit[cell][i] for cell in fit) for i in range(len(rows))]
    glossary = json.loads((ROOT/'resources/shared-project-assets-20260922/glossary.local.json').read_text())
    for i,row in enumerate(rows):
        row['common_COMET_eligible'] = common[i]
        row['term_candidates'] = [term['source'] for term in glossary
                                  if re.search(r'(?<![A-Za-z])(?:'+term['source_regex']+r')(?![A-Za-z])',row['source'],re.I)]
        for cell in outputs:
            flags = syntax_flags(row['source'],texts[cell][i])
            row[cell] = texts[cell][i]
            row[cell+'_COMET'] = scores[cell][i]
            row[cell+'_format_risk_flags'] = flags
            row[cell+'_status'] = outputs[cell][i]['status']
            row[cell+'_stop_reason'] = outputs[cell][i]['stop_reason']
            row[cell+'_term_variant_surface_matches'] = [term['source'] for term in glossary
                if term['source'] in row['term_candidates']
                and any(v in texts[cell][i] for v in term['observed_target_variants'])]
    report = {'scope':'EXPLORATORY_SAME_200_DEVELOPMENT_VALIDATION_NOT_FINAL_TEST', 'protocol':protocol,
        'run':str(run.relative_to(ROOT)),'splits':{},'completed_human_reviews':0,
        'source_files':snapshot['prepared_files'],'final_test_challenge_used':False,'repeated_development_exploration':True}
    deltas, cases, strata = {}, {}, {}
    for split,count in protocol['splits'].items():
        ids = [i for i,r in enumerate(rows) if r['split'] == split]
        sub = [rows[i] for i in ids]
        sub_texts = {cell:[values[i] for i in ids] for cell,values in texts.items()}
        sub_scores = {cell:[values[i] for i in ids] for cell,values in scores.items()}
        mask = [common[i] for i in ids]
        numeric = {cell:np.array([0 if x is None else x for x in values]) for cell,values in sub_scores.items()}
        aggregate,bootstrap,signatures,group_count,lexical = paired_metrics(sub_texts,numeric,sub)
        aggregate['COMET'],bootstrap['COMET'],valid_draws = comet_aggregate(sub,sub_scores,mask)
        contrast_values = {}
        cases[split],deltas[split] = {},{}
        for contrast in protocol['contrasts']:
            left,right,name = contrast['left_cell'],contrast['right_cell'],contrast['id']
            contrast_values[name] = {'definition':contrast,'metrics':{}}
            deltas[split][name] = {}
            for metric,values in aggregate.items():
                if values[left] is None or values[right] is None:
                    delta,interval,draw_values = None,None,[]
                else:
                    draw_values = bootstrap[metric][right]-bootstrap[metric][left]
                    delta = values[right]-values[left]
                    interval = np.quantile(draw_values,[.025,.975]).tolist()
                    draw_values = draw_values.tolist()
                contrast_values[name]['metrics'][metric] = {'delta':delta,
                    'paired_group_bootstrap_95_percent':interval}
                deltas[split][name][metric] = draw_values
            candidates = [{'segment_id':rows[i]['segment_id'],
                'COMET_delta':scores[right][i]-scores[left][i]} for i in ids if common[i]]
            cases[split][name] = {'selection':'metric-selected exploratory examples',
                'positive':sorted((r for r in candidates if r['COMET_delta']>0),key=lambda r:(-r['COMET_delta'],r['segment_id']))[:10],
                'negative':sorted((r for r in candidates if r['COMET_delta']<0),key=lambda r:(r['COMET_delta'],r['segment_id']))[:10]}
        operational = {}
        for cell in outputs:
            raw = [outputs[cell][i] for i in ids]
            operational[cell] = {'records':len(ids),'failures':sum(r['status']!='ok' for r in raw),
                'empty':sum(not r['raw_text'].strip() for r in raw),
                'length_caps':sum(r['stop_reason'] in ('length','max_tokens') for r in raw),
                'nonempty_reasoning':sum(bool(r.get('reasoning_content')) for r in raw),
                'format_risk_records':sum(bool(row[cell+'_format_risk_flags']) for row in sub),
                'COMET_scoreable_records':sum(fit[cell][i] for i in ids),
                'term_source_records':sum(bool(row['term_candidates']) for row in sub),
                'term_surface_matched_records':sum(bool(row[cell+'_term_variant_surface_matches']) for row in sub),
                'tokens':sum(r.get('output_tokens') or 0 for r in raw),
                'record_seconds_sum':sum(r['seconds'] for r in raw)}
        report['splits'][split] = {'records':count,'groups':group_count,'aggregate_metrics':aggregate,
            'contrasts':contrast_values,'operational':operational,'signatures':signatures,
            'COMET_common_coverage':sum(mask),'COMET_common_excluded_ids':[r['segment_id'] for r,ok in zip(sub,mask) if not ok],
            'COMET_valid_bootstrap_draws':valid_draws}
        strata[split] = {}
        for module in sorted({r['module'] for r in sub}):
            indexes = [i for i,r in enumerate(sub) if r['module']==module]
            refs = [sub[i]['reference'] for i in indexes]
            value = {'records':len(indexes),'cells':{}}
            for cell in outputs:
                eligible = [sub_scores[cell][i] for i in indexes if mask[i]]
                hypothesis = [sub_texts[cell][i] for i in indexes]
                value['cells'][cell] = {'COMET':float(np.mean(eligible)) if eligible else None,
                    'COMET_records':len(eligible),'BLEU':lexical['BLEU'].corpus_score(hypothesis,[refs]).score,
                    'chrF':lexical['chrF'].corpus_score(hypothesis,[refs]).score}
            strata[split][module] = value
    assignment = json.loads((run/'inputs/review_assignment.local.json').read_text())
    selected = {identity for values in assignment['selection'].values() for identity in values}
    for row in rows:
        row['preselected_random_review'] = row['segment_id'] in selected
    lookup = {r['segment_id']:r for r in rows}
    with (output/'盲评随机样例.csv').open('x',encoding='utf-8-sig',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['条目ID','集合','资料条件','英文原文','项目参考译文',
                         *['候选'+str(i) for i in range(1,7)],'偏好候选编号（可多选）','我的评价'])
        for panel in assignment['assignments']:
            row = lookup[panel['segment_id']]
            values = [row['segment_id'],panel['split'],panel['condition'],row['source'],row['reference'],
                      *[row[panel['candidate_to_cell'][str(i)]] for i in range(1,7)],'','']
            writer.writerow([safe_csv(v) for v in values])
    report['review'] = {'preselected_source_rows':len(selected),'blind_panels':len(assignment['assignments']),
        'blind_csv':'盲评随机样例.csv','assignment_key':'run inputs/review_assignment.local.json',
        'CSV_formula_prefixes_neutralized':True,'status':'AWAITING_HUMAN_REVIEW'}
    for name,value in [('summary.json',report),('comparison.local.json',rows),
        ('bootstrap_deltas.json',deltas),('metric_selected_cases.json',cases),('module_subgroups.json',strata)]:
        write_json(output/name,value)
    for name in ('analyze_development_matrix_20260924.py','analyze_sft_ablation.py','final_eval_support.py','corpus_rules.py'):
        shutil.copyfile(ROOT/'scripts'/name,output/name)
    write_json(output/'analysis-manifest.json',{'completed_utc':timestamp(),
        'files':[file_item(p,output) for p in sorted(output.iterdir()) if p.is_file()]})
    frozen(run)
    event(run,'development_analysis_complete',report=str(output.relative_to(ROOT)),human_review='NOT_RUN')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    analysis(args.run_dir.resolve(),args.output.resolve())
