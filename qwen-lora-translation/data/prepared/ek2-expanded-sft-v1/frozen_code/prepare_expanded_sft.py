#!/usr/bin/env python3
"""Expand SFT from a scored, isolated real reserve; do not change old exports."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import shutil
import numpy as np
from corpus_rules import normalized, visible
from prepare_real_corpus import prompt_messages, profile
from sft_support import read_jsonl, sha, write_json, utc


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scores', type=Path, default=Path('reports/reserve-qe-20260922'))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    original = root/'data/prepared/ek2-real-v0.1'
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Use a new dataset version')
    scored = args.scores.resolve()
    result = json.loads((scored/'result.json').read_text())
    if result['status'] != 'COMPLETE' or result['rows'] != 9255:
        raise ValueError('Reserve QE scoring must be complete')
    for item in json.loads((scored/'manifest.json').read_text())['files']:
        if sha(scored/item['path']) != item['sha256']:
            raise ValueError('QE evidence changed')
    old_manifest = json.loads((original/'manifest.json').read_text())
    for item in old_manifest['files']:
        if sha(original/item['path']) != item['sha256']:
            raise ValueError('Original package changed')
    forbidden = set()
    for split in ('train_grpo','valid','test','challenge'):
        forbidden.update(r['leakage_group_id'] for r in read_jsonl(original/f'ids/{split}.jsonl'))
    old_train = read_jsonl(original/'canonical/train_sft.jsonl')
    old_groups = {r['leakage_group_id'] for r in old_train}
    scores = read_jsonl(scored/'scores.jsonl')
    by_id = {r['segment_id']:r for r in scores}
    if len(by_id) != 9255:
        raise ValueError('Duplicate or missing QE identities')
    threshold = min(8.0,float(np.quantile([r['MetricX_QE'] for r in scores],.75)))
    reserve=[]
    for line in (original/'annotations.jsonl').open():
        row=json.loads(line)
        if row['split'] != 'reserve':
            continue
        if row['leakage_group_id'] in forbidden|old_groups or row['synthetic'] or row['selection_status']!='eligible_auto_screened':
            raise ValueError('Reserve membership is unsafe')
        reserve.append(row)
    if {r['segment_id'] for r in reserve} != set(by_id):
        raise ValueError('Reserve/QE coverage differs')
    candidates=defaultdict(list)
    decisions={}
    for row in reserve:
        score=by_id[row['segment_id']]
        if score['group_id'] != row['leakage_group_id']:
            raise ValueError('QE group identity differs')
        reasons=[]
        if score['MetricX_QE'] > threshold:
            reasons.append('qe_suspected_error_tail')
        if re.search(r'(.{6,80})\1{2,}',normalized(visible(row['target']))):
            reasons.append('repeated_passage_review')
        if row['segment_id']=='EK2-00078ed38e08c77715e6':
            reasons.append('agent_spotcheck_trip_mistranslation_suspected')
        decisions[row['segment_id']]={'segment_id':row['segment_id'],'group_id':row['leakage_group_id'],
                                      'MetricX_QE':score['MetricX_QE'],'reasons':reasons}
        if not reasons:
            candidates[row['leakage_group_id']].append(row)
    selected=[]
    for gid, group in sorted(candidates.items()):
        # A stable identity order avoids choosing only the easiest sentences inside a group.
        group.sort(key=lambda r:stable_hash('expanded-group-42:'+r['segment_id']))
        selected.extend(group[:100])
        for row in group[100:]:
            decisions[row['segment_id']]['reasons'].append('group_cap_100')
    selected.sort(key=lambda r:stable_hash('expanded-42:'+r['segment_id']))
    selected=[{**r,'original_split':'reserve','split':'train_sft','group_partition':'train_sft',
        'expansion_selection':{'MetricX_QE':by_id[r['segment_id']]['MetricX_QE'],'threshold':threshold}} for r in selected]
    train=old_train+selected
    if len({r['segment_id'] for r in train})!=len(train) or {r['leakage_group_id'] for r in train}&forbidden:
        raise ValueError('Expanded split overlap')
    pairs=[(normalized(r['source']),normalized(r['target'])) for r in train]
    if len(set(pairs))!=len(pairs):
        raise ValueError('Expanded exact-pair duplicate')
    chosen_ids={r['segment_id'] for r in selected}
    # Transitive script, exact/template and lexical similarity edges remain isolated.
    id_groups={r['segment_id']:r['leakage_group_id'] for r in old_train+reserve}
    for edge in read_jsonl(original/'group_edges.jsonl'):
        if edge['a'] in chosen_ids and edge['b'] in id_groups and id_groups[edge['b']] in forbidden:
            raise ValueError('Expanded split crosses a frozen leakage edge')
    output.mkdir(parents=True)
    prompt=json.loads((original/'prompt.json').read_text())
    write_rows(output/'canonical/train_sft.jsonl',train)
    write_rows(output/'training/sft/train.jsonl',[{'messages':prompt_messages(r,prompt)+[{'role':'assistant','content':r['target']}]} for r in train])
    for name in ('canonical/valid.jsonl','training/sft/valid.jsonl','prompt.json'):
        target=output/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(original/name,target)
    write_rows(output/'ids/train_sft.jsonl',[{'segment_id':r['segment_id'],'leakage_group_id':r['leakage_group_id']} for r in train])
    write_rows(output/'selection_decisions.jsonl',[{**d,'selected':not bool(d['reasons'])} for d in decisions.values()])
    for name in ('prepare_expanded_sft.py','prepare_real_corpus.py','corpus_rules.py','sft_support.py'):
        dest=output/'frozen_code'/name;dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(root/'scripts'/name,dest)
    write_json(output/'summary.json',{'created_utc':utc(),'status':'REAL_RESERVE_QE_SCREENED_NOT_HUMAN_CERTIFIED',
        'old_train_retained':len(old_train),'new_reserve_selected':len(selected),'train_total':len(train),
        'threshold':threshold,'threshold_rule':'min(8, reserve MetricX QE 75th percentile)',
        'group_cap':100,'reserve_rows_scored':9255,'exclusion_reasons_nonexclusive':dict(Counter(x for d in decisions.values() for x in d['reasons'])),
        'old_train_profile':profile(old_train),'new_profile':profile(selected),'combined_profile':profile(train),
        'forbidden_group_overlap':0,'original_references_retained':True,'heldout_text_used_for_selection':False,
        'qe_manifest_sha256':sha(scored/'manifest.json'),'original_manifest_sha256':sha(original/'manifest.json'),
        'limitations':['QE is a noisy triage model, not human quality certification',
            'QE repetition diagnostic succeeded on only 3 of 8 cases; separate repeated-passage screening added',
            'Automatic roles and historical source-version equality remain uncertain',
            'Per-group cap and QE filtering change the training distribution; report strata and all failed experiments']})
    write_json(output/'manifest.json',{'files':[{'path':p.relative_to(output).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    print((output/'summary.json').read_text(),flush=True)


def stable_hash(text):
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()


if __name__=='__main__':
    main()
