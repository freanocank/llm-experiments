"""Reuse all previously selected cases and inspect bounded new score extremes.

This is an exploratory review, never an estimate of the population error rate.
"""
from ul_context_refresh_support_20261009 import *


def main():
    assert read(REPORT / 'independent-audit.json')['status'] == 'PASS'
    target = REPORT / 'selected-cases.json'
    assert not target.exists()
    old = read(OLD_REPORT / 'selected-cases.json')['rows']
    selected = []
    for split in ['dev200', 'regression300']:
        rows = read(REPORT / (split + '.comparison.json'))
        lookup = {r['segment_id']: r for r in rows}
        seen = set()

        def add(row, reason):
            if row['segment_id'] in seen:
                return
            seen.add(row['segment_id'])
            selected.append({'split': split, 'selection_reason': reason, **row,
                             'assistant_review': 'PENDING', 'human_review': 'NOT_RUN'})

        for r in old:
            if r['split'] == split:
                add(lookup[r['segment_id']], 'fixed_previous61_case:' + r['selection_reason'])
        delta = lambda r: r['COMET']['ul_context_refresh61_dpo'] - r['COMET']['error_token_ul61_dpo']
        for r in sorted(rows, key=lambda r: (-delta(r), r['segment_id']))[:2]:
            add(r, 'refreshed_context_minus_original_context_UL_top2_COMET_gain_not_gold')
        for r in sorted(rows, key=lambda r: (delta(r), r['segment_id']))[:2]:
            add(r, 'refreshed_context_minus_original_context_UL_top2_COMET_drop_not_gold')
        flagged = [r for r in rows if r['checks']['ul_context_refresh61_dpo']['syntax_review_flags']
                   or r['checks']['ul_context_refresh61_dpo']['large_dynamic_repetition'] or r['literal_checks']['ul_context_refresh61_dpo']['missing_literals'] or r['literal_checks']['ul_context_refresh61_dpo']['added_literals']]
        for r in flagged:
            add(r, 'all_refreshed_UL_structural_candidates_not_truth')
    save(target, {'status': 'SELECTED_AWAITING_FULL_TEXT_REVIEW',
                  'policy': 'all61 prior fixed cases + top2 up/down COMET per split + allnew structural flags; deduplicated',
                  'fixed_prior_cases': item(OLD_REPORT / 'selected-cases.json'),
                  'scope': 'POSTHOC_EXPLORATORY_NOT_RANDOM_POPULATION_ERROR_ESTIMATE',
                  'rows': selected, 'human_gold': False}, exclusive=True)
    folder = REPORT / 'case-review-batches'
    folder.mkdir(exist_ok=False)
    for n, start in enumerate(range(0, len(selected), 4), 1):
        lines = []
        for i, r in enumerate(selected[start:start + 4], start + 1):
            lines += [f'CASE {i} · {r["split"]} · {r["segment_id"]} · {r["selection_reason"]}',
                      'SOURCE: ' + r['source'], 'REFERENCE: ' + r['reference']]
            for key in ['deployment61_dpo', 'error_token_ul61_dpo', 'ul_context_refresh61_dpo']:
                lines.append(f'{key} (COMET={r["COMET"][key]}): {r["translations"][key]}')
            lines.append('')
        (folder / f'{n:02}.txt').write_text('\n'.join(lines))
    print({'selected_cases': len(selected), 'batches': n, 'human_review': 'NOT_RUN'})


if __name__ == '__main__':
    main()
