#!/usr/bin/env python3
"""Annotate, screen, group and export actual EK2 pairs without model inference.

Uses the local tokenizer for lengths and message-prefix checks only. Does not
generate translations, call an API, install dependencies, or alter raw inputs.
"""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

from align_ek2_localization import read_rows
from corpus_rules import annotate, digest, leakage_groups, normalized


STRATA = {'narrative_dialogue': .60, 'mechanics_decisions_ui': .25, 'lore_culture_religion': .15}
SPLIT_TARGETS = {'test': 300, 'valid': 200, 'challenge': 100, 'train_sft': 1000, 'train_grpo': 1000}
GROUP_CAPS = {'test': 15, 'valid': 10, 'challenge': 15, 'train_sft': 100, 'train_grpo': 100}


def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def json_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def jsonl_write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')


def profile(rows):
    return {
        'rows': len(rows), 'groups': len({r['leakage_group_id'] for r in rows}),
        'text_types': dict(Counter(r['annotation']['text_type'] for r in rows)),
        'strata': dict(Counter(r['annotation']['stratum'] for r in rows)),
        'complexity': dict(Counter(r['annotation']['source_complexity'] for r in rows)),
        'complete_tokens': quantiles([r['tokens']['complete'] for r in rows]),
        'supervised_tokens': quantiles([r['tokens']['supervised'] for r in rows]),
    }


def quantiles(values):
    v = sorted(values)
    return {name: v[round((len(v)-1)*q)] for name, q in [('min',0),('p50',.5),('p90',.9),('p95',.95),('p99',.99),('max',1)]} if v else {}


def make_context(row, source_lookup):
    parts = ['Localization key: ' + row['key']]
    eid = row['annotation']['event_id']
    if eid:
        for key in (eid + '.t', eid + '.title'):
            values = source_lookup.get((row['source_file'], key), [])
            if len(values) == 1 and key != row['key']:
                parts.append('English event title: ' + values[0])
                break
    return '\n'.join(parts)


def prompt_messages(row, template):
    # Split only template literals, never recursively interpolate game syntax.
    values = {'module': row['annotation']['text_type'], 'context': row['context'], 'source': row['source']}
    import re
    content = re.sub(r'\$\{(module|context|source)\}', lambda m: values[m[1]], template['user_template'])
    return [{'role':'system','content':template['system']}, {'role':'user','content':content}]


def write_readmes(root):
    purposes = {
        '.': ('Frozen real-corpus package', '真实语料冻结包'),
        'canonical': ('Full records by split, including original references and annotations', '按集合保存完整记录、原项目译文和标注'),
        'ids': ('Segment and leakage-group identities; no corpus text', '条目与分组 ID，不含正文'),
        'training': ('Separate SFT and GRPO exports', '分开的 SFT 与 GRPO 数据'),
        'training/sft': ('Messages JSONL; system, user and assistant target', 'messages JSONL：system、user 和 assistant 原译文'),
        'training/grpo': ('Source-only prompt and separate reward reference', '源侧 prompt 与分开保存的奖励参考译文'),
        'evaluation': ('Inputs and references kept in separate files', '测试输入和参考译文分别保存'),
        'frozen_code': ('Exact preparation, audit and test code for this data version', '本版本使用的数据准备、审计和测试代码'),
    }
    directories = [root] + [p for p in root.rglob('*') if p.is_dir()]
    for directory in sorted(directories, key=lambda p: len(p.parts), reverse=True):
        relative = directory.relative_to(root).as_posix()
        title_en, title_zh = purposes[relative]
        names = sorted(p.name for p in directory.iterdir() if p.name not in ('README.md','README_ZH.md'))
        if directory == root:
            names = sorted(set(names) | {'manifest.json', 'audit.json'})
        for language, title, other in [('en',title_en,'README_ZH.md'),('zh',title_zh,'README.md')]:
            links = 'English | [中文](README_ZH.md)' if language=='en' else '[English](README.md) | 中文'
            body = f'# {title}\n\n{links}\n\n<!-- directory-readme: v1 -->\n\n'
            if directory == root:
                body += ('Original source/reference strings are preserved. Rule labels and screening do not certify semantic correctness. Training and scoring have not run. '
                         'Chinese: ParaTranz 5600 contributors; English: Elder Kings 2 authors. See [attribution and license](../../../README.md#corpus-attribution-and-licensing). '
                         'Local research package; redistribution scope is not established.\n\n') if language=='en' else (
                         '原文和原项目译文原样保留；规则标签与筛选不代表语义正确性已获认证。训练和评分尚未运行。中文署名为 ParaTranz 5600 项目贡献者，英文署名为 Elder Kings 2 原作者；见[来源与许可](../../../README_ZH.md#语料署名与许可声明)。本包用于本地研究，未确认公开分发范围。\n\n')
            for name in names:
                target = name + ('/'+('README.md' if language=='en' else 'README_ZH.md') if (directory/name).is_dir() else '')
                body += f'- [{name}]({target})\n'
            (directory/('README.md' if language=='en' else 'README_ZH.md')).write_text(body, encoding='utf-8')


