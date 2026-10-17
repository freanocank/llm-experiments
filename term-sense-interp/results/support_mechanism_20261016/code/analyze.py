"""Offline descriptive analysis. No model loading or new inference."""
import csv
import hashlib
import json
import math
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def load_rows(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')


def main():
    run = HERE/'runs/qwen7b_base_plain'
    rows = load_rows(run/'records.jsonl')
    by_id = {r['record_id']:r for r in rows}
    assert len(rows) == len(by_id) == 52
    design = json.loads((HERE/'frozen/design.json').read_text())
    analysis = HERE/'analysis'
    analysis.mkdir(exist_ok=True)
    base, mixed = by_id['factorial_0000'], by_id['factorial_1111']
    factorial = []
    for bits in range(16):
        mask = ''.join(str((bits>>i)&1) for i in range(4))
        r = by_id['factorial_'+mask]
        factorial.append(dict(mask=mask, number_of_game_examples=mask.count('1'),
                              margin=r['first']['margin'], first_line=r['gen_first_line'],
                              selected_token=r['first']['selected_token'], token_count=r['token_count']))
    margins = {r['mask']:r['margin'] for r in factorial}
    finite_differences, shapley = [], []
    for i, factor in enumerate(design['factors']):
        pairs = []
        attribution = 0.
        for bits in range(16):
            if bits & (1<<i):
                continue
            before = ''.join(str((bits>>j)&1) for j in range(4))
            after = before[:i]+'1'+before[i+1:]
            delta = margins[after]-margins[before]
            k = bits.bit_count()
            weight = math.factorial(k)*math.factorial(3-k)/math.factorial(4)
            attribution += weight*delta
            pairs.append(dict(before=before, after=after, delta=delta))
        finite_differences.append(dict(factor=factor, mean_delta=sum(p['delta'] for p in pairs)/8,
                                      minimum=min(p['delta'] for p in pairs), maximum=max(p['delta'] for p in pairs), pairs=pairs))
        shapley.append(dict(factor=factor, value=attribution))
    endpoint_delta = mixed['first']['margin']-base['first']['margin']
    assert abs(sum(r['value'] for r in shapley)-endpoint_delta) < 1e-8
    controls = [dict(record_id=r['record_id'], family=r['family'], margin=r['first']['margin'],
                     first_line=r['gen_first_line'], token_count=r['token_count'])
                for r in rows if r['family'] in ['context','length','order']]
    interventions = []
    for spec in load_rows(HERE/'frozen/patches.jsonl'):
        r, target = by_id[spec['record_id']], by_id[spec['target_record_id']]
        interventions.append(dict(**spec, margin=r['first']['margin'],
            delta_from_target=r['first']['margin']-target['first']['margin'],
            first_line=r['gen_first_line'], target_first_line=target['gen_first_line'],
            reference_distance=r['reference_distance'], actual_distance=r['intervention_distance']))

    # Fixed-trajectory direct attribution: final RMS scale belongs to the same
    # observed run. Different runs have different scales. This is not patching.
    weights = torch.load(run/'readout_weights.pt', weights_only=True, map_location='cpu')
    weight_difference = weights['gaming'].double()-weights['everyday'].double()
    gamma = weights['norm_weight'].double()
    profiles = []
    max_projection_error = 0.
    max_reconstruction_ratio = 0.
    for record in [r for r in rows if r['family'] != 'patch']:
        states = torch.load(run/'tensors'/f"{record['record_id']}.pt", weights_only=True, map_location='cpu')
        final = states['b28_resid'].double()
        rms = (final.square().mean()+weights['norm_eps']).sqrt()
        coefficient = weight_difference*gamma/rms
        summed = states['embedding'].double().clone()
        components = []
        for block in range(1, 29):
            for component in ['attn','mlp']:
                update = states[f'b{block:02d}_{component}'].double()
                summed += update
                components.append(dict(block=block, component=component, contribution=float(update@coefficient),
                                       unscaled_projection=float(update@(weight_difference*gamma))))
        residual_error = final-summed
        ratio = float(residual_error.norm()/final.norm())
        projected = float(final@coefficient)
        actual = record['first']['margin']
        projection_error = abs(projected-actual)
        # The actual saved norm output separates norm-rounding from head rounding.
        actual_norm_projection = float(states['final_norm'].double()@weight_difference)
        row = dict(record_id=record['record_id'], actual_margin=actual, final_rms=float(rms),
            projected_margin=projected, projection_abs_error=projection_error,
            actual_norm_projection=actual_norm_projection,
            norm_rounding_delta=actual_norm_projection-projected,
            lm_head_rounding_delta=actual-actual_norm_projection,
            embedding_contribution=float(states['embedding'].double()@coefficient),
            embedding_unscaled_projection=float(states['embedding'].double()@(weight_difference*gamma)),
            component_sum=sum(c['contribution'] for c in components),
            residual_rounding_contribution=float(residual_error@coefficient),
            residual_sum_relative_l2=ratio, residual_sum_max_abs_error=float(residual_error.abs().max()),
            components=components)
        row['decomposition_sum'] = row['embedding_contribution']+row['component_sum']+row['residual_rounding_contribution']
        assert abs(row['decomposition_sum']-projected) < 1e-8
        profiles.append(row)
        max_projection_error = max(max_projection_error, projection_error)
        max_reconstruction_ratio = max(max_reconstruction_ratio, ratio)
    ordinary = next(r for r in profiles if r['record_id'] == 'factorial_0000')
    gaming = next(r for r in profiles if r['record_id'] == 'factorial_1111')
    component_contrast = [dict(block=a['block'], component=a['component'],
                              everyday_contribution=a['contribution'], balanced_contribution=b['contribution'],
                              difference=b['contribution']-a['contribution'],
                              unscaled_difference=b['unscaled_projection']-a['unscaled_projection'],
                              change_at_everyday_scale=(b['unscaled_projection']-a['unscaled_projection'])/ordinary['final_rms'],
                              scale_change_term=b['unscaled_projection']*(1/gaming['final_rms']-1/ordinary['final_rms']))
                          for a,b in zip(ordinary['components'],gaming['components'])]
    # Historical comparison is distinct from current self-reproduction checks.
    old = {r['record_id']:r for r in load_rows(ROOT/'results/replication_20260918/runs/qwen7b_base_plain/observations.jsonl')}
    comparison = []
    for current, historic in [('factorial_0000','support__game_s0_everyday'),
                              ('factorial_1111','support__game_s0_balanced'),
                              ('context_daily_everyday','support__daily_original'),
                              ('context_explicit_game_everyday','support__game_s1_everyday')]:
        a,b = by_id[current], old[historic]
        comparison.append(dict(record_id=current, historical_record_id=historic,
             same_prompt=a['prompt']==b['prompt'], same_prompt_ids=a['prompt_token_ids']==b['prompt_token_ids'],
             same_generated_prefix=a['generated_token_ids']==b['generated_token_ids'][:len(a['generated_token_ids'])],
             historical_margin=b['first']['margin'], current_margin=a['first']['margin'],
             margin_difference=a['first']['margin']-b['first']['margin']))
    summary = dict(generation_units=52, observations=24, patches=28,
        endpoint=dict(everyday_margin=base['first']['margin'], balanced_margin=mixed['first']['margin'],
                      delta=endpoint_delta, everyday_first_line=base['gen_first_line'], balanced_first_line=mixed['gen_first_line']),
        factorial=factorial, finite_differences=finite_differences, shapley=shapley,
        controls=controls, interventions=interventions, historical_comparison=comparison,
        component_contrast=component_contrast,
        projection_checks=dict(max_abs_error=max_projection_error,
                               tolerance=design['checks']['direct_projection_margin_error_max'],
                               passed=max_projection_error<=design['checks']['direct_projection_margin_error_max']),
        reconstruction_checks=dict(max_relative_l2=max_reconstruction_ratio,
                                   tolerance=design['checks']['residual_sum_relative_l2_max'],
                                   passed=max_reconstruction_ratio<=design['checks']['residual_sum_relative_l2_max']),
        raw_records_sha256=hashlib.sha256((run/'records.jsonl').read_bytes()).hexdigest())
    save(analysis/'summary.json', summary)
    save(analysis/'component_profiles.json', profiles)
    for name, table in [('factorial',factorial),('interventions',interventions),('component_contrast',component_contrast)]:
        with (analysis/f'{name}.csv').open('w', newline='') as f:
            writer=csv.DictWriter(f, fieldnames=list(table[0]))
            writer.writeheader()
            writer.writerows(table)
    print(json.dumps(dict(endpoint=summary['endpoint'], projection_checks=summary['projection_checks'],
                          reconstruction_checks=summary['reconstruction_checks']), ensure_ascii=False))


if __name__ == '__main__':
    main()
