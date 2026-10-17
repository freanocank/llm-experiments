"""Broaden reviewed real preference pairs, with exact provenance and split isolation."""
import hashlib
import json
import shutil
import unicodedata
from collections import Counter

from coverage_dpo_support_20261003 import *

MINING = ROOT / 'reports/coverage-preference-mining-20261003'
ORIGINAL = ROOT / 'data/prepared/ek2-real-v0.1'
VALID = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
PACKAGE = ROOT / 'data/prepared/ek2-coverage-preference-v2-20261003'
OLD_PACKAGE = ROOT / 'data/prepared/ek2-semantic-preference-v1-20260928'
DEFAULT_NEGATIVE = 'runs/2026-09-24_metricx_strong_sft_low_lr_01/outputs/rollouts.local.jsonl'


def main():
    assert not any(p.exists() for p in [QUEUE, PACKAGE, PROTOCOL])
    summary = read(MINING / 'review-summary.json')
    assert summary['minimum_new12_met'] and summary['minimum_long3_met'] and summary['minimum_multiroot3_met']
    old = read(OLD_PACKAGE / 'preference-pairs.json')
    new = read(MINING / 'accepted-before-template-cap.json')
    # These repeated book scenes share the same opening and dialogue. Limit their
    # influence before any new optimizer updates or held-out outputs are observed.
    save(MINING / 'template-cap-plan.json', {'utc': utc(), 'status': 'REGISTERED_BEFORE_NEW_TRAINING_AND_OUTPUTS',
        'reason': 'Four accepted Hermaeus book variants share nearly all source text; avoid letting one boilerplate family dominate the new long-text coverage.',
        'family': 'ek_daedric_artifacts.002*.desc', 'max_new_pairs': 2,
        'rule': 'coverage42 source SHA order; first deduplicate within error category, then retain first2. All unselected reliable candidates remain archived.',
        'old27_unchanged': True, 'heldout_scores_used': False}, exclusive=True)
    hashed = lambda r: hashlib.sha256(('coverage42:' + r['segment_id']).encode()).hexdigest()
    template = sorted([r for r in new if r['key'].startswith('ek_daedric_artifacts.002')], key=hashed)
    retained = []; seen_categories = set()
    for r in template:
        if r['error_category'] not in seen_categories and len(retained) < 2:
            retained.append(r); seen_categories.add(r['error_category'])
    retained_ids = {r['segment_id'] for r in retained}
    selected_new = [r for r in new if r not in template or r['segment_id'] in retained_ids]
    omitted = [{**r, 'training_exclusion': 'reliable but repetitive template; fixed source-only cap'} for r in template if r['segment_id'] not in retained_ids]
    assert len(selected_new) == 17 and len(omitted) == 2
    save(MINING / 'template-cap-result.json', {'retained': [r['segment_id'] for r in retained], 'not_used': omitted,
        'new_selected': 17, 'old_selected': 27}, exclusive=True)
    pairs = [{**r, 'negative_file': r.get('negative_file', DEFAULT_NEGATIVE), 'coverage_origin': 'legacy27'} for r in old]
    pairs += [{**r, 'coverage_origin': 'new_reviewed'} for r in selected_new]
    assert len(pairs) == len({r['segment_id'] for r in pairs}) == 44
    pairs.sort(key=lambda r: hashlib.sha256(('semantic42:' + r['segment_id']).encode()).hexdigest())
    canonical = {r['segment_id']: r for r in read_jsonl(ORIGINAL / 'canonical/train_grpo.jsonl')}
    messages = {r['segment_id']: r for r in read_jsonl(ORIGINAL / 'training/grpo/train.jsonl')}
    historical = {path: {r['segment_id']: r for r in read_jsonl(ROOT / path)} for path in {r['negative_file'] for r in pairs}}
    selected = []
    for pair in pairs:
        sid = pair['segment_id']; row = canonical[sid]; group = historical[pair['negative_file']][sid]
        assert row['source'] == group['source'] == pair['source']
        assert row['target'] == group['reference'] == pair['project_target'] == messages[sid]['reference']
        assert row['leakage_group_id'] == pair['group_id'] and group['step'] == pair['rollout_step']
        candidate = group['candidates'][pair['candidate_index']]
        assert candidate['raw_text'] == pair['rejected_candidate'] and candidate['stop_reason'] == 'eos'
        assert not row['synthetic'] and not pair['target_rewrite'] and pair['decision'] == 'accept_pair'
        selected.append(row)
    norm = lambda s: ' '.join(unicodedata.normalize('NFKC', s).casefold().split())
    isolation = []
    for label, path in [('dev200', VALID / 'canonical/valid.jsonl'), ('exposed_regression300', ORIGINAL / 'canonical/test.jsonl')]:
        held = read_jsonl(path)
        for field, fn in [('ids', lambda r:r['segment_id']), ('groups', lambda r:r['leakage_group_id']), ('normalized_sources', lambda r:norm(r['source']))]:
            assert not {fn(r) for r in selected} & {fn(r) for r in held}, (label, field)
        isolation.append({'split': label, 'rows': len(held), 'id_group_normalized_source_overlap': 0, 'source': item(path)})
    QUEUE.mkdir(); PACKAGE.mkdir()
    for folder in ['canonical', 'training/sft']:
        (PACKAGE / folder).mkdir(parents=True)
    for f in ['canonical/valid.jsonl', 'training/sft/valid.jsonl', 'prompt.json']:
        shutil.copyfile(VALID / f, PACKAGE / f)
    assert read(PACKAGE / 'prompt.json') == read(ORIGINAL / 'prompt.json')
    conversations = [{'messages': messages[r['segment_id']]['prompt'] + [{'role':'assistant', 'content':r['target']}]} for r in selected]
    for f, values in [('canonical/train_sft.jsonl', selected), ('training/sft/train.jsonl', conversations)]:
        with (PACKAGE / f).open('x') as stream:
            for row in values:
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok = AutoTokenizer.from_pretrained('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit', local_files_only=True, trust_remote_code=False)
    serialized = serialize_data(PACKAGE, tok, 'train_sft')
    kwargs = read(PACKAGE / 'prompt.json')['chat_template_kwargs']
    tokenized = []
    for pair, row, conversation in zip(pairs, serialized, conversations):
        sid = pair['segment_id']; prefix = row['prefix']; prompt = conversation['messages'][:-1]
        assert row['tokens'][:prefix] == historical[pair['negative_file']][sid]['prompt_tokens'], 'Prompt drift'
        rejected = tok.apply_chat_template(prompt + [{'role':'assistant', 'content':pair['rejected_candidate']}], tokenize=True, return_dict=False, add_generation_prompt=False, **kwargs)
        assert rejected[:prefix] == row['tokens'][:prefix] and prefix < len(rejected) <= 1024
        assert 248046 in row['tokens'][-2:] and 248046 in rejected[-2:]
        if pair['coverage_origin'] == 'legacy27':
            assert row['tokens'] == pair['chosen_tokens'] and rejected == pair['rejected_tokens']
        tokenized.append({**pair, 'chosen_tokens': row['tokens'], 'rejected_tokens': rejected, 'prefix': prefix,
            'chosen_target_tokens': row['target_tokens'], 'rejected_target_tokens': len(rejected) - prefix})
    save(PACKAGE / 'preference-pairs.json', tokenized, exclusive=True)
    chosen = sum(x['chosen_target_tokens'] for x in tokenized)
    rejected = sum(x['rejected_target_tokens'] for x in tokenized)
    coverage = {'long80': sum(r['source_visible_word_count'] >= 80 for r in selected),
        'new_multi_root': sum('multiple_dynamic_entities' in r['source_cues'] for r in selected_new),
        'new_cues': dict(Counter(c for r in selected_new for c in r['source_cues']))}
    stats = {'pairs': 44, 'legacy_pairs': 27, 'new_pairs': 17, 'passes': 2, 'steps': 88,
        'chosen_tokens_per_pass': chosen, 'rejected_tokens_per_pass': rejected,
        'chosen_tokens_total': 2 * chosen, 'rejected_tokens_total': 2 * rejected,
        'max_complete_sequence': max(max(len(x['chosen_tokens']), len(x['rejected_tokens'])) for x in tokenized),
        'categories': dict(Counter(x['error_category'] for x in tokenized)), 'coverage': coverage}
    assert coverage['long80'] >= 3 and coverage['new_multi_root'] >= 3
    save(PACKAGE / 'selection.json', {'utc': utc(), 'review_summary': item(MINING / 'review-summary.json'),
        'template_cap': item(MINING / 'template-cap-result.json'), 'legacy_package': item(OLD_PACKAGE / 'preference-pairs.json'),
        'canonical_origin': item(ORIGINAL / 'canonical/train_grpo.jsonl'), 'negative_origins': [item(ROOT / p) for p in historical],
        'heldout_checks': isolation, 'target_rewrites': 0, 'new_model_outputs_for_training': 0,
        'human_gold': False, 'reviewer': 'fallible assistant source-grounded review; not independent human annotation',
        'challenge_read': False, 'challenge_isolation': 'Inherited original frozen training partition; no challenge-text scan.',
        'negative_serialization': 'Complete saved text, common chat EOS/newline convention, not historical sampling-token logp.', **stats}, exclusive=True)
    parent = 'adapters/2026-09-24_metricx_strong_sft_low_lr_01/step-0750'
    cfg = {'created_utc': utc(), 'status': 'PREREGISTERED_BEFORE_NEW_UPDATES_AND_OUTPUTS',
        'hypothesis': 'Broader source-grounded coverage may improve long-text completeness and actor/condition fidelity; compare positive-only SFT and DPO using identical44 pairs/order/88 updates.',
        'scope': 'POST_TEST_EXPLORATORY_COVERAGE_OBJECTIVE_COMPARISON',
        'initializer': parent, 'initializer_sha256': sha(ROOT / parent / 'adapters.safetensors'),
        'initializer_selection': 'Frozen original seed42 G750, never reselected using exposed regression.',
        'base_model': '/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit',
        'base_sha256': '5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db',
        'rank': 16, 'layers': 32, 'scale': 20, 'dropout': 0, 'learning_rate': 1e-6,
        'optimizer': 'Fresh Adam in both arms; betas.9/.999,epsilon1e-8,bias correction',
        'gradient_clip': 1.0, 'batch_size': 1, 'seed': 42, 'steps': 88, 'passes': 2, 'checkpoints': [44, 88],
        'DPO_beta': .1, 'DPO_label_smoothing': 0, 'SFT_auxiliary_loss': 0,
        'loss': {'sft': 'Mean chosen completion cross entropy; prompt masked, EOS/newline supervised.',
            'dpo': 'softplus(-beta*((sum_logp_chosen-sum_logp_rejected)-(sum_ref_logp_chosen-sum_ref_logp_rejected))); no length normalization or NLL auxiliary.'},
        'reference_cache': 'All44 complete chosen/rejected suffix logps at immutable parent in differentiable FP32 train mode; fixed before any optimizer update.',
        'technical_probe': 'Independent sequence logp and DPO parent-gradient identity, finite gradients, reversible first update, save/reload/reset/replay, full200 native validation and endpoint fresh reload.',
        'selection': 'Fixed88 endpoint for BOTH arms;44 diagnostic only. Dev gate frozen before regression outputs; both systems evaluated regardless. No endpoint selection using exposed300.',
        'training_data': '27 unchanged legacy real preference pairs +17 new source-reviewed pairs; all chosen original targets and rejected existing local historical outputs. No rewrites, synthetic sources or API calls.',
        'max_training_sequence': 1024, 'truncation': False, 'max_metal_memory_GiB': 16,
        'inference': 'Same frozen source/module/key prompt, native greedy TF32=1,max512; no glossary/extra context.',
        'regression_prompts': 'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl',
        'generation_run': 'runs/2026-10-03_coverage_dpo_generation_01',
        'evaluation': {'dev_rows': 200, 'exposed_regression_rows': 300, 'quality': ['full COMET', 'corpus BLEU zh', 'chrF'],
            'primary_contrast': 'new44 DPO minus new44 SFT; paired group-bootstrap2000 seed42. Parent, old27 SFT/DPO and alpha1 controls secondary.',
            'COMET_overflow': 'Retain full text; withhold affected entire-system COMET. Never truncate or average a subset.',
            'dev_gate': 'Full COMET;zero caps/empty/large dynamic repetitions;COMET and BLEU points >= G_parent;syntax-review candidates <= parent. Candidate flags are not human error accuracy.',
            'regression_reselection': False, 'DeepSeek': 'Reuse ten frozen rounds with uncertainty; no API calls.'},
        'numerical_policy': {'training_floating_dtype': 'float32', 'training_MLX_ENABLE_TF32': '0',
            'reference_path': 'same differentiable train mode', 'base_quantization': 'packed4bit unchanged',
            'evaluation': 'separate serial native precision TF32=1', 'initial_loss_log2_absolute_tolerance': 1e-5,
            'initial_gradient_identity_absolute_tolerance': 1e-5},
        'limitations': ['Assistant labels and project targets are fallible, not human gold.',
            'Data are few and risk-enriched; one parent/order seed cannot establish stable superiority.',
            'Old27 comparisons change data size, token budget and update count; gains cannot be attributed to coverage alone.',
            'SFT/DPO share chosen examples/order/updates, but DPO also optimizes negative tokens and consumes more compute.',
            'Dev200 repeatedly explored; original test300 is exposed regression. Challenge100 remains unopened.',
            'Variable cues are retrieval signals, not proven actor labels or runtime UI tests.'],
        'references': [{'title': 'Direct Preference Optimization', 'url': 'https://arxiv.org/abs/2305.18290',
            'role': 'Reuse previously verified standard DPO formulation; local MLX adaptation.'}],
        'arms': {arm: {'run': f'runs/2026-10-03_coverage_{arm}_01', 'package': str(PACKAGE.relative_to(ROOT)),
            'initial_loss_reference_run': 'runs/2026-09-27_sft_replay_random_matched_01', **stats} for arm in ['sft', 'dpo']},
        'frozen_data': [item(p) for p in sorted(PACKAGE.rglob('*')) if p.is_file()]}
    save(PROTOCOL, cfg, exclusive=True)
    save(QUEUE / 'data-preflight.json', {'status': 'PASS', 'utc': utc(), **stats,
        'source_target_negative_provenance_exact': True, 'same_prompt_tokens_as_saved_rollouts': True,
        'all_EOS_supervised': True, 'heldout_checks': isolation, 'human_gold': False}, exclusive=True)
    save(QUEUE / 'plan.json', {'protocol': item(PROTOCOL), 'order': ['sft', 'dpo'], 'GPU_serial': True,
        'finite_queue_only': True, 'automatic_monitoring': False,
        'phases': ['train both88', 'independent training audit', 'dev200 both and full scores',
            'freeze dev gates', 'exposed regression300 both and full scores', 'independent audit', 'curves and editable Excel']}, exclusive=True)
    save(QUEUE / 'state.json', {'stage': 'DATA_PREPARED_GPU_PROBES_NOT_RUN', 'utc': utc()}, exclusive=True)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
