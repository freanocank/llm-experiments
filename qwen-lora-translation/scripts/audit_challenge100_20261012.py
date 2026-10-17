"""Independent readback of original tokens and metric aggregation; no new inference."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
import argparse
import hashlib
import math
from challenge100_support_20261012 import *

def tokens():
    check_frozen()
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True, trust_remote_code=False)
    prompts = rows(RUN / 'inputs/prompts.jsonl')
    canonical = rows(PACKAGE / 'canonical/challenge.jsonl')
    template = read(PACKAGE / 'prompt.json')
    checked = {}
    for system in ('base', 'sft', 'seed44'):
        outputs = rows(RUN / f'outputs/{system}.jsonl')
        assert len(outputs) == len(prompts) == len(canonical) == 100
        for p, c, o in zip(prompts, canonical, outputs):
            assert o['segment_id'] == p['segment_id'] == c['segment_id']
            assert o['group_id'] == p['group_id'] == c['leakage_group_id']
            assert p['source'] == c['source']
            tokens = tok.apply_chat_template(p['messages'], tokenize=True, return_dict=False, add_generation_prompt=True, **template['chat_template_kwargs'])
            assert tokens == p['tokens'] and len(tokens) + 512 <= 4096
            assert hashlib.sha256(json.dumps(tokens).encode()).hexdigest() == o['prompt_sha256']
            assert tok.decode(o['generated_token_ids'], skip_special_tokens=False) == o['raw_text']
            assert len(o['generated_token_ids']) == o['output_tokens'] <= 512
            assert not ({248044, 248046} & set(o['generated_token_ids']))
            assert (o['stop_reason'] == 'eos' and o['stop_token_id'] in (248044, 248046)) or (o['stop_reason'] == 'max_tokens' and o['stop_token_id'] is None and len(o['generated_token_ids']) == 512)
        receipts = sorted((RUN / 'logs').glob(system + '.reproduction.*.json'))
        assert len(receipts) == 1 and read(receipts[0])['pass']
        verify(read(RUN / f'outputs/{system}.complete.json')['files'])
        checked[system] = {'records': 100, 'answer_tokens': sum(x['output_tokens'] for x in outputs), 'file': item(RUN / f'outputs/{system}.jsonl')}
    api_config = read(ROOT / 'configs/challenge100_api_20261012.json'); verify(api_config['source_files'])
    from run_challenge100_api_20261012 import payload, reserve_usd
    total = 0
    for i in range(1, 11):
        cell = f'DS_{i:02}'; out = rows(RUN / f'outputs/{cell}.jsonl')
        assert len(out) == 100
        for p, o in zip(prompts, out):
            assert p['segment_id'] == o['segment_id'] and p['group_id'] == o['group_id']
            body = json.dumps(payload(p['messages']), ensure_ascii=False).encode()
            assert hashlib.sha256(body).hexdigest() == o['payload_sha256']
            raw = o['provider_response']; choice = raw['choices'][0]
            assert o['raw_text'] == (choice['message'].get('content') or '')
            assert o['usage'] == raw['usage'] and o['returned_model'] == raw['model']
            assert o['stop_reason'] == choice['finish_reason'] in ('stop', 'length')
            assert not choice['message'].get('reasoning_content')
        verify(read(RUN / f'outputs/{cell}.complete.json')['files']); total += len(out)
    ledger = rows(RUN / 'logs/api-reservations.jsonl'); api = read(RUN / 'outputs/api-complete.json')
    reservation = sum(x['reservation_usd'] for x in ledger)
    assert abs(reservation - api['conservative_reserved_usd']) <= 1e-12 and reservation <= 5.0
    assert total == api['successful_requests'] == 1000 and len(ledger) == api['total_attempts']
    identity_audit = read(RUN / 'inputs/isolation-audit-v2.json')
    assert identity_audit['pass'] and all(not any(r['intersections'].values()) for r in identity_audit['audits'])
    check_frozen()
    save(QUEUE / 'token-and-source-independent-audit.json', {'status': 'PASS', 'utc': utc(), 'local_records': 300, 'api_records': 1000,
        'local_complete_token_decode': True, 'all_prompt_token_reconstruction': True, 'all_api_payload_and_raw_response_reconciled': True,
        'training_ancestry_zero_overlap': True, 'unused_draft_overlap_retained': 3, 'source_files_unchanged': True,
        'training_updates': 0, 'cells': checked, 'api_reservation_usd': reservation, 'files': [item(RUN / f'outputs/{c}.jsonl') for c in ['base', 'sft', 'seed44'] + [f'DS_{i:02}' for i in range(1, 11)]]}, exclusive=True)
    event('independent_token_source_audit_passed', outputs=1300)

def metrics():
    import numpy as np
    from sacrebleu.metrics import BLEU, CHRF
    summary = read(REPORT / 'summary.json'); combined = read(REPORT / 'comparison.local.json')
    population = rows(RUN / 'inputs/scoring_rows.jsonl')
    assert len(combined) == len(population) == 100
    refs = [r['reference'] for r in population]
    bleu, chrf = BLEU(tokenize='zh', smooth_method='exp', effective_order=False), CHRF(char_order=6, word_order=0, beta=2)
    checked = {}
    capacity = read(REPORT / 'full-text-capacity.json')
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained('/home/researcher/Models/metrics/xlm-roberta-large-tokenizer', local_files_only=True)
    for c in summary['systems']:
        raw = rows(RUN / f'outputs/{c}.jsonl'); scores = rows(REPORT / f'{c}.scores.jsonl')
        assert len(raw) == len(scores) == 100
        texts = [r['raw_text'].strip() for r in raw]
        for p, o, score, row in zip(population, raw, scores, combined):
            assert p['segment_id'] == o['segment_id'] == score['segment_id'] == row['segment_id']
            assert row['source'] == p['source'] and row['reference'] == p['reference']
            assert row['translations'][c] == o['raw_text'].strip() and row['COMET'][c] == score['COMET']
            lengths = {k: len(tok.encode(v, add_special_tokens=True)) for k, v in {'src': p['source'], 'ref': p['reference'], 'mt': o['raw_text'].strip()}.items()}
            assert lengths == score['token_lengths']
            if score['COMET'] is not None:
                assert math.isfinite(score['COMET']) and max(lengths.values()) <= capacity['actual_input_limit_including_special_tokens']
        values = {'BLEU': bleu.corpus_score(texts, [refs]).score, 'chrF': chrf.corpus_score(texts, [refs]).score,
                  'COMET': float(np.mean([r['COMET'] for r in scores])) if all(r['COMET'] is not None for r in scores) else None}
        for m, value in values.items():
            expected = summary['metrics'][m][c]
            assert (value is None and expected is None) or abs(value - expected) <= 1e-10
        checked[c] = values
    for m in ('COMET', 'BLEU', 'chrF'):
        means = [checked[f'DS_{i:02}'][m] for i in range(1, 11)]
        if all(x is not None for x in means):
            for label, value in [('mean', np.mean(means)), ('sample_std', np.std(means, ddof=1)), ('min', min(means)), ('max', max(means))]:
                assert abs(value - summary['DeepSeek_ten_repeat_spread'][m][label]) <= 1e-10
            assert abs(summary['seed44_minus_comparators'][m]['DeepSeek_mean']['delta'] - (checked['seed44'][m] - np.mean(means))) <= 1e-10
    verify(read(REPORT / 'analysis-manifest.json')['files'])
    verify(read(QUEUE / 'token-and-source-independent-audit.json')['files'])
    save(QUEUE / 'metrics-independent-audit.json', {'status': 'PASS', 'utc': utc(), 'systems': 13, 'unique_sources': 100,
        'raw_translations': 1300, 'whole_text_token_lengths_rechecked': True, 'all_neural_score_links': True,
        'independent_BLEU_chrF_and_mean_COMET': checked, 'no_new_inference_or_neural_rescoring': True,
        'human_gold_review': 'NOT_RUN', 'files': [item(REPORT / 'summary.json'), item(REPORT / 'comparison.local.json')]}, exclusive=True)
    event('independent_metric_audit_passed', systems=13, entries=100)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('phase', choices=['tokens', 'metrics']); args = parser.parse_args()
    try: globals()[args.phase]()
    except BaseException:
        failure('independent-' + args.phase)
        raise
