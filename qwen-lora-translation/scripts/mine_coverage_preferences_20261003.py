"""Training-only retrieval, not automatic correctness labeling or new generation."""
import hashlib
import re
from collections import Counter

from replay_pilot_support_20260927 import ROOT, item, read, read_jsonl, save, utc

OUT = ROOT / 'reports/coverage-preference-mining-20261003'
ORIGINAL = ROOT / 'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl'
OLD = ROOT / 'data/prepared/ek2-semantic-preference-v1-20260928/preference-pairs.json'
POOLS = [ROOT / f'runs/{name}/outputs/rollouts.local.jsonl' for name in [
    '2026-09-24_metricx_strong_sft_low_lr_01',
    '2026-09-27_metricx_half_lr_seed43_train_01',
    '2026-09-27_metricx_half_lr_seed44_train_01',
]]


def cues(row):
    source = row['source']
    roots = sorted(set(re.findall(r'\[([A-Za-z_][A-Za-z_0-9]*)\.', source)))
    found = []
    if row['source_visible_word_count'] >= 80:
        found.append('long_80words')
    if len(roots) >= 2:
        found.append('multiple_dynamic_entities')
    if re.search(r'\b(unless|only if|if|except|without|neither|no longer|not|cannot|never)\b', source, re.I):
        found.append('condition_or_negation_cue')
    return found, roots


def main():
    assert not OUT.exists(), 'Never overwrite a review batch'
    OUT.mkdir()
    save(OUT / 'plan.json', {
        'utc': utc(), 'status': 'REGISTERED_BEFORE_REVIEW_AND_NEW_UPDATES',
        'hypothesis': 'Broader source-supported long-text, actor/recipient and condition pairs may address missing coverage in the old27 pilot.',
        'sources': [item(ORIGINAL), item(OLD)] + [item(p) for p in POOLS],
        'selection': 'All new long80 or multiple-dynamic-root training rows with an eligible saved negative; plus up to32 remaining condition/negation rows, deterministic coverage42 SHA order. One candidate per source: highest cached MetricX raw across the three frozen historical pools, then path/index. Scores only retrieve candidates, never establish truth.',
        'candidate_eligibility': 'Unchanged saved nonempty EOS output, different from unchanged project target. No generation, target rewriting or held-out retrieval. Complete tokenizer capacity checked before training.',
        'review': 'Read complete source, original target and selected candidate. Accept only a concrete source-supported error in the candidate and no material source-content error in the chosen original. Style, lexical similarity, module heuristics and scores alone do not establish preference. Uncertain functional UI translation excluded.',
        'prior_review': 'Retain prior review notes for the same source; a newly selected negative does not erase an earlier defect in the original target.',
        'minimum_for_new_training': {'new_pairs': 12, 'long80_pairs': 3, 'multi_root_pairs': 3},
        'if_insufficient': 'Do not lower the criterion. Record coverage limitation and inspect a separately registered second candidate batch, or use a narrower supported experiment.',
        'comparison_if_qualified': 'Union accepted new pairs and old27; same parent, data/order,2 passes,LR1e-6, fresh Adam. Positive-only SFT versus pureDPO beta0.1. Old27 runs secondary historical comparisons; dataset size/token budget changes prevent attributing gains to coverage alone.',
        'human_gold': False, 'challenge_read': False, 'dev_regression_used_for_training_selection': False,
        'automatic_monitoring': False, 'new_API_calls': 0,
    }, exclusive=True)
    rows = read_jsonl(ORIGINAL)
    canonical = {r['segment_id']: r for r in rows}
    assert len(canonical) == len(rows) == 1003
    old_ids = {r['segment_id'] for r in read(OLD)}
    previous = {}
    for path in sorted((ROOT / 'reports/semantic-preference-mining-20260928').glob('review-round[123].json')):
        for row in read(path):
            previous[row['segment_id']] = {k: row[k] for k in ['decision', 'review_reason', 'error_category']}
    candidates = {}
    counts = {}
    for path in POOLS:
        groups = read_jsonl(path); counts[str(path.relative_to(ROOT))] = len(groups)
        assert len(groups) == 1003 and len({g['segment_id'] for g in groups}) == 1003
        for g in groups:
            r = canonical[g['segment_id']]
            assert r['source'] == g['source'] and r['target'] == g['reference']
            if r['segment_id'] in old_ids:
                continue
            labels, roots = cues(r)
            if not labels:
                continue
            for i, candidate in enumerate(g['candidates']):
                if candidate['stop_reason'] != 'eos' or not candidate['raw_text'].strip() or candidate['raw_text'].strip() == r['target'].strip():
                    continue
                key = (candidate['metricx_raw'], str(path), -i)
                prior = candidates.get(r['segment_id'])
                if prior is None or key > prior[0]:
                    candidates[r['segment_id']] = (key, {
                        'segment_id': r['segment_id'], 'key': r['key'], 'group_id': r['leakage_group_id'],
                        'module': r['module'], 'source': r['source'], 'project_target': r['target'],
                        'rejected_candidate': candidate['raw_text'], 'source_cues': labels, 'dynamic_roots': roots,
                        'visible_source_words': r['source_visible_word_count'], 'cached_metricx_raw': candidate['metricx_raw'],
                        'negative_file': str(path.relative_to(ROOT)), 'rollout_step': g['step'], 'candidate_index': i,
                        'candidate_stop': candidate['stop_reason'], 'chosen_provenance': 'unaltered authorized project translation',
                        'rejected_provenance': 'unaltered existing local training rollout output',
                        'prior_source_review': previous.get(r['segment_id']), 'decision': 'NOT_REVIEWED',
                    })
    eligible = [v[1] for v in candidates.values()]
    coverage = [r for r in eligible if any(c in r['source_cues'] for c in ['long_80words', 'multiple_dynamic_entities'])]
    other = [r for r in eligible if r not in coverage]
    hashed = lambda r: hashlib.sha256(('coverage42:' + r['segment_id']).encode()).hexdigest()
    selected = sorted(coverage, key=lambda r: ('long_80words' not in r['source_cues'], hashed(r))) + sorted(other, key=hashed)[:32]
    for index, row in enumerate(selected, 1):
        row['review_index'] = index
    save(OUT / 'candidates.json', selected, exclusive=True)
    save(OUT / 'profile.json', {'utc': utc(), 'canonical_rows': len(rows), 'historical_rows': counts,
        'eligible_new_sources': len(eligible), 'selected_review_rows': len(selected),
        'retrieval_cues': dict(Counter(c for r in selected for c in r['source_cues'])),
        'note': 'Risk-enriched retrieval cues, not gold semantic labels or corpus error rates.'}, exclusive=True)
    print(read(OUT / 'profile.json'))


if __name__ == '__main__':
    main()