def select_groups(eligible, seed):
    groups = defaultdict(list)
    for row in eligible:
        groups[row['leakage_group_id']].append(row)
    assignment, current = {}, set(groups)
    for split, target in SPLIT_TARGETS.items():
        chosen, count, counts = [], 0, Counter()
        while count < target:
            remaining = target-count
            possibilities = []
            for gid in current:
                rows = groups[gid]
                n = len(rows)
                if n > GROUP_CAPS[split]:
                    continue
                if n > remaining + max(10, round(target*.05)):
                    continue
                if split == 'challenge' and sum(r['annotation']['source_complexity']=='high' for r in rows) / n < .5:
                    continue
                future = counts + Counter(r['annotation']['stratum'] for r in rows)
                gap = abs(target-count-n) / target
                mismatch = sum(abs(future[k]-target*v) for k,v in STRATA.items()) / target
                score = gap + .75*mismatch
                tie = digest(f'{seed}:{split}:{gid}')
                possibilities.append((score,tie,gid))
            if not possibilities:
                break
            _, _, gid = min(possibilities)
            chosen.append(gid)
            current.remove(gid)
            count += len(groups[gid])
            counts.update(r['annotation']['stratum'] for r in groups[gid])
            if count >= target:
                break
        if split != 'challenge' and count < target*.85:
            raise ValueError(f'Not enough complete eligible groups for {split}: {count}/{target}')
        assignment.update((gid, split) for gid in chosen)
    return assignment


def verify_archives(rows, source_zip, target_zip):
    source, _, source_issues = read_rows(source_zip)
    target, _, target_issues = read_rows(target_zip, target=True)
    source_lookup = defaultdict(list)
    source_raw = {}
    target_raw = {}
    for r in source:
        source_raw[(r['file'], r['line'])] = r
        source_lookup[(r['file'], r['key'])].append(r['text'])
    for r in target:
        target_raw[(r['file'], r['line'])] = r
    for row in rows:
        for locale, lookup in [('source',source_raw),('target',target_raw)]:
            actual = lookup[(row[locale+'_file'],row[locale+'_line'])]
            if actual['key'] != row['key'] or actual['text'] != row[locale] or actual['file_sha256'] != row[locale+'_file_sha256']:
                raise ValueError(f'Archive provenance mismatch: {row["segment_id"]}/{locale}')
    return source_lookup, {'verified_pairs':len(rows), 'source_parse_issues':len(source_issues), 'target_parse_issues':len(target_issues)}


