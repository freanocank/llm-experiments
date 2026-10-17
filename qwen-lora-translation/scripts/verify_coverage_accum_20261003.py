"""Independent CPU budget, output, metric and selection audit for semantic preference pilot."""
import argparse
import math
from datetime import datetime

import numpy as np
from sacrebleu.metrics import BLEU, CHRF

from coverage_accum_support_20261003 import *


def verify_training():
    check_frozen(); cfg=read(PROTOCOL); checks=[]; baseline=None; ref_baseline=None
    for arm,spec in cfg['arms'].items():
        run=ROOT/spec['run']; manifest=read(run/'run-manifest.json')
        assert manifest['status']=='complete' and manifest['training_updates']==cfg['steps']
        verify(manifest['files'])
        steps=read_jsonl(run/'logs/train_steps.jsonl'); pairs=read(ROOT/spec['package']/'preference-pairs.json')
        assert len(pairs)==spec['pairs'] and len(steps)==cfg['steps']
        exposures=pairs*cfg['passes'];order=[exposures[i:i+2] for i in range(0,len(exposures),2)]
        assert [x['step'] for x in steps]==list(range(1,cfg['steps']+1))
        for x,group in zip(steps,order):
            assert x['segment_ids']==[p['segment_id'] for p in group] and len(x['samples'])==2
            assert x['effective_batch_size']==2 and x['micro_batch_size']==1 and x['clip_calls']==1 and not x['clipping_before_accumulation']
            for record,pair in zip(x['samples'],group):
                assert record['segment_id']==pair['segment_id'] and record['chosen_tokens']==pair['chosen_target_tokens'] and record['rejected_tokens']==pair['rejected_target_tokens']
                assert record['optimized_rejected_tokens']==(pair['rejected_target_tokens'] if arm=='dpo' else 0)
                margin=cfg['DPO_beta']*((record['chosen_logp']-record['rejected_logp'])-(record['ref_chosen_logp']-record['ref_rejected_logp']))
                assert abs(record['preference_margin']-margin)<1e-10
                expected=max(0,-margin)+math.log1p(math.exp(-abs(margin))) if arm=='dpo' else -record['chosen_logp']/record['chosen_tokens']
                assert abs(record['loss']-expected)<1e-4
            assert abs(x['loss']-sum(z['loss'] for z in x['samples'])/2)<1e-12
            for field in ['chosen_tokens','rejected_tokens','optimized_rejected_tokens']:
                assert x[field]==sum(z[field] for z in x['samples'])
            assert x['examples_seen']==2*x['step']
            assert all(math.isfinite(x[k]) for k in ['loss','gradient_norm_before_clip','chosen_logp','rejected_logp','preference_margin'])
            assert abs(x['learning_rate']-cfg['learning_rate'])<1e-11
        budget={k:sum(x[k] for x in steps) for k in ['chosen_tokens','optimized_rejected_tokens']}
        assert budget['chosen_tokens']==spec['chosen_tokens_total']
        assert budget['optimized_rejected_tokens']==(spec['rejected_tokens_total'] if arm=='dpo' else 0)
        matched=[{k:x[k] for k in ['step','segment_ids','chosen_tokens','learning_rate','examples_seen']} for x in steps]
        if baseline is None:baseline=matched
        else:assert baseline==matched
        accumulation=read(run/'outputs/all-accumulation-probes.json');assert accumulation['status']=='PASS';verify(accumulation['files'])
        for f in accumulation['files']:
            probe=read(f['path']);assert probe['status']=='PASS' and probe['gradient_tensor_count']==496 and probe['formal_optimizer_updates']==0
            assert probe['gradient_max_absolute_difference']<=1e-5 and probe['gradient_relative_L2']<=1e-5 and probe['loss_difference']<=1e-4
        reference=read(run/'inputs/reference-logps.json')
        assert reference['status']=='FIXED_BEFORE_ANY_UPDATE' and reference['sequence_reduction']=='sum'
        verify([reference['parent'],reference['pairs']])
        if ref_baseline is None:ref_baseline=reference
        else:assert ref_baseline==reference
        for f in ['objective-probe.json','technical-probe-audit.json','reload-check.json']:assert read(run/'outputs'/f)['status']=='PASS'
        objective=read(run/'outputs/objective-probe.json')
        assert abs(objective['DPO_at_parent']-math.log(2))<1e-5 and objective['gradient_identity_max_difference']<=1e-5
        assert objective['gradient_tensor_count']==496 and objective['gradient_norm']>0
        probes=read(run/'outputs/all-objective-probes.json');assert probes['status']=='PASS';verify(probes['files'])
        assert probes['maximum_complete_sequence']==spec['max_complete_sequence']
        for info in probes['files']:
            p=read(info['path']);assert p['status']=='PASS' and p['gradient_identity_max_difference']<=1e-5
            assert p['gradient_tensor_count']==496 and p['gradient_norm']>0 and p['formal_optimizer_updates']==0
        result=read(run/'outputs/result.json')
        assert result['examples_seen']==88 and result['effective_batch_size']==2
        assert result['selected_step']==cfg['steps'] and result['parent_sha256']==cfg['initializer_sha256']
        assert result['reference_cache_sha256']==sha(run/'inputs/reference-logps.json')
        assert result['initial_valid_loss']==read(ROOT/spec['initial_loss_reference_run']/'outputs/result.json')['initial_valid_loss']
        for cp in result['checkpoints']:verify(cp['files'])
        fit=read(run/'outputs/training-pair-fit.json'); assert len(fit['rows'])==spec['pairs']
        assert fit['positive_margins']==sum(x['preference_margin']>0 for x in fit['rows'])
        assert fit['both_likelihoods_lower']==sum(x['chosen_change']<0 and x['rejected_change']<0 for x in fit['rows'])
        checks.append({'arm':arm,'steps':cfg['steps'],**budget,'run_manifest':item(run/'run-manifest.json')})
    return checks


