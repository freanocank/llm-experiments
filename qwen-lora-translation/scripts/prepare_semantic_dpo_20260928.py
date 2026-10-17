"""Freeze real targets and unchanged historical negatives after recorded review."""
import hashlib
import json
import shutil
import unicodedata
from collections import Counter

from semantic_dpo_support_20260928 import *

MINING = ROOT / 'reports/semantic-preference-mining-20260928'
ORIGINAL = ROOT / 'data/prepared/ek2-real-v0.1'
VALID = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
PACKAGE = ROOT / 'data/prepared/ek2-semantic-preference-v1-20260928'
ROLLOUTS = ROOT / 'runs/2026-09-24_metricx_strong_sft_low_lr_01/outputs/rollouts.local.jsonl'

def main():
    assert not any(p.exists() for p in [QUEUE, PACKAGE, PROTOCOL])
    pairs = read(MINING / 'accepted-pairs.json')
    assert len(pairs) == len({r['segment_id'] for r in pairs}) == 27
    assert read(MINING / 'review-summary.json')['minimum24_met']
    pairs.sort(key=lambda r: hashlib.sha256(('semantic42:' + r['segment_id']).encode()).hexdigest())
    canonical = {r['segment_id']: r for r in read_jsonl(ORIGINAL / 'canonical/train_grpo.jsonl')}
    messages = {r['segment_id']: r for r in read_jsonl(ORIGINAL / 'training/grpo/train.jsonl')}
    rollouts = {r['segment_id']: r for r in read_jsonl(ROLLOUTS)}
    selected = []
    for pair in pairs:
        sid = pair['segment_id']; row = canonical[sid]; historical = rollouts[sid]
        assert row['source'] == historical['source'] == pair['source']
        assert row['target'] == historical['reference'] == pair['project_target'] == messages[sid]['reference']
        assert row['leakage_group_id'] == pair['group_id']
        assert historical['step'] == pair['rollout_step']
        candidate = historical['candidates'][pair['candidate_index']]
        assert candidate['raw_text'] == pair['rejected_candidate']
        assert candidate['stop_reason'] == 'eos' and pair['project_target'] != pair['rejected_candidate']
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
    for folder in ['canonical', 'training/sft']:(PACKAGE / folder).mkdir(parents=True)
    for f in ['canonical/valid.jsonl', 'training/sft/valid.jsonl', 'prompt.json']:
        shutil.copyfile(VALID / f, PACKAGE / f)
    assert read(PACKAGE / 'prompt.json') == read(ORIGINAL / 'prompt.json')
    conversations = [{'messages':messages[r['segment_id']]['prompt'] + [{'role':'assistant', 'content':r['target']}]} for r in selected]
    for f, values in [('canonical/train_sft.jsonl', selected), ('training/sft/train.jsonl', conversations)]:
        with (PACKAGE / f).open('x') as stream:
            for row in values:stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok = AutoTokenizer.from_pretrained('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit', local_files_only=True, trust_remote_code=False)
    serialized = serialize_data(PACKAGE, tok, 'train_sft')
    kwargs = read(PACKAGE / 'prompt.json')['chat_template_kwargs']
    tokenized = []
    for pair, row, conversation in zip(pairs, serialized, conversations):
        sid = pair['segment_id']; prefix = row['prefix']; prompt = conversation['messages'][:-1]
        assert row['tokens'][:prefix] == rollouts[sid]['prompt_tokens'], 'Prompt drift'
        rejected = tok.apply_chat_template(prompt + [{'role':'assistant', 'content':pair['rejected_candidate']}], tokenize=True, return_dict=False, add_generation_prompt=False, **kwargs)
        assert rejected[:prefix] == row['tokens'][:prefix] and prefix < len(rejected) <= 1024
        assert 248046 in row['tokens'][-2:] and 248046 in rejected[-2:]
        # Historical raw text is preserved; the common chat template adds the same EOS/newline suffix.
        tokenized.append({**pair, 'chosen_tokens':row['tokens'], 'rejected_tokens':rejected, 'prefix':prefix,
                          'chosen_target_tokens':row['target_tokens'], 'rejected_target_tokens':len(rejected)-prefix})
    save(PACKAGE / 'preference-pairs.json', tokenized, exclusive=True)
    chosen_tokens = sum(x['chosen_target_tokens'] for x in tokenized)
    rejected_tokens = sum(x['rejected_target_tokens'] for x in tokenized)
    stats = {'pairs':27, 'passes':2, 'steps':54, 'chosen_tokens_per_pass':chosen_tokens, 'rejected_tokens_per_pass':rejected_tokens,
             'chosen_tokens_total':2*chosen_tokens, 'rejected_tokens_total':2*rejected_tokens,
             'max_complete_sequence':max(max(len(x['chosen_tokens']),len(x['rejected_tokens'])) for x in tokenized),
             'categories':dict(Counter(x['error_category'] for x in tokenized))}
    selection = {'utc':utc(), 'review_summary':item(MINING / 'review-summary.json'), 'source_pairs':item(MINING / 'accepted-pairs.json'),
        'selection':'All 27 accepted of 144 risk-enriched reviewed candidates, fixed SHA order repeated twice; minimum24 was declared before review.',
        'canonical_origin':item(ORIGINAL / 'canonical/train_grpo.jsonl'), 'messages_origin':item(ORIGINAL / 'training/grpo/train.jsonl'),
        'negative_origin':item(ROLLOUTS), 'heldout_checks':isolation, 'target_rewrites':0, 'new_model_outputs_for_training':0,
        'human_gold':False, 'reviewer':'assistant; judgments may be wrong; not independent human annotation',
        'challenge_read':False, 'challenge_isolation':'Subset of original frozen training GRPO partition; inherited original partition audit, not a fresh challenge-text scan.',
        'split_disclosure':'New SFT control intentionally trains on original GRPO training rows. Original SFT/GRPO experiments and held-out splits are unchanged.',
        'negative_serialization':'Unaltered saved candidate text reserialized using the same chat template as chosen, including EOS and trailing newline; not the historical sampling-token logp.', **stats}
    save(PACKAGE / 'selection.json', selection, exclusive=True)
    parent = 'adapters/2026-09-24_metricx_strong_sft_low_lr_01/step-0750'
    cfg = {'created_utc':utc(), 'status':'PREREGISTERED_BEFORE_NEW_UPDATES_AND_OUTPUTS',
        'hypothesis':'Source-grounded preference pairs may improve actor/condition/meaning fidelity; same-pair positive-only SFT separates data selection from the DPO objective.',
        'scope':'POST_TEST_EXPLORATORY_SEMANTIC_PREFERENCE_PILOT', 'initializer':parent,
        'initializer_sha256':sha(ROOT / parent / 'adapters.safetensors'),
        'initializer_selection':'Original seed42 GRPO checkpoint750, fixed before this direction; not the best exposed-test seed or a replay endpoint.',
        'base_model':'/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit',
        'base_sha256':'5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db',
        'rank':16, 'layers':32, 'scale':20, 'dropout':0, 'learning_rate':1e-6, 'optimizer':'fresh Adam in both arms; betas .9/.999, epsilon1e-8, bias correction',
        'gradient_clip':1.0, 'batch_size':1, 'seed':42, 'steps':54, 'passes':2, 'checkpoints':[27,54],
        'DPO_beta':0.1, 'DPO_label_smoothing':0, 'SFT_auxiliary_loss':0,
        'loss':{'sft':'Mean chosen completion cross entropy, prompt masked; same EOS/newline convention as legacy SFT.',
                'dpo':'softplus(-beta*((sum_logp_chosen-sum_logp_rejected)-(sum_ref_logp_chosen-sum_ref_logp_rejected))); fixed parent reference, no length normalization or auxiliary SFT loss.'},
        'reference_cache':'Compute all27 complete chosen/rejected suffix log probabilities at immutable initializer before any optimizer update; hash and reuse constants.',
        'technical_probe':'Initial DPO loss log2, sequence logp=-sumCE, full adapter-gradient identity at parent; reversible first update, save/reload/reset/replay equality; fresh reload200 loss.',
        'selection':'Fixed54 endpoint in BOTH arms. Step27 teacher loss diagnostic only. Dev provisional gates locked before generating new regression; evaluate both endpoints regardless.',
        'training_data':'27 original authorized project targets +27 existing historical model negatives. No target rewrites, synthetic sources, new API outputs or human-gold claim.',
        'prior_exposure':'dev200 and old test300 have been seen repeatedly; test300 is regression only, challenge100 unopened.',
        'max_training_sequence':1024, 'truncation':False, 'max_metal_memory_GiB':16,
        'inference':'Same frozen source/module/key prompt; native greedy MLX_ENABLE_TF32=1, max512, no glossary or extra context.',
        'regression_prompts':'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl',
        'generation_run':'runs/2026-09-28_semantic_dpo_generation_01',
        'evaluation':{'dev_rows':200, 'exposed_regression_rows':300, 'quality':['full COMET', 'corpus BLEU zh', 'chrF'],
            'primary_contrast':'dpo minus same-data sft; report paired group-bootstrap95% intervals and semantic examples, including harms.',
            'COMET_overflow':'Retain full text, withhold affected entire-system COMET; no truncation or subset average.',
            'dev_gate':'Full COMET, zero caps/empty/large dynamic repetitions, COMET and BLEU points >= G_parent, syntax-review candidates <= parent. Review flags are not error accuracy.',
            'regression_reselection':False, 'DeepSeek':'Reuse ten frozen rounds, no API calls.'},
        'limitations':['27 model-reviewed pairs, one order seed and one parent: small exploratory pilot, not stable-superiority evidence.',
            'Original references and assistant judgments are fallible; exclusions are not a corpus error-rate estimate.',
            'DPO reads extra negative tokens and does more compute; matched examples/order/updates/learning rate, not matched token compute.',
            'DPO can raise preference margins while reducing both chosen and rejected likelihood; record each separately.',
            'Original GRPO rows enter this new SFT control; comparison is new objective ablation, not a replacement for original matrix.',
            'Training-pair fit is not unseen semantic accuracy; regression is exposed and cannot confirm final superiority.'],
        'references':[{'title':'Direct Preference Optimization','url':'https://arxiv.org/abs/2305.18290'},
            {'title':'Original DPO loss implementation','url':'https://github.com/eric-mitchell/direct-preference-optimization/blob/main/trainers.py'},
            {'title':'A Preference-driven Paradigm for Enhanced Translation with Large Language Models','url':'https://aclanthology.org/2024.naacl-long.186/','role':'motivation only; that paper uses Plackett-Luce, not this DPO algorithm'},
            {'title':'Revisiting Negation in Neural Machine Translation','url':'https://aclanthology.org/2021.tacl-1.45/','role':'negation must be judged in context; keyword detection is only retrieval'}],
        'arms':{arm:{'run':f'runs/2026-09-28_semantic_{arm}_01', 'package':str(PACKAGE.relative_to(ROOT)),
                     'initial_loss_reference_run':'runs/2026-09-27_sft_replay_random_matched_01', **stats} for arm in ['sft','dpo']},
        'frozen_data':[item(p) for p in sorted(PACKAGE.rglob('*')) if p.is_file()]}
    save(PROTOCOL, cfg, exclusive=True)
    save(QUEUE / 'data-preflight.json', {'status':'PASS', 'utc':utc(), **stats, 'source_target_negative_provenance_exact':True,
         'same_prompt_tokens_as_saved_rollouts':True, 'all_EOS_supervised':True, 'heldout_checks':isolation, 'human_gold':False}, exclusive=True)
    save(QUEUE / 'plan.json', {'protocol':item(PROTOCOL), 'order':['sft','dpo'], 'GPU_serial':True, 'finite_queue_only':True,
         'automatic_monitoring':False, 'phases':['train both54','independent training audit','dev200 both and full scores','freeze dev gates','regression300 both and full scores','independent audit','curves and editable Excel']}, exclusive=True)
    save(QUEUE / 'state.json', {'stage':'DATA_PREPARED_GPU_PROBES_NOT_RUN','utc':utc()}, exclusive=True)
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__ == '__main__':main()
