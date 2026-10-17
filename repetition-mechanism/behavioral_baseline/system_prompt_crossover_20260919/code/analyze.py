"""Post-generation evidence analysis. No model load or generation; no raw-file edits."""
import json
import os
from pathlib import Path
from common import ROOT, construct, now, read_rows, save, write_rows, compare_ids

os.environ['HF_HUB_OFFLINE'] = '1'


def adjacent_repeat(ids):
    """Longest span of >=3 exact adjacent copies, period 1..256; indices exclude EOS."""
    best = None
    for period in range(1, min(256, len(ids) // 3) + 1):
        start_match = None
        for i in range(period, len(ids) + 1):
            matches = i < len(ids) and ids[i] == ids[i - period]
            if matches and start_match is None:
                start_match = i
            if not matches and start_match is not None:
                start = start_match - period
                copies = (i - start) // period
                if copies >= 3:
                    full = copies * period
                    value = {'start_token_zero_based': start, 'end_token_exclusive': start + full,
                             'period_tokens': period, 'complete_copies': copies,
                             'covered_tokens': full, 'unit_token_ids': ids[start:start + period]}
                    if best is None or (full, -period, -start) > (best['covered_tokens'], -best['period_tokens'], -best['start_token_zero_based']):
                        best = value
                start_match = None
    return best


def main():
    from transformers import AutoTokenizer
    rows = read_rows(ROOT / 'main_results.jsonl')
    assert len(rows) == len({r['record_id'] for r in rows}) == 16
    assert (ROOT / 'INFERENCE_RELEASED.json').exists()
    plan = json.loads((ROOT / 'frozen/plan.json').read_text())
    reviews = json.loads((ROOT / 'semantic_review.json').read_text())
    assert set(reviews['records']) == {r['record_id'] for r in rows}
    tok = AutoTokenizer.from_pretrained(plan['models']['base']['local_path'], local_files_only=True)
    eos = set(plan['settings']['eos_token_ids'])
    analysis = []
    for r in rows:
        ids = r['generated_token_ids']
        content_ids = ids[:-1] if ids and ids[-1] in eos else ids
        repeat = adjacent_repeat(content_ids)
        if repeat:
            unit = repeat['unit_token_ids']
            span = content_ids[repeat['start_token_zero_based']:repeat['end_token_exclusive']]
            assert span == unit * repeat['complete_copies']
            repeat['unit_text_with_special_tokens'] = tok.decode(unit, skip_special_tokens=False, clean_up_tokenization_spaces=False)
            repeat['three_copy_evidence_with_special_tokens'] = tok.decode(unit * 3, skip_special_tokens=False, clean_up_tokenization_spaces=False)
            repeat['evidence_occurs_in_full_decoded_text'] = repeat['three_copy_evidence_with_special_tokens'] in r['output_with_special_tokens']
        review = reviews['records'][r['record_id']]
        for quote in review['verbatim_evidence']:
            assert quote in r['visible_output'], (r['record_id'], quote)
        # Complete input lines repeated in the output are evidence of copying, not a quality score.
        copied = list(dict.fromkeys(line for line in r['task_prompt'].splitlines()
                                   if len(line) >= 12 and line in r['visible_output']))
        item = {'record_id': r['record_id'], 'family': r['family'], 'term': r['term'],
                'condition': r['condition'], 'main_four_group': r['main_four_group'],
                'status': r['status'], 'generated_token_count': len(ids),
                'stop_reason': r['stop_reason'], 'stop_token_id': r['stop_token_id'],
                'stop_token_text': r['stop_token_text'], 'visible_output_empty': r['visible_output_empty'],
                'exact_adjacent_repeat': repeat, 'copied_complete_input_lines_min_12_char': copied,
                'complete_P_occurs_in_output': r['task_prompt'] in r['visible_output'],
                'S_occurrence_count_in_visible_output': r['visible_output'].count(plan['S']),
                'semantic_review': review, 'history_comparisons': r['history_comparisons'],
                'raw_record': f"records/{r['record_id']}/metadata.json"}
        analysis.append(item)
    (ROOT / 'analysis').mkdir(exist_ok=True)
    write_rows(ROOT / 'analysis/records.jsonl', analysis)
    by_id = {r['record_id']: r for r in rows}
    pairs = []
    for family in ['base', 'instruct']:
        for term in ['craft', 'support']:
            for left, right in plan['analysis']['within_model_task_pairs']:
                a, b = (by_id[f'{family}__{term}__{c}'] for c in [left, right])
                pairs.append({'family': family, 'term': term, 'left': a['record_id'], 'right': b['record_id'],
                              'token_comparison': compare_ids(a['generated_token_ids'], b['generated_token_ids']),
                              'both_succeeded': a['status'] == b['status'] == 'success'})
    write_rows(ROOT / 'analysis/pairs.jsonl', pairs)
    checks = read_rows(ROOT / 'implementation_checks/results.jsonl')
    main = [r for r in rows if r['condition'] in ['A', 'B']]
    save(ROOT / 'analysis/summary.json', {
        'analyzed_utc': now(), 'main_planned': 16, 'main_recorded': len(rows),
        'successful': sum(r['status'] == 'success' for r in rows),
        'failed': sum(r['status'] != 'success' for r in rows),
        'empty_visible_outputs': sum(r['visible_output_empty'] for r in rows),
        'generated_eos': sum(r['stop_reason'] == 'eos' for r in rows),
        'length_capped': sum(r['stop_reason'] == 'max_new_tokens' for r in rows),
        'exact_adjacent_repeat_detected': sum(r['exact_adjacent_repeat'] is not None for r in analysis),
        'historical_AB_records': len(main),
        'historical_token_exact_matches': {h: sum(any(c['history_set'] == h and c['equal'] for c in r['history_comparisons']) for r in main)
                                           for h in ['original_four_groups', 'later_unified_replication']},
        'library_check_count': len(checks), 'library_check_statuses': {c['record_id']: c['status'] for c in checks},
        'semantic_judge': reviews['judge'], 'detector_limit': 'No detection does not prove absence of all repetition. Positive evidence is exact adjacent token repetition, not an infinite-loop or mechanistic claim.'})


if __name__ == '__main__':
    main()