def main(training_only=False):
    training = verify_training()
    if training_only:
        save(QUEUE / 'training-audit.json', {'status': 'PASS', 'utc': utc(), 'arms': training}, exclusive=True)
        print('TRAINING_AUDIT_PASS', flush=True)
        return
    cfg = read(PROTOCOL)
    assert read(QUEUE / 'training-audit.json')['status'] == 'PASS'
    summaries, all_cases, checks = {}, [], []
    new_count = 0
    new_keys = list(cfg['arms'])
    for split, n in [('dev200', 200), ('regression300', 300)]:
        verify(read(REPORT / f'{split}.analysis-manifest.json')['files'])
        info = read(REPORT / f'{split}.summary.json')
        summaries[split] = info
        rows = read(REPORT / f'{split}.comparison.json')
        old = read(OLD_REPORT / f'{split}.comparison.json')
        assert len(rows) == len(old) == info['records'] == n
        assert len({r['segment_id'] for r in rows}) == n
        for row, before in zip(rows, old):
            for field in ['segment_id', 'group_id', 'source', 'reference', 'module']:
                assert row[field] == before[field]
            for key in before['translations']:
                name = {'sft':'batch1_sft','dpo':'batch1_dpo'}.get(key,key)
                assert row['translations'][name] == before['translations'][key]
                assert row['COMET'][name] == before['COMET'][key]
        capacities = read(REPORT / f'{split}.capacity.json')['systems']
        for arm in cfg['arms']:
            key = arm
            path = generation_path(arm, cfg['steps'], split)
            complete = read(path.with_suffix('.complete.json'))
            verify(complete['files'])
            metadata = read(ROOT / cfg['generation_run'] / f"inputs/{split}__{arm}_{cfg['steps']:03}.json")
            assert metadata['adapter']['sha256'] == sha(endpoint_path(arm) / 'adapters.safetensors')
            raw = read_jsonl(path)
            scores = read(REPORT / f'{split}__{key}.scores.json')
            assert len(raw) == len(scores) == n
            for x, score, row in zip(raw, scores, rows):
                assert x['segment_id'] == score['segment_id'] == row['segment_id']
                assert x['group_id'] == row['group_id']
                assert x['raw_text'].strip() == row['translations'][key]
                assert score['COMET'] == row['COMET'][key]
                assert x['output_tokens'] == len(x['generated_token_ids'])
                assert x['stop_reason'] in ['eos', 'max_tokens', 'length']
                assert (score['COMET'] is None) == bool(capacities[key]['overflow'])
                assert score['COMET'] is None or math.isfinite(score['COMET'])
            assert info['diagnostics'][key]['caps'] == sum(x['stop_reason'] != 'eos' for x in raw)
            new_count += n
        boot = np.load(REPORT / f'{split}.bootstrap.npz')
        refs = [r['reference'] for r in rows]
        groups = sorted({r['group_id'] for r in rows})
        indices = [[i for i, r in enumerate(rows) if r['group_id'] == g] for g in groups]
        draws = np.random.default_rng(42).integers(0, len(groups), (2000, len(groups)))
        for key in rows[0]['translations']:
            texts = [r['translations'][key] for r in rows]
            cs = [r['COMET'][key] for r in rows]
            for metric, scorer in [('BLEU', BLEU(tokenize='zh', smooth_method='exp', effective_order=False)),
                                   ('chrF', CHRF(char_order=6, word_order=0, beta=2))]:
                assert abs(scorer.corpus_score(texts, [refs]).score - info['metrics'][metric][key]) < 1e-10
                for sample in [1, 511, 1555]:
                    ix = [i for gi in draws[sample] for i in indices[gi]]
                    value = scorer.corpus_score([texts[i] for i in ix], [[refs[i] for i in ix]]).score
                    assert abs(value - boot[f'{metric}__{key}'][sample]) < 1e-10
            if any(x is None for x in cs):
                assert all(x is None for x in cs) and info['metrics']['COMET'][key] is None
            else:
                assert abs(sum(cs) / n - info['metrics']['COMET'][key]) < 1e-10
        ds_keys = [f'DS_{i:02}' for i in range(1, 11)]
        ds_draws = np.random.default_rng(20260927).integers(0, 10, (2000, 10))
        for metric, comparison in info['comparisons'].items():
            values = info['metrics'][metric]
            ds_mean = sum(values[k] for k in ds_keys) / 10
            assert abs(ds_mean - comparison['DeepSeek10_mean']) < 1e-12
            ds_boot = np.stack([boot[f'{metric}__{k}'] for k in ds_keys])
            ds_boot = ds_boot[ds_draws, np.arange(2000)[:, None]].mean(axis=1)
            for pair, value in comparison['pairs'].items():
                left, right = pair.split('_minus_')
                rv = ds_mean if right == 'DeepSeek10' else values[right]
                good = values[left] is not None and rv is not None
                if not good:
                    assert value['delta'] is None and value['ci95'] is None
                    continue
                assert abs(values[left] - rv - value['delta']) < 1e-12
                rb = ds_boot if right == 'DeepSeek10' else boot[f'{metric}__{right}']
                expected = np.quantile(boot[f'{metric}__{left}'] - rb, [.025, .975])
                assert np.allclose(expected, value['ci95'], rtol=0, atol=1e-12)
        for row in rows:
            if any(row['checks'][k]['syntax_review_flags'] or row['checks'][k]['large_dynamic_repetition'] for k in new_keys):
                all_cases.append({'split': split, **row, 'model_review': 'PENDING', 'human_review': 'NOT_RUN'})
        checks.append({'split': split, 'records': n, 'systems': len(rows[0]['translations']),
                       'full_metrics_and_all_pairwise_intervals_recomputed': True})
    assert new_count == 1000
    decision = read(REPORT / 'dev-selection.json')
    dev = summaries['dev200']
    eligible = []
    for key in new_keys:
        diag = dev['diagnostics'][key]
        comet = dev['metrics']['COMET'][key]
        ok = (comet is not None and diag['caps'] == diag['empty'] == diag['large_dynamic_repetition'] == 0
              and comet >= dev['metrics']['COMET']['G_parent']
              and dev['metrics']['BLEU'][key] >= dev['metrics']['BLEU']['G_parent']
              and diag['syntax_review_candidates'] <= dev['diagnostics']['G_parent']['syntax_review_candidates'])
        assert decision['eligibility'][key]['eligible'] == ok
        if ok:
            eligible.append(key)
    eligible.sort(key=lambda k: (-dev['metrics']['COMET'][k], -dev['metrics']['BLEU'][k], k))
    assert decision['eligible_order'] == eligible
    assert decision['provisional_candidate'] == (eligible[0] if eligible else None)
    boundary = datetime.fromisoformat(decision['utc']).timestamp()
    for arm in cfg['arms']:
        assert generation_path(arm, cfg['steps'], 'regression300').stat().st_mtime >= boundary
    save(REPORT / 'summary.json', {'scope': cfg['scope'], 'splits': summaries, 'dev_selection': decision,
         'full_new_outputs': new_count, 'actual_new_COMET_scores': sum(v['actual_new_COMET_scores'] for v in summaries.values()),
         'challenge_opened': False, 'human_review': 'NOT_RUN', 'new_API_calls': 0}, exclusive=True)
    save(REPORT / 'structural-review-cases.json', all_cases, exclusive=True)
    save(REPORT / 'independent-audit.json', {'status': 'PASS', 'utc': utc(), 'training': training,
         'checks': checks, 'new_raw_output_links_verified': new_count, 'all_cached_results_unchanged': True,
         'dev_selection_independently_recomputed_before_regression': True,
         'summary': item(REPORT / 'summary.json')}, exclusive=True)
    print('FULL_AUDIT_PASS_1000_OUTPUTS', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--training-only', action='store_true')
    main(parser.parse_args().training_only)
