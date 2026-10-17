#!/usr/bin/env python3
"""Stage local English/Chinese EK2 text by file and key; never claim human QA.

Reads frozen ZIPs, writes a new local-only candidate directory and a metadata
report. Does not modify game files, train models, assign final splits, or use
Chinese backtranslation to manufacture missing English.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

from inspect_paratranz_archive import (
    BRACKET, EVENT, HAN, HEADER, REFERENCE, module_for, parse_entry, visible_text,
)


def digest_bytes(value):
    return hashlib.sha256(value).hexdigest()


def read_rows(archive, target=False):
    rows, files, issues = [], [], []
    with zipfile.ZipFile(archive) as bundle:
        for info in bundle.infolist():
            path = info.filename
            if not path.endswith('.yml'):
                continue
            if PurePosixPath(path).is_absolute() or '..' in PurePosixPath(path).parts:
                raise ValueError('Unsafe archive path')
            raw = bundle.read(info)
            file_hash = digest_bytes(raw)
            active = '/暂不启用/' not in path
            if target and not active:
                continue
            expected = 'l_simp_chinese' if target else 'l_english'
            lines = raw.decode('utf-8-sig').splitlines()
            headers = [m[1] for line in lines if (m := HEADER.match(line))]
            if headers != [expected]:
                issues.append({'file': path, 'reason': 'unexpected_locale_header', 'headers': headers})
                continue
            files.append({'path': path, 'sha256': file_hash, 'bytes': len(raw)})
            for number, line in enumerate(lines, 1):
                if not line.strip() or line.lstrip().startswith('#') or HEADER.match(line):
                    continue
                entry = parse_entry(line)
                if not entry:
                    issues.append({'file': path, 'line': number, 'reason': 'unparsed_line'})
                    continue
                key, value, _ = entry
                rows.append({'file': path, 'line': number, 'key': key, 'text': value,
                             'file_sha256': file_hash})
    return rows, files, issues


def english_path(path):
    if path.startswith('utf8/'):
        path = path[len('utf8/'):]
    return path.replace('/simp_chinese/', '/english/').replace('_l_simp_chinese.yml', '_l_english.yml')


def resolve(row, by_path_key, by_key):
    candidates = by_path_key.get((english_path(row['file']), row['key']), [])
    if candidates:
        return ('path_and_key', candidates[0]) if len(candidates) == 1 else ('ambiguous_path_key', None)
    candidates = by_key.get(row['key'], [])
    if len(candidates) == 1:
        return 'unique_key_different_path', candidates[0]
    if len(candidates) > 1:
        return 'ambiguous_global_key', None
    return 'unmatched_key', None


def pair_checks(source, target):
    flags = []
    sv, tv = visible_text(source), visible_text(target)
    words = re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", sv)
    if Counter(BRACKET.findall(source)) != Counter(BRACKET.findall(target)):
        flags.append('bracket_expression_difference_review')
    if Counter(REFERENCE.findall(source)) != Counter(REFERENCE.findall(target)):
        flags.append('reference_difference_review')
    numbers = lambda s: Counter(re.findall(r'(?<!\w)[+-]?\d+(?:[.,]\d+)*(?:%)?', s))
    if numbers(sv) != numbers(tv):
        flags.append('visible_number_difference_review')
    if len(words) >= 20 and len(HAN.findall(tv)) < 5:
        flags.append('very_short_target_for_long_source_review')
    if HAN.search(sv):
        flags.append('han_in_english_source_review')
    if len(words) > 200:
        flags.append('long_source_token_budget_review')
    return flags, len(words), len(tv)


def run(source_zip, target_zip, output, report):
    if output.exists() or report.exists():
        raise ValueError('Use new output and report directories; refusing overwrite')
    source_rows, source_files, source_issues = read_rows(source_zip)
    target_rows, target_files, target_issues = read_rows(target_zip, target=True)
    by_path_key, by_key = defaultdict(list), defaultdict(list)
    for row in source_rows:
        by_path_key[(row['file'], row['key'])].append(row)
        by_key[row['key']].append(row)
    output.mkdir(parents=True)
    report.mkdir(parents=True)
    totals, flags_total, tiers = Counter(), Counter(), Counter()
    module_tiers = defaultdict(Counter)
    english_used = set()
    preview, review_examples = [], []
    candidate_sources = Counter()
    candidate_namespace_counts = Counter()
    handles = {name: (output / name).open('x', encoding='utf8') for name in
               ['alignment_index.jsonl', 'prose_candidates.jsonl', 'review_queue.jsonl']}
    try:
        for target in target_rows:
            method, source = resolve(target, by_path_key, by_key)
            totals[method] += 1
            segment_id = 'EK2-' + digest_bytes((target['file'] + '\0' + target['key']).encode())[:20]
            module = module_for(target['file'])
            item = {'segment_id': segment_id, 'target_file': target['file'], 'target_line': target['line'],
                    'key': target['key'], 'alignment_method': method, 'module_heuristic': module,
                    'source_file': source['file'] if source else None,
                    'source_line': source['line'] if source else None}
            tier, flags, word_count, target_chars = 'unresolved_alignment', [], 0, 0
            if source:
                english_used.add((source['file'], source['key']))
                flags, word_count, target_chars = pair_checks(source['text'], target['text'])
                if not source['text'].strip() or not target['text'].strip():
                    tier = 'empty_source_or_target'
                elif not HAN.search(visible_text(target['text'])):
                    tier = 'no_visible_chinese_review_or_nonlinguistic'
                elif module == 'names_dynasties_titles' or word_count < 5:
                    tier = 'names_or_short_text_secondary_pool'
                elif method != 'path_and_key':
                    tier = 'path_change_review'
                elif flags:
                    tier = 'prose_requires_targeted_review'
                else:
                    tier = 'prose_candidate_pending_version_and_human_review'
                flags_total.update(flags)
            item.update({'candidate_tier': tier, 'review_flags': flags,
                         'source_visible_word_count': word_count, 'target_visible_characters': target_chars})
            handles['alignment_index.jsonl'].write(json.dumps(item, ensure_ascii=False) + '\n')
            tiers[tier] += 1
            module_tiers[module][tier] += 1
            if tier in ('prose_candidate_pending_version_and_human_review', 'prose_requires_targeted_review', 'path_change_review'):
                event = EVENT.match(target['key'])
                group_hint = ('namespace:' + event[1]) if event else ('file:' + english_path(target['file']))
                pair = {**item, 'project_id': 'PARATRANZ_5600_EK2', 'source': source['text'], 'target': target['text'],
                        'source_locale': 'en', 'target_locale': 'zh-Hans', 'platform_stage': None,
                        'context': None, 'source_file_sha256': source['file_sha256'],
                        'target_file_sha256': target['file_sha256'], 'group_hint': group_hint,
                        'group_hint_verified': False, 'split': None, 'synthetic': False,
                        'independent_human_review': False, 'export_source_revision_match': 'UNVERIFIED'}
                name = 'prose_candidates.jsonl' if tier.startswith('prose_candidate_') else 'review_queue.jsonl'
                handles[name].write(json.dumps(pair, ensure_ascii=False) + '\n')
                if name == 'prose_candidates.jsonl':
                    candidate_sources[re.sub(r'\s+', ' ', source['text']).strip().casefold()] += 1
                    candidate_namespace_counts[group_hint] += 1
                    if len(preview) < 12 and module in ('events', 'lore_concepts', 'mechanics_items', 'decisions'):
                        preview.append(pair)
                elif len(review_examples) < 8:
                    review_examples.append({'segment_id': segment_id, 'key': target['key'], 'flags': flags, 'method': method})
    finally:
        for stream in handles.values():
            stream.close()
    summary = {
        'schema_version': 1, 'created_at_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'source_archive': {'name': source_zip.name, 'sha256': digest_bytes(source_zip.read_bytes())},
        'target_archive': {'name': target_zip.name, 'sha256': digest_bytes(target_zip.read_bytes())},
        'source_files': len(source_files), 'source_rows': len(source_rows),
        'target_active_files': len(target_files), 'target_active_rows': len(target_rows),
        'source_parse_issues': source_issues, 'target_parse_issues': target_issues,
        'alignment_counts': dict(totals), 'candidate_tiers': dict(tiers),
        'module_candidate_tiers': {k: dict(v) for k, v in sorted(module_tiers.items())},
        'review_flags_nonexclusive': dict(flags_total),
        'source_file_key_duplicates': sum(len(v) > 1 for v in by_path_key.values()),
        'source_file_keys_not_used_in_target_alignment': len(set(by_path_key) - english_used),
        'candidate_duplicate_source_groups': sum(n > 1 for n in candidate_sources.values()),
        'candidate_rows_in_duplicate_source_groups': sum(n for n in candidate_sources.values() if n > 1),
        'candidate_group_hints': len(candidate_namespace_counts),
        'largest_candidate_group_hints': candidate_namespace_counts.most_common(12),
        'review_example_keys': review_examples,
        'status': 'STRUCTURALLY_ALIGNED_CANDIDATES_NO_FINAL_SPLITS_NO_LINGUISTIC_CERTIFICATION',
        'limits': ['Matching localization keys does not prove source revision equality or translation accuracy.',
                   'Bracket and reference differences are review flags, not automatic translation errors: some CK3 functions contain translatable display arguments.',
                   'Five English words is a provisional prose-pool filter, not a difficulty or quality grade.',
                   'Near duplicates, shared event chains and template variants still need grouping before any split.',
                   'No platform review states or bilingual termbase are supplied.'],
        'outputs': [],
    }
    for path in sorted(output.iterdir()):
        summary['outputs'].append({'filename': path.name, 'bytes': path.stat().st_size,
                                   'sha256': digest_bytes(path.read_bytes())})
    (output / 'preview_12.local.json').write_text(json.dumps(preview, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    (report / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    (report / 'source_files.jsonl').write_text(''.join(json.dumps(f, ensure_ascii=False) + '\n' for f in source_files), encoding='utf8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-zip', type=Path, required=True)
    parser.add_argument('--target-zip', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    summary = run(args.source_zip, args.target_zip, args.output, args.report)
    print(json.dumps({k: summary[k] for k in ('source_files', 'source_rows', 'target_active_rows', 'alignment_counts', 'candidate_tiers')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
