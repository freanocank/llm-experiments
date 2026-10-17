#!/usr/bin/env python3
"""Read-only EK2 corpus triage; never edit frozen data or infer translation truth.

Reads only source fields and IDs from holdouts. All output goes to a fresh report
directory and is marked candidate evidence, not a trainable dataset.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from corpus_rules import HAN, WORDS, syntax_flags, visible
from inspect_paratranz_archive import parse_entry


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/prepared/ek2-real-v0.1'
V1 = ROOT / 'data/prepared/ek2-expanded-sft-v1'
V2 = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
MOD = Path('/home/researcher/Library/Application Support/Steam/steamapps/workshop/content/1158310/2887120253')
ASSETS = ROOT / 'resources/shared-project-assets-20260922/glossary.local.json'
SALT = 'ek2-data-work-v1:'


def rows(path: Path) -> list[dict]:
    with path.open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def norm(value: str) -> str:
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value)).strip().casefold()


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def write_jsonl(path: Path, objects: list[dict]) -> None:
    with path.open('w', encoding='utf-8') as stream:
        for obj in objects:
            stream.write(json.dumps(obj, ensure_ascii=False) + '\n')


def stable(row: dict) -> str:
    return hashlib.sha256((SALT + row['segment_id']).encode()).hexdigest()


def verify_manifest(directory: Path) -> None:
    manifest = json.loads((directory / 'manifest.json').read_text())
    for entry in manifest['files']:
        path = directory / entry['path']
        if not path.is_file() or sha(path) != entry['sha256']:
            raise ValueError(f'Frozen input differs from manifest: {path}')


def flags(row: dict, glossary: list[dict], limits: dict) -> list[str]:
    source, target = row['source'], row['target']
    result = ['syntax:' + x for x in syntax_flags(source, target)]
    words = len(WORDS.findall(visible(source)))
    han = len(HAN.findall(visible(target)))
    if words >= 5:
        ratio = han / words
        module = row['annotation']['text_type']
        lo, hi = limits[module]
        if ratio < lo:
            result.append('target_short_for_module')
        if ratio > hi:
            result.append('target_long_for_module')
    if row['annotation'].get('creative_candidate'):
        result.append('creative_candidate_rule')
    # Project names inside [script.GetValue] and $localization_keys$ are code,
    # not necessarily player-visible English words requiring Chinese surfaces.
    player_visible_source = visible(source)
    for term in glossary:
        if re.search(term['source_regex'], player_visible_source, re.IGNORECASE):
            if not any(v in target for v in term['observed_target_variants']):
                result.append('candidate_term_surface_absent:' + term['source'])
    return result


def module_limits(train: list[dict]) -> dict[str, tuple[float, float]]:
    ratios = defaultdict(list)
    for row in train:
        words = len(WORDS.findall(visible(row['source'])))
        if words >= 5:
            ratios[row['annotation']['text_type']].append(len(HAN.findall(visible(row['target']))) / words)
    result = {}
    for module, values in ratios.items():
        values.sort()
        result[module] = (values[max(0, int(len(values) * .01))],
                          values[min(len(values) - 1, int(len(values) * .99))])
    return result


def priority(row: dict, why: list[str], qe: float | None) -> int:
    score = 0
    for flag in why:
        if flag.startswith('syntax:'):
            score += 8
        elif flag.startswith('candidate_term_surface_absent:'):
            score += 4
        elif flag.startswith('target_'):
            score += 3
        elif flag == 'creative_candidate_rule':
            score += 1
    if row['annotation']['text_type'] in ('event_choice', 'event_narrative'):
        score += 1
    if qe is not None:
        score += 2
    return score


def select_diverse(candidates: list[dict], count: int, group_cap: int, existing: set[str]) -> list[dict]:
    selected = []
    per_group = Counter()
    for row in candidates:
        if row['segment_id'] in existing or per_group[row['leakage_group_id']] >= group_cap:
            continue
        selected.append(row)
        existing.add(row['segment_id'])
        per_group[row['leakage_group_id']] += 1
        if len(selected) >= count:
            break
    return selected


def script_hits(keys: list[str], report: Path) -> dict[str, list[dict]]:
    patterns = report / 'script-key-patterns.txt'
    patterns.write_text('\n'.join(keys) + '\n', encoding='utf-8')
    cmd = ['rg', '--color', 'never', '--no-heading', '-n', '-F', '-f', str(patterns),
           '--glob', '*.txt', '--glob', '!localization/**', str(MOD)]
    done = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if done.returncode not in (0, 1):
        raise RuntimeError(f'Script search failed: {done.stderr[:500]}')
    result = defaultdict(list)
    for match in done.stdout.splitlines():
        parts = match.split(':', 2)
        if len(parts) != 3 or not parts[1].isdigit():
            continue
        file, line, content = parts
        if content.lstrip().startswith('#'):
            continue
        # CK3 script comments are not live use evidence. Preserve only the
        # executable-looking portion; this still does not prove UI role.
        content = content.split('#', 1)[0]
        for key in keys:
            if re.search(r'(?<![\w.])' + re.escape(key) + r'(?![\w.])', content):
                if len(result[key]) < 8:
                    result[key].append({'file': str(Path(file).relative_to(MOD)),
                                        'line': int(line), 'line_text': content.strip()[:500],
                                        'evidence_kind': 'literal_script_reference_only'})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists():
        raise ValueError('Use a fresh output directory; never overwrite evidence')
    verify_manifest(BASE)
    verify_manifest(V2)
    out.mkdir(parents=True)
    inputs = {
        'base_manifest': BASE / 'manifest.json',
        'base_annotations': BASE / 'annotations.jsonl',
        'v1_decisions': V1 / 'selection_decisions.jsonl',
        'v2_manifest': V2 / 'manifest.json',
        'v2_train': V2 / 'canonical/train_sft.jsonl',
        'glossary_candidates': ASSETS,
    }
    write_json(out / 'input-manifest.json', {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'inputs': {name: {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}
                   for name, path in inputs.items()},
        'runner_sha256': sha(Path(__file__)),
        'mod_root': str(MOD),
        'scope': 'train_sft and reserve only for candidate decisions; holdouts only identity/source fingerprints',
    })
    annotations = rows(inputs['base_annotations'])
    by_id = {row['segment_id']: row for row in annotations}
    train = rows(inputs['v2_train'])
    decisions = rows(inputs['v1_decisions'])
    glossary = json.loads(ASSETS.read_text())
    if len(by_id) != 12427 or len(train) != 6928 or len(decisions) != 9255:
        raise ValueError('Frozen corpus count changed')
    train_ids = {r['segment_id'] for r in train}
    train_groups = {r['leakage_group_id'] for r in train}
    forbidden_ids, forbidden_groups = set(), set()
    for split in ('valid', 'test', 'challenge', 'train_grpo'):
        for row in rows(BASE / f'ids/{split}.jsonl'):
            forbidden_ids.add(row['segment_id'])
            forbidden_groups.add(row['leakage_group_id'])
    forbidden_sources = {norm(by_id[i]['source']) for i in forbidden_ids}
    if train_ids & forbidden_ids or train_groups & forbidden_groups:
        raise ValueError('Frozen train/holdout identity overlap')
    if {norm(r['source']) for r in train} & forbidden_sources:
        raise ValueError('Frozen train/holdout source overlap')
    qe_tail = []
    for decision in decisions:
        if 'qe_suspected_error_tail' in decision['reasons']:
            row = by_id[decision['segment_id']]
            if row['split'] != 'reserve' or row['leakage_group_id'] != decision['group_id']:
                raise ValueError('Reserve decision mismatch')
            if row['segment_id'] in forbidden_ids or row['leakage_group_id'] in forbidden_groups or norm(row['source']) in forbidden_sources:
                raise ValueError('Reserve candidate crosses frozen boundary')
            qe_tail.append((row, decision['MetricX_QE']))
    if len(qe_tail) != 2314:
        raise ValueError('QE tail count changed')
    limits = module_limits(train)
    for row in train:
        row['_flags'] = flags(row, glossary, limits)
        row['_priority'] = priority(row, row['_flags'], None)
    qe_scored = []
    for row, qe in qe_tail:
        temp = {**row, '_qe': qe}
        temp['_flags'] = flags(temp, glossary, limits)
        temp['_priority'] = priority(temp, temp['_flags'], qe)
        qe_scored.append(temp)
    novel_groups = {row['leakage_group_id'] for row in qe_scored} - train_groups
    selected_ids: set[str] = set()
    old_candidates = sorted(train, key=lambda r: (-r['_priority'], stable(r)))
    first = select_diverse(old_candidates, 100, 3, selected_ids)
    # Novel groups are first; choose one per group before a second pass.
    qe_candidates = sorted(qe_scored, key=lambda r: (r['leakage_group_id'] not in novel_groups,
                                                      -r['_priority'], r['_qe'], stable(r)))
    second = select_diverse(qe_candidates, 150, 2, selected_ids)
    creative_candidates = sorted(
        [r for r in train + qe_scored if r['annotation'].get('creative_candidate')
         and r['annotation']['text_type'] in ('event_choice', 'event_narrative', 'event_other')],
        key=lambda r: (-r['_priority'], stable(r)))
    third = select_diverse(creative_candidates, 50, 2, selected_ids)
    selected = [(r, 'existing_sft_risk') for r in first] + [(r, 'qe_tail_coverage') for r in second] + [(r, 'creative_context') for r in third]
    if len(selected) != 300 or len({r['segment_id'] for r, _ in selected}) != 300:
        raise ValueError(f'Candidate selection returned {len(selected)} rows')
    if {r['segment_id'] for r, _ in selected} & forbidden_ids:
        raise ValueError('Candidate ID leakage')
    if {r['leakage_group_id'] for r, _ in selected} & forbidden_groups:
        raise ValueError('Candidate group leakage')
    if {norm(r['source']) for r, _ in selected} & forbidden_sources:
        raise ValueError('Candidate exact source leakage')
    context_keys = [r['key'] for r, _ in selected]
    hits = script_hits(context_keys, out)
    source_file_cache = {}
    source_hash_cache = {}
    group_by_key = {(r['source_file'], r['key']): r['leakage_group_id'] for r in annotations}
    candidate_rows, context_rows, evidence_rows = [], [], []
    for rank, (row, tier) in enumerate(selected, 1):
        source_path = MOD / row['source_file']
        if source_path not in source_file_cache:
            source_file_cache[source_path] = source_path.read_text(encoding='utf-8-sig').splitlines() if source_path.is_file() else None
            source_hash_cache[source_path] = sha(source_path) if source_path.is_file() else None
        lines = source_file_cache[source_path]
        source_hash_match = source_hash_cache[source_path] == row['source_file_sha256']
        line_match = False
        neighbors = []
        if lines and source_hash_match and 1 <= row['source_line'] <= len(lines):
            parsed = parse_entry(lines[row['source_line'] - 1])
            line_match = bool(parsed and parsed[0] == row['key'] and parsed[1] == row['source'])
            for index in range(max(0, row['source_line'] - 9), min(len(lines), row['source_line'] + 8)):
                if index + 1 == row['source_line']:
                    continue
                other = parse_entry(lines[index])
                if other and group_by_key.get((row['source_file'], other[0])) == row['leakage_group_id']:
                    neighbors.append({'key': other[0], 'source': other[1], 'line': index + 1})
        script = hits.get(row['key'], [])
        context = {
            'segment_id': row['segment_id'], 'key': row['key'],
            'source_file': row['source_file'], 'source_line': row['source_line'],
            'source_file_sha256_frozen': row['source_file_sha256'],
            'source_file_sha256_live': source_hash_cache[source_path],
            'source_file_hash_match': source_hash_match,
            'source_line_matches_frozen': line_match,
            'existing_source_side_context': row.get('context'),
            'nearby_same_group_english': neighbors[:8],
            'literal_script_references': script,
            'ui_role': 'UNVERIFIED', 'speaker': 'UNVERIFIED',
            'context_certainty': 'SOURCE_FILE_MATCH_ONLY' if line_match else 'SOURCE_REVISION_UNVERIFIED',
        }
        context_rows.append(context)
        for item in script:
            evidence_rows.append({'segment_id': row['segment_id'], 'key': row['key'], **item})
        candidate_rows.append({
            'rank': rank, 'segment_id': row['segment_id'], 'tier': tier,
            'split_origin': row.get('original_split', row['split']),
            'leakage_group_id': row['leakage_group_id'],
            'module': row['annotation']['text_type'],
            'source': row['source'], 'original_target': row['target'],
            'source_file': row['source_file'], 'source_line': row['source_line'],
            'target_file': row['target_file'], 'target_line': row['target_line'],
            'key': row['key'], 'machine_flags': row['_flags'],
            'machine_priority': row['_priority'], 'MetricX_QE': row.get('_qe'),
            'source_hash_match': source_hash_match, 'source_line_match': line_match,
            'script_hit_count': len(script),
            'review_decision': 'PENDING_SEMANTIC_REVIEW', 'for_training': False,
        })
    write_jsonl(out / 'candidate-queue.jsonl', candidate_rows)
    write_jsonl(out / 'source-context.jsonl', context_rows)
    with (out / 'context-evidence.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=['segment_id', 'key', 'file', 'line', 'line_text', 'evidence_kind'])
        writer.writeheader(); writer.writerows(evidence_rows)
    term_rows = []
    for term in glossary:
        matching = [r for r in train if re.search(term['source_regex'], visible(r['source']), re.IGNORECASE)]
        variants = term['observed_target_variants']
        misses = [r['segment_id'] for r in matching if not any(v in r['target'] for v in variants)]
        term_rows.append({'source_term': term['source'], 'candidate_target_variants': ' / '.join(variants),
                          'training_source_rows': len(matching), 'without_listed_surface_count': len(misses),
                          'without_listed_surface_ids': ' '.join(misses[:30]),
                          'interpretation': 'surface-cooccurrence only; not terminology accuracy'})
    with (out / 'term-variants.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(term_rows[0]))
        writer.writeheader(); writer.writerows(term_rows)
    by_module = Counter(r['module'] for r in candidate_rows)
    by_tier = Counter(r['tier'] for r in candidate_rows)
    profile = {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'MACHINE_TRIAGE_COMPLETE_SEMANTIC_REVIEW_PENDING',
        'grain': 'one aligned real English/Chinese localization segment',
        'aligned_rows': len(annotations), 'v2_train_rows': len(train),
        'v2_train_groups': len(train_groups), 'qe_tail_rows': len(qe_tail),
        'qe_tail_novel_groups': len(novel_groups),
        'candidate_rows': len(candidate_rows), 'candidate_tiers': dict(by_tier),
        'candidate_modules': dict(by_module),
        'candidate_groups': len({r['leakage_group_id'] for r in candidate_rows}),
        'candidate_novel_groups': len({r['leakage_group_id'] for r, _ in selected if r['leakage_group_id'] in novel_groups}),
        'source_file_hash_matches': sum(r['source_hash_match'] for r in candidate_rows),
        'source_line_matches': sum(r['source_line_match'] for r in candidate_rows),
        'candidates_with_script_hit': sum(r['script_hit_count'] > 0 for r in candidate_rows),
        'holdout_grpo_overlap': {'segment_id': 0, 'leakage_group_id': 0, 'normalized_source': 0},
        'limits': ['Machine flags are retrieval priorities, not proof of translation error.',
                   'Literal script references do not establish UI role or speaker.',
                   'Original project translations remain unchanged.'],
    }
    write_json(out / 'profile.json', profile)
    write_json(out / 'output-manifest.json', {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'files': {p.name: {'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(out.iterdir()) if p.is_file()},
    })
    print(json.dumps(profile, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
