#!/usr/bin/env python3
"""Inspect a ParaTranz game-ready ZIP without extracting or executing its files.

This is a localization-file inventory, not a bilingual importer, a full CK3
parser, a linguistic quality score, or a train/test splitter. No model calls.
Only metadata, counts and localization keys are written to the report directory.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile


ENTRY = re.compile(r'^\s*(?P<key>[^\s:#"]+)\s*:\s*(?P<version>\d*)\s*"(?P<rest>.*)$')
HEADER = re.compile(r'^\s*(l_[A-Za-z_]+):\s*$')
HAN = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff]')
EVENT = re.compile(r'^(.+?)\.(\d{3,6})(?:\.|$)')
BRACKET = re.compile(r'\[[^\[\]]*\]')
REFERENCE = re.compile(r'\$[^$\r\n]+\$')
ICON = re.compile(r'@[^@!\s]+!')
MARKUP = re.compile(r'#!|#[A-Za-z_][A-Za-z_0-9]*(?=\s|$)')


def parse_entry(line):
    """Keep raw escape sequences; find an outer quote with only a comment after it."""
    match = ENTRY.match(line)
    if not match:
        return None
    rest = match['rest']
    escaped = False
    for position, char in enumerate(rest):
        if char == '"' and not escaped:
            suffix = rest[position + 1:].strip()
            if not suffix or suffix.startswith('#'):
                return match['key'], rest[:position], suffix
        escaped = char == '\\' and not escaped
    return None


def module_for(path):
    """Filename heuristics only; individual rows can serve different modules."""
    p = path.lower()
    if p.endswith('.txt'):
        return 'history_scripts'
    if any(s in p for s in ('/events/', '/hold_court_events/', '_events_', '_event_')):
        return 'events'
    if '/decisions/' in p or '_decisions_' in p:
        return 'decisions'
    if any(s in p for s in ('/names/', '/dynasties/', '/titles/', '_autonames_', '_nicknames_')):
        return 'names_dynasties_titles'
    if '/religion/' in p or '/culture/' in p:
        return 'religion_culture'
    if 'glossary' in p or 'game_concepts' in p:
        return 'lore_concepts'
    if any(s in p for s in ('/interactions/', 'magic', 'trait', 'lifestyle', 'modifier', 'artifact', 'building')):
        return 'mechanics_items'
    return 'other_ui_mixed'


def visible_text(value):
    # Remove several known structures for a rough content profile, not rendering.
    for pattern in (BRACKET, REFERENCE, ICON, MARKUP):
        value = pattern.sub('', value)
    return value.replace('\\n', ' ').replace('\\t', ' ').strip()


def row_features(value):
    visible = visible_text(value)
    tokens = len(BRACKET.findall(value)) + len(REFERENCE.findall(value))
    cjk = len(HAN.findall(visible))
    return {
        'empty_value': not value.strip(),
        'has_visible_han': bool(cjk),
        'latin_without_visible_han': not cjk and bool(re.search('[A-Za-z]', visible)),
        'no_visible_letters': not re.search(r'[A-Za-z\u3400-\u4dbf\u4e00-\u9fff]', visible),
        'short_han_value_1_to_8_chars': bool(cjk) and len(visible) <= 8,
        'long_value_200_plus_chars': len(visible) >= 200,
        'dynamic_bracket': bool(BRACKET.search(value)),
        'dollar_reference': bool(REFERENCE.search(value)),
        'formatting_markup': bool(MARKUP.search(value)),
        'icon': bool(ICON.search(value)),
        'escaped_newline': '\\n' in value,
        'complex_dynamic_3plus': tokens >= 3,
        'visible_characters': len(visible),
    }


def quantiles(values):
    if not values:
        return {}
    seq = sorted(values)
    return {name: seq[round((len(seq) - 1) * q)] for name, q in
            [('min', 0), ('p50', .5), ('p90', .9), ('p95', .95), ('p99', .99), ('max', 1)]}


def inspect(archive):
    file_rows, rows, issues = [], [], []
    headers = Counter()
    namespaces = defaultdict(lambda: {'files': set(), 'events': set(), 'rows': 0})
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        if len({i.filename for i in members}) != len(members):
            raise ValueError('Duplicate ZIP member paths')
        if sum(i.file_size for i in members) > 100_000_000:
            raise ValueError('Archive exceeds this metadata inspector size limit')
        for info in members:
            path = info.filename
            if PurePosixPath(path).is_absolute() or '..' in PurePosixPath(path).parts:
                raise ValueError('Unsafe ZIP member path')
            data = bundle.read(info)  # zipfile also checks each CRC while reading.
            text = data.decode('utf-8-sig')
            active = '/暂不启用/' not in path
            module = module_for(path)
            meta = {'path': path, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                    'active_path': active, 'module_heuristic': module, 'rows': 0,
                    'locale_headers': [], 'unparsed_content_lines': 0, 'inline_comments': 0}
            if not path.endswith('.yml'):
                meta['handling'] = 'not parsed as translation pairs'
                file_rows.append(meta)
                continue
            counts = Counter()
            for line_no, line in enumerate(text.splitlines(), 1):
                if not line.strip() or line.lstrip().startswith('#'):
                    continue
                header = HEADER.match(line)
                if header:
                    meta['locale_headers'].append(header[1])
                    headers[header[1]] += 1
                    continue
                parsed = parse_entry(line)
                if parsed is None:
                    meta['unparsed_content_lines'] += 1
                    issues.append({'file': path, 'line': line_no, 'reason': 'unparsed_localization_line'})
                    continue
                key, value, comment = parsed
                features = row_features(value)
                row = {'file': path, 'line': line_no, 'key': key, 'value': value,
                       'active_path': active, 'module': module, **features}
                rows.append(row)
                counts.update(k for k, v in features.items() if isinstance(v, bool) and v)
                meta['rows'] += 1
                meta['inline_comments'] += bool(comment)
                event = EVENT.match(key)
                if event and active:
                    group = namespaces[event[1]]
                    group['files'].add(path)
                    group['events'].add(event[1] + '.' + event[2])
                    group['rows'] += 1
            meta['features'] = dict(counts)
            file_rows.append(meta)

    by_file_key, by_active_key = defaultdict(list), defaultdict(list)
    for row in rows:
        by_file_key[(row['file'], row['key'])].append(row)
        if row['active_path']:
            by_active_key[row['key']].append(row)
    duplicate_file_keys = [v for v in by_file_key.values() if len(v) > 1]
    active_cross_keys = [v for v in by_active_key.values() if len({r['file'] for r in v}) > 1]
    target_values = Counter(re.sub(r'\s+', ' ', r['value']).strip() for r in rows if r['active_path'])
    feature_totals = Counter()
    modules = defaultdict(lambda: Counter())
    for row in rows:
        if row['active_path']:
            feature_totals.update(k for k, v in row.items() if isinstance(v, bool) and v and k != 'active_path')
        segment = ('active/' if row['active_path'] else 'inactive/') + row['module']
        modules[segment]['rows'] += 1
        modules[segment]['has_visible_han'] += row['has_visible_han']
        modules[segment]['latin_without_visible_han'] += row['latin_without_visible_han']
    for f in file_rows:
        segment = ('active/' if f['active_path'] else 'inactive/') + f['module_heuristic']
        modules[segment]['files'] += 1
    active_rows = [r for r in rows if r['active_path']]
    payload = archive.read_bytes()
    summary = {
        'schema_version': 1, 'checked_at_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'archive': {'filename': archive.name, 'bytes': len(payload), 'sha256': hashlib.sha256(payload).hexdigest(),
                    'member_count': len(file_rows), 'uncompressed_bytes': sum(f['bytes'] for f in file_rows),
                    'extensions': dict(Counter(PurePosixPath(f['path']).suffix for f in file_rows)),
                    'zip_crc_and_utf8_decode': 'PASS'},
        'locale_headers': dict(headers),
        'path_scope': {'active_files': sum(f['active_path'] for f in file_rows),
                       'inactive_files': sum(not f['active_path'] for f in file_rows)},
        'parsed_yml_rows': len(rows), 'active_yml_rows': len(active_rows),
        'inactive_yml_rows': len(rows) - len(active_rows),
        'unparsed_content_lines': len(issues), 'parse_issues': issues,
        'active_features_nonexclusive': dict(feature_totals),
        'module_counts_filename_heuristic': {k: dict(v) for k, v in sorted(modules.items())},
        'active_visible_character_quantiles': quantiles([r['visible_characters'] for r in active_rows]),
        'duplicates': {
            'file_key_duplicate_groups': len(duplicate_file_keys),
            'file_key_rows_in_duplicate_groups': sum(map(len, duplicate_file_keys)),
            'active_key_groups_in_multiple_files': len(active_cross_keys),
            'active_rows_in_cross_file_key_groups': sum(map(len, active_cross_keys)),
            'active_cross_file_keys_with_different_values': sum(len({r['value'] for r in v}) > 1 for v in active_cross_keys),
            'active_normalized_target_values_occurring_multiple_times': sum(n > 1 for n in target_values.values()),
            'active_rows_in_repeated_target_values': sum(n for n in target_values.values() if n > 1),
            'interpretation': 'Target repetition and localization overrides are not proof of source leakage; resolve using original source/file provenance.',
        },
        'event_namespace_inventory': {'active_namespaces': len(namespaces),
                                      'active_event_ids': sum(len(g['events']) for g in namespaces.values()),
                                      'rows_with_event_id_pattern': sum(g['rows'] for g in namespaces.values()),
                                      'semantic_story_chains_verified': False},
        'readiness': {'aligned_bilingual_dataset': False, 'review_stage_fields': False,
                      'explicit_english_locale_files': any(k.startswith('l_english') for k in headers),
                      'tmx_tbx_json_csv_files': [f['path'] for f in file_rows if PurePosixPath(f['path']).suffix in ('.json', '.jsonl', '.tmx', '.tbx', '.csv')],
                      'paratranz_termbase': 'NOT_PRESENT_AS_STRUCTURED_BILINGUAL_ASSET',
                      'glossary_named_files': [f['path'] for f in file_rows if 'glossary' in f['path'].lower()],
                      'training_split': 'NOT_CREATED_MISSING_ALIGNED_SOURCE'},
        'limits': ['Not a game-engine parser or linguistic review.',
                   'A Han character or a Latin-only string is not a quality or translation-completion label.',
                   'Module and event namespace labels are filename/key heuristics, not verified semantic groups.',
                   'Target-side complexity is provisional; final difficulty uses original English and context.',
                   'No reference texts were synthesized or backtranslated to replace the missing originals.'],
    }
    groups = [{'namespace': name, 'rows': g['rows'], 'event_ids': sorted(g['events']), 'files': sorted(g['files']),
               'status': 'CANDIDATE_ONLY_NOT_A_VERIFIED_STORY_CHAIN'} for name, g in sorted(namespaces.items())]
    return summary, file_rows, groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output already exists; use a new version directory.')
    summary, files, groups = inspect(args.archive)
    args.output.mkdir(parents=True)
    (args.output / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    for name, records in [('files.jsonl', files), ('event_namespaces.jsonl', groups)]:
        with (args.output / name).open('x', encoding='utf8') as stream:
            for row in records:
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(json.dumps({'report': str(args.output), 'files': len(files), 'parsed_yml_rows': summary['parsed_yml_rows'],
                      'active_yml_rows': summary['active_yml_rows'], 'unparsed_lines': summary['unparsed_content_lines'],
                      'bilingual_pairs_ready': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