def run(args):
    if args.output.exists():
        raise ValueError('Output exists. Use a new version; never overwrite a prepared dataset.')
    rows = [json.loads(line) for line in args.input.open()]
    ids = [r['segment_id'] for r in rows]
    if len(ids) != len(set(ids)) or any(r['synthetic'] for r in rows):
        raise ValueError('Nonunique IDs or synthetic input')
    template = json.loads(args.prompt.read_text())
    template['status'] = 'FROZEN_DATASET_EXPORT_V1_RUNTIME_UNVERIFIED'
    source_lookup, provenance_audit = verify_archives(rows, args.source_archive, args.target_archive)
    print(json.dumps({'phase':'provenance_verified','pairs':len(rows)}), flush=True)
    flags = json.loads(args.review_flags.read_text()) if args.review_flags else []
    known_holds = {r['segment_id']:r['reason'] for r in flags}
    duplicate_pair, source_variants = {}, defaultdict(set)
    for r in rows:
        source_variants[normalized(r['source'])].add(normalized(r['target']))
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(args.tokenizer), local_files_only=True, trust_remote_code=False)
    template_args = template['chat_template_kwargs']
    for row in rows:
        row['annotation'] = annotate(row)
        row['source_lang'], row['target_lang'] = row['source_locale'], row['target_locale']
        row['module'] = row['annotation']['text_type']
        row['provenance'] = {'origin':'ParaTranz 5600 Chinese export aligned with installed EK2 English snapshot', 'permission_status':'authorized_for_local_experiment'}
        row['context'] = make_context(row, source_lookup)
        prompt = prompt_messages(row, template)
        full_messages = prompt + [{'role':'assistant','content':row['target']}]
        prefix = tokenizer.apply_chat_template(prompt, tokenize=True, return_dict=False, add_generation_prompt=True, **template_args)
        full = tokenizer.apply_chat_template(full_messages, tokenize=True, return_dict=False, add_generation_prompt=False, **template_args)
        if not isinstance(prefix, list) or not isinstance(full, list) or not all(isinstance(t, int) for t in prefix + full):
            raise TypeError('Tokenizer must return flat integer token IDs, not a BatchEncoding or batch')
        row['tokens'] = {'prefix':len(prefix),'complete':len(full),'supervised':len(full)-len(prefix),'prefix_matches':full[:len(prefix)]==prefix}
        reasons = list(row['annotation']['risk_flags'])
        if not row['tokens']['prefix_matches'] or row['tokens']['supervised'] <= 0:
            reasons.append('tokenizer_prefix_or_target_boundary_failure')
        if len(full) > args.max_tokens:
            reasons.append('exceeds_complete_token_budget_no_truncation')
        if len(source_variants[normalized(row['source'])]) > 1:
            reasons.append('same_source_multiple_reference_variants')
        if row['segment_id'] in known_holds:
            reasons.append('existing_assistant_semantic_hold')
            row['existing_hold_note'] = known_holds[row['segment_id']]
        pair = (normalized(row['source']), normalized(row['target']))
        earlier = duplicate_pair.setdefault(pair,row['segment_id'])
        if earlier != row['segment_id']:
            reasons.append('duplicate_source_target_pair')
            row['duplicate_of'] = earlier
        row['selection_reasons'] = sorted(set(reasons))
        row['selection_status'] = 'hold' if reasons else 'eligible_auto_screened'
        row['semantic_review'] = 'NOT_GRADED; ORIGINAL_PROJECT_REFERENCE_RETAINED'
        row['independent_human_review'] = False
    if any(not r['tokens']['prefix_matches'] for r in rows):
        raise ValueError('Training/inference prompt prefix differs; fix template serialization before selection')
    print(json.dumps({'phase':'annotations_and_tokenizer','eligible':sum(not r['selection_reasons'] for r in rows)}), flush=True)
    scripts = []
    for folder in ('events','common/decisions','common/story_cycles'):
        for path in sorted((args.script_root/folder).rglob('*.txt')):
            scripts.append((args.script_root,path))
    group_for, edges, script_manifest, parse_issues = leakage_groups(rows,scripts)
    if parse_issues:
        raise ValueError('Script parse issues require explicit treatment before grouping: '+json.dumps(parse_issues[:5]))
    for r in rows:
        r['leakage_group_id'] = group_for[r['segment_id']]
    eligible = [r for r in rows if not r['selection_reasons']]
    print(json.dumps({'phase':'grouping','groups':len(set(group_for.values())), 'largest_eligible_groups':Counter(r['leakage_group_id'] for r in eligible).most_common(8),'edges':len(edges)}),flush=True)
    assignment = select_groups(eligible,args.seed)
    splits = defaultdict(list)
    for r in rows:
        r['group_partition'] = assignment.get(r['leakage_group_id'],'reserve')
        r['split'] = r['group_partition'] if not r['selection_reasons'] else 'hold'
        splits[r['split']].append(r)
    for name in SPLIT_TARGETS:
        splits[name].sort(key=lambda r:digest(f'{args.seed}:{name}:{r["segment_id"]}'))
    active = [r for name in SPLIT_TARGETS for r in splits[name]]
    split_by_id = {r['segment_id']:r['split'] for r in active}
    crossing = [e for e in edges if e['a'] in split_by_id and e['b'] in split_by_id and split_by_id[e['a']] != split_by_id[e['b']]]
    if crossing:
        raise ValueError('Detected cross-split leakage edges')
    if any(not r['tokens']['prefix_matches'] or r['tokens']['complete']>args.max_tokens for r in active):
        raise ValueError('Active tokenizer audit failed')
    args.output.mkdir(parents=True)
    jsonl_write(args.output/'annotations.jsonl',rows)
    jsonl_write(args.output/'group_edges.jsonl',edges)
    json_write(args.output/'source_script_manifest.json',script_manifest)
    with zipfile.ZipFile(args.output/'source_scripts.zip','w',zipfile.ZIP_DEFLATED) as z:
        expected = {x['path']:x['sha256'] for x in script_manifest}
        for root,path in scripts:
            raw=path.read_bytes();name=path.relative_to(root).as_posix()
            if hashlib.sha256(raw).hexdigest()!=expected[name]:
                raise ValueError('Source script changed during preparation')
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,raw)
    for split in SPLIT_TARGETS:
        jsonl_write(args.output/f'canonical/{split}.jsonl',splits[split])
        jsonl_write(args.output/f'ids/{split}.jsonl',[{'segment_id':r['segment_id'],'leakage_group_id':r['leakage_group_id']} for r in splits[split]])
    for name, split in [('train','train_sft'),('valid','valid')]:
        jsonl_write(args.output/f'training/sft/{name}.jsonl',[{'messages':prompt_messages(r,template)+[{'role':'assistant','content':r['target']}]} for r in splits[split]])
    for name,split in [('train','train_grpo'),('valid','valid')]:
        jsonl_write(args.output/f'training/grpo/{name}.jsonl',[{'segment_id':r['segment_id'],'source':r['source'],'prompt':prompt_messages(r,template),'reference':r['target']} for r in splits[split]])
    for split in ('test','challenge'):
        jsonl_write(args.output/f'evaluation/{split}.inputs.jsonl',[{'segment_id':r['segment_id'],'leakage_group_id':r['leakage_group_id'],'source':r['source'],'module':r['annotation']['text_type'],'context':r['context'],'messages':prompt_messages(r,template)} for r in splits[split]])
        jsonl_write(args.output/f'evaluation/{split}.references.jsonl',[{'segment_id':r['segment_id'],'source':r['source'],'reference':r['target'],'reference_status':'ORIGINAL_PROJECT_TRANSLATION_AUTO_SCREENED_NOT_INDEPENDENT_GOLD'} for r in splits[split]])
    jsonl_write(args.output/'selection_decisions.jsonl',[{'segment_id':r['segment_id'],'split':r['split'],'group_partition':r['group_partition'],'reasons':r['selection_reasons'],'annotation':r['annotation']} for r in rows])
    preview=[]
    for name in SPLIT_TARGETS:
        preview.extend(splits[name][:12])
    preview.extend(sorted(splits['hold'],key=lambda r:digest(r['segment_id']))[:20])
    with (args.output/'annotation_preview.csv').open('x',encoding='utf-8-sig',newline='') as f:
        cols=['segment_id','split','text_type','source_complexity','risk_flags','source','target']
        writer=csv.DictWriter(f,fieldnames=cols);writer.writeheader()
        for r in preview:
            writer.writerow({'segment_id':r['segment_id'],'split':r['split'],'text_type':r['annotation']['text_type'],'source_complexity':r['annotation']['source_complexity'],'risk_flags':' | '.join(r['selection_reasons']),'source':r['source'],'target':r['target']})
    json_write(args.output/'prompt.json',template)
    for name in ('corpus_rules.py','prepare_real_corpus.py','audit_real_corpus.py','test_corpus_rules.py','align_ek2_localization.py','inspect_paratranz_archive.py'):
        dest=args.output/'frozen_code'/name;dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(Path(__file__).parent/name,dest)
    summary={
        'dataset_version':args.version, 'created_utc':datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'status':'EXPORTED_AUTOMATIC_CURATION_NOT_LQE_OR_INDEPENDENT_GOLD',
        'input_pairs':len(rows),'eligible_pairs':len(eligible),'selected_pairs':len(active),
        'hold_pairs':len(splits['hold']),'reserve_pairs':len(splits['reserve']),
        'split_targets':SPLIT_TARGETS,'splits':{name:profile(splits[name]) for name in SPLIT_TARGETS},
        'all_text_types':dict(Counter(r['annotation']['text_type'] for r in rows)),
        'all_complexity':dict(Counter(r['annotation']['source_complexity'] for r in rows)),
        'hold_reasons_nonexclusive':dict(Counter(reason for r in rows for reason in r['selection_reasons'])),
        'grouping':{'groups':len(set(group_for.values())),'edge_reasons':dict(Counter(e['reason'] for e in edges)), 'script_files':len(scripts),'parse_issues':parse_issues,'cross_split_edges':len(crossing),'method':'resolved event/decision owner and transitive event references; whole-file fallback only for unresolved owners; exact source + masked template + exact word-trigram Jaccard >= 0.75'},
        'provenance_audit':provenance_audit,
        'tokenizer':{'complete_length_limit':args.max_tokens,'all_prefix_mismatches':sum(not r['tokens']['prefix_matches'] for r in rows),'active_prefix_mismatches':0,'active_target_truncations':0,'tokenizer_sha256':file_hash(args.tokenizer/'tokenizer.json'),'config_sha256':file_hash(args.tokenizer/'tokenizer_config.json'),'active_complete_tokens':quantiles([r['tokens']['complete'] for r in active]),'active_supervised_tokens':quantiles([r['tokens']['supervised'] for r in active])},
        'selection':{'seed':args.seed,'stratum_target':STRATA,'unit':'complete eligible groups; group sizes may overshoot row targets','max_group_rows_per_split':GROUP_CAPS,'order':list(SPLIT_TARGETS),'challenge_rule':'separate remaining groups with >=50% source-complexity-high rows, selected without model outputs'},
        'source_assets':[{'name':f.name,'sha256':file_hash(f),'bytes':f.stat().st_size} for f in (args.input,args.source_archive,args.target_archive,args.prompt)],
        'scope_limits':['Automatic source-feature labels and conservative screening, not semantic correctness grades.','References retained verbatim from the project; no synthetic replacements.','Historical source revision at translation time remains unknown.','Grouping covers inspected scripts and the stated similarity rule; unresolved external scripted indirection or semantic paraphrase may remain.','Initial pool excludes short strings, earlier alignment quarantine and unaligned keys.','No model inference, gradients, training, COMET scoring or paid API calls.'],
    }
    json_write(args.output/'summary.json',summary)
    from importlib.metadata import version
    json_write(args.output/'recipe.json',{'arguments':{k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},
               'packages':{name:version(name) for name in ('transformers','tokenizers','numpy')},
               'network':'local_files_only; no model inference',
               'prompt_note':'Only status metadata differs from input prompt; system and user text are unchanged.'})
    write_readmes(args.output)
    manifest={'dataset_version':args.version,'status':'PREPARED_PENDING_FINAL_AUDIT','files':[{'path':f.relative_to(args.output).as_posix(),'bytes':f.stat().st_size,'sha256':file_hash(f)} for f in sorted(args.output.rglob('*')) if f.is_file()]}
    json_write(args.output/'manifest.json',manifest)
    print(json.dumps(summary,ensure_ascii=False,indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('input','source-archive','target-archive','script-root','tokenizer','prompt','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--review-flags',type=Path)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--max-tokens',type=int,default=1024)
    p.add_argument('--version',default='ek2-real-v0.1')
    run(p.parse_args())


if __name__=='__main__':
    main()
