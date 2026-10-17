"""Bounded second batch of unchanged negatives for clean multi-root sources."""
from mine_coverage_preferences_20261003 import OUT, ORIGINAL, POOLS
from replay_pilot_support_20260927 import ROOT, read, read_jsonl, save, utc


def main():
    assert not read(OUT / 'review-round1-summary.json')['minimum_multiroot3_met']
    first = read(OUT / 'review-round1.json')
    # Original targets in these first-batch rows were source-supported, but the selected
    # negative did not exhibit a strong error. Acceptance thresholds do not change.
    indices = [18, 37, 38, 39, 44, 46, 48, 50, 53, 54, 55, 57, 58, 59]
    rows = [r for r in first if r['review_index'] in indices]
    assert len(rows) == len(indices) and all('multiple_dynamic_entities' in r['source_cues'] for r in rows)
    save(OUT / 'round2-plan.json', {'utc': utc(), 'reason': 'Only2 reliable multi-root pairs; do not presume poor MetricX means wrong.',
        'source_review_indices': indices, 'max_new_candidates_per_source': 2, 'max_total_candidates': 28,
        'selection': 'Same frozen three rollout pools. Distinct EOS alternatives excluding first selected text, descending cached MetricX raw then file/index. Same source-grounded criteria.',
        'training': 'NOT_STARTED', 'if_no_new_reliable_role_pair': 'Record failure of the multi-root coverage goal. Do not reduce its threshold; run a separately named long/condition expansion with that narrower scope, or stop that branch.',
        'target_rewrites': 0, 'new_generations': 0, 'challenge_read': False}, exclusive=True)
    by_id = {r['segment_id']: r for r in rows}
    pool = {sid: {} for sid in by_id}
    for path in POOLS:
        for g in read_jsonl(path):
            if g['segment_id'] not in by_id:
                continue
            source = by_id[g['segment_id']]
            assert source['source'] == g['source'] and source['project_target'] == g['reference']
            for i, c in enumerate(g['candidates']):
                if c['stop_reason'] != 'eos' or not c['raw_text'].strip() or c['raw_text'].strip() in [source['project_target'].strip(), source['rejected_candidate'].strip()]:
                    continue
                r = {**source, 'rejected_candidate': c['raw_text'], 'cached_metricx_raw': c['metricx_raw'],
                     'negative_file': str(path.relative_to(ROOT)), 'rollout_step': g['step'], 'candidate_index': i,
                     'first_round_index': source['review_index'], 'decision': 'NOT_REVIEWED'}
                key = (c['metricx_raw'], str(path), -i)
                old = pool[g['segment_id']].get(c['raw_text'])
                if old is None or key > old[0]:
                    pool[g['segment_id']][c['raw_text']] = (key, r)
    chosen = []
    for row in rows:
        values = sorted(pool[row['segment_id']].values(), key=lambda p:p[0], reverse=True)[:2]
        chosen += [p[1] for p in values]
    for index, row in enumerate(chosen, 93):
        row['review_index'] = index
    save(OUT / 'candidates-round2.json', chosen, exclusive=True)
    print({'candidates': len(chosen), 'first': 93, 'last': 92 + len(chosen)})
    for row in chosen:
        print({k: row[k] for k in ['review_index', 'first_round_index', 'source', 'project_target', 'rejected_candidate']})


if __name__ == '__main__':
    main()
