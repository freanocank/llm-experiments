"""Independent CPU budget, output, metric and selection audit for semantic preference pilot."""
import argparse
import math
from datetime import datetime

import numpy as np
from sacrebleu.metrics import BLEU, CHRF

from retention_support_v2_20260929 import *


def verify_training():
    check_frozen(); cfg=read(PROTOCOL); checks=[]; baseline=None; ref_baseline=None
    for arm,spec in cfg['arms'].items():
        run=ROOT/spec['run']; manifest=read(run/'run-manifest.json')
        assert manifest['status']=='complete' and manifest['training_updates']==cfg['steps']==54
        verify(manifest['files'])
        steps=read_jsonl(run/'logs/train_steps.jsonl'); pairs=read(ROOT/spec['package']/'preference-pairs.json')
        assert len(pairs)==27 and len(steps)==54
        order=pairs*2
        assert [x['step'] for x in steps]==list(range(1,55))
        for x,p in zip(steps,order):
            assert x['segment_id']==p['segment_id']
            assert x['chosen_tokens']==p['chosen_target_tokens'] and x['rejected_tokens']==p['rejected_target_tokens']
            assert x['optimized_rejected_tokens']==p['rejected_target_tokens']
            margin=cfg['DPO_beta']*((x['chosen_logp']-x['rejected_logp'])-(x['ref_chosen_logp']-x['ref_rejected_logp']))
            assert abs(x['preference_margin']-margin)<1e-10
            dpo_part=max(0,-margin)+math.log1p(math.exp(-abs(margin)))
            nll=-x['chosen_logp']/x['chosen_tokens']
            assert abs(x['dpo_component']-dpo_part)<1e-10 and abs(x['chosen_NLL']-nll)<1e-10
            assert x['chosen_NLL_alpha']==spec['chosen_NLL_alpha']
            loss=dpo_part+spec['chosen_NLL_alpha']*nll
            assert abs(x['loss']-loss)<1e-4
            assert all(math.isfinite(x[k]) for k in ['loss','gradient_norm_before_clip','chosen_logp','rejected_logp','preference_margin'])
            assert abs(x['learning_rate']-cfg['learning_rate'])<1e-11
        budget={k:sum(x[k] for x in steps) for k in ['chosen_tokens','optimized_rejected_tokens']}
        assert budget['chosen_tokens']==spec['chosen_tokens_total']==3056
        assert budget['optimized_rejected_tokens']==spec['rejected_tokens_total']
        if baseline is None:baseline=[{k:x[k] for k in ['step','segment_id','chosen_tokens','learning_rate']} for x in steps]
        else:assert baseline==[{k:x[k] for k in ['step','segment_id','chosen_tokens','learning_rate']} for x in steps]
        reference=read(run/'inputs/reference-logps.json')
        assert reference['status']=='FIXED_BEFORE_ANY_UPDATE' and reference['sequence_reduction']=='sum'
        verify([reference['parent'],reference['pairs']])
        if ref_baseline is None:ref_baseline=reference
        else:assert ref_baseline==reference
        for f in ['objective-probe.json','retention-objective-probe.json','technical-probe-audit.json','reload-check.json']:assert read(run/'outputs'/f)['status']=='PASS'
        objective=read(run/'outputs/objective-probe.json')
        assert abs(objective['DPO_at_parent']-math.log(2))<1e-5 and objective['gradient_identity_max_difference']<=1e-5
        assert objective['gradient_tensor_count']==496 and objective['gradient_norm']>0
        result=read(run/'outputs/result.json')
        assert result['selected_step']==54 and result['parent_sha256']==cfg['initializer_sha256']
        assert result['reference_cache_sha256']==sha(run/'inputs/reference-logps.json')
        assert result['initial_valid_loss']==read(ROOT/spec['initial_loss_reference_run']/'outputs/result.json')['initial_valid_loss']
        for cp in result['checkpoints']:verify(cp['files'])
        fit=read(run/'outputs/training-pair-fit.json'); assert len(fit['rows'])==27
        assert fit['positive_margins']==sum(x['preference_margin']>0 for x in fit['rows'])
        assert fit['both_likelihoods_lower']==sum(x['chosen_change']<0 and x['rejected_change']<0 for x in fit['rows'])
        extra=read(run/'outputs/retention-objective-probe.json')
        assert extra['alpha']==spec['chosen_NLL_alpha'] and extra['gradient_tensors']==496
        assert extra['gradient_sum_max_absolute_error']<=1e-4 and extra['gradient_sum_relative_L2_error']<=1e-5
        if arm=='dpo_control':
            prior=read_jsonl(ROOT/cfg['cached_control_run']/'logs/train_steps.jsonl')
            for a,b in zip(steps,prior):
                for k in ['step','segment_id','loss','gradient_norm_before_clip','chosen_logp','rejected_logp','preference_margin','learning_rate']:assert a[k]==b[k]
            for n in [27,54]:
                replay=read(run/f'outputs/control-replay-{n:04}.json')
                assert replay['status']=='PASS' and replay['all_adapter_and_Adam_tensors_exact'] and replay['every_step_loss_and_gradient_norm_exact']
            assert read(run/'inputs/reference-logps.json')==read(ROOT/cfg['cached_control_run']/'inputs/reference-logps.json')
        checks.append({'alpha':spec['chosen_NLL_alpha'],'arm':arm,'steps':54,**budget,'run_manifest':item(run/'run-manifest.json')})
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
    new_keys = cfg['quality_arms']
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
                name = {'random_matched':'old_random_replay','targeted':'old_targeted_replay'}.get(key,key)
                assert row['translations'][name] == before['translations'][key]
                assert row['COMET'][name] == before['COMET'][key]
        capacities = read(REPORT / f'{split}.capacity.json')['systems']
        for arm in cfg['quality_arms']:
            key = arm
            path = generation_path(arm, 54, split)
            complete = read(path.with_suffix('.complete.json'))
            verify(complete['files'])
            metadata = read(ROOT / cfg['generation_run'] / f'inputs/{split}__{arm}_054.json')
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
    assert new_count == 500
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
    for arm in cfg['quality_arms']:
        assert generation_path(arm, 54, 'regression300').stat().st_mtime >= boundary
    save(REPORT / 'summary.json', {'scope': cfg['scope'], 'splits': summaries, 'dev_selection': decision,
         'full_new_outputs': new_count, 'actual_new_COMET_scores': sum(v['actual_new_COMET_scores'] for v in summaries.values()),
         'challenge_opened': False, 'human_review': 'NOT_RUN', 'new_API_calls': 0}, exclusive=True)
    save(REPORT / 'structural-review-cases.json', all_cases, exclusive=True)
    save(REPORT / 'independent-audit.json', {'status': 'PASS', 'utc': utc(), 'training': training,
         'checks': checks, 'new_raw_output_links_verified': new_count, 'all_cached_results_unchanged': True, 'DPO_control54_replay_and_Adam_exact':True,
         'dev_selection_independently_recomputed_before_regression': True,
         'summary': item(REPORT / 'summary.json')}, exclusive=True)
    print('FULL_AUDIT_PASS_500_NEW_OUTPUTS_AND_CACHED_CONTROLS', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--training-only', action='store_true')
    main(parser.parse_args().training_only)
