"""Register first, then open all 100 frozen challenge entries without selection."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
import argparse
import re
import subprocess
import unicodedata
from string import Template
from challenge100_support_20261012 import *
from corpus_rules import normalized

def register():
    assert not CONFIG.exists(), 'Do not replace the preregistration'
    assert not (RUN / 'inputs/prompts.jsonl').exists()
    manifest = read(PACKAGE / 'manifest.json')
    wanted = ['canonical/challenge.jsonl', 'evaluation/challenge.inputs.jsonl',
              'evaluation/challenge.references.jsonl', 'ids/challenge.jsonl',
              'prompt.json', 'training/sft/valid.jsonl']
    required = []
    for path in wanted:
        f = next(x for x in manifest['files'] if x['path'] == path)
        actual = item(PACKAGE / path)
        assert actual['sha256'] == f['sha256']
        required.append(actual)
    seed = ROOT / 'adapters/2026-09-27_metricx_half_lr_seed44_train_01/step-0500'
    sft = ROOT / 'adapters/2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01/step-6928'
    assert sha(seed / 'adapters.safetensors') == '9681ee56b379ac2f8073186e86bd52cfe85f36fd1db75a51bba9031c52116426'
    assert sha(sft / 'adapters.safetensors') == '4c70830084ad5615bcc683334b4072daff1f5630d75640f5b01624edb9a6dd19'
    assert sha(MODEL / 'model.safetensors') == '5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db'
    systems = [
        {'key': 'seed44', 'name': 'Seed44 GRPO step500', 'adapter_directory': str(seed),
         'reproduction_report': str(ROOT / 'reports/grpo-half-lr-seed44-20260927/comparison.local.json'), 'column': 'G'},
        {'key': 'sft', 'name': 'Expanded SFT rank16 step6928', 'adapter_directory': str(sft),
         'reproduction_report': str(ROOT / 'reports/strong-sft-grpo-low-lr-20260924/comparison.local.json'), 'column': 'S'},
        {'key': 'base', 'name': 'Qwen3.5-4B MLX 4bit base', 'adapter_directory': None,
         'reproduction_report': str(ROOT / 'reports/validation-2026-09-22-v2/comparison.local.json'), 'column': 'base'},
    ]
    isolation = sorted((ROOT / 'data/prepared').glob('**/canonical/train_sft.jsonl'))
    isolation += [PACKAGE / 'canonical/train_grpo.jsonl', PACKAGE / 'canonical/valid.jsonl', PACKAGE / 'canonical/test.jsonl']
    code = [ROOT / 'scripts' / name for name in (
        'challenge100_support_20261012.py', 'prepare_challenge100_20261012.py',
        'run_challenge100_local_20261012.py', 'run_valid_comparison.py',
        'sft_support.py', 'corpus_rules.py', 'grpo_reward_worker.py')]
    sources = required + [item(MODEL / n) for n in ('model.safetensors', 'config.json', 'tokenizer.json', 'tokenizer_config.json')]
    for system in systems:
        if system['adapter_directory']:
            sources += [item(Path(system['adapter_directory']) / n) for n in ('adapters.safetensors', 'adapter_config.json')]
        sources.append(item(system['reproduction_report']))
    sources += [item(p) for p in isolation + code]
    p = {'created_utc': utc(), 'status': 'PREREGISTERED_BEFORE_CHALLENGE_TEXT_ACCESS',
         'purpose': 'Final fixed-candidate difficult-set evaluation; no model, checkpoint, prompt or decoding selection on this set.',
         'population': 100, 'source_files': required, 'systems_in_execution_order': systems,
         'generation': {'model': str(MODEL), 'precision': 'original native BF16/FP32 with unchanged packed4bit weights',
                        'MLX_ENABLE_TF32': '1', 'greedy': True, 'max_tokens': 512, 'context_limit': 4096,
                        'thinking': False, 'glossary_injection': False, 'strip_outer_whitespace_for_metrics_only': True,
                        'reproduction_gate': 'First three historic dev translations must match exactly for each local system'},
         'metrics': {'COMET': 'Unbabel/wmt22-comet-da original checkpoint, full text, actual encoder capacity',
                     'BLEU': 'sacrebleu zh / exp / effective_order=False', 'chrF': 'char6 word0 beta2',
                     'overflow_policy': 'Preserve all texts and errors; no truncation, exclusion, penalty or fabricated score. If native COMET cannot score every entry, whole-system mean stays unavailable; report full BLEU/chrF.'},
         'isolation_files': [str(p) for p in isolation],
         'comparison': {'primary': 'seed44 vs sft and base on the same 100 entries',
                        'uncertainty': '2000 leakage-group bootstrap draws, seed42; exploratory descriptive intervals on a deliberately difficult set',
                        'DeepSeek': 'No challenge cache known; new paid requests require the pending user decision. No API call authorized by this local protocol.'},
         'sealed_until_now': True, 'post_opening': 'Exposed final challenge; not reusable as unseen confirmation or training data',
         'training_updates': 0, 'automations': 'remain stopped', 'required_files': sources}
    save(CONFIG, p, exclusive=True)
    save(QUEUE / 'preregistration-receipt.json', {'utc': utc(), 'protocol': item(CONFIG),
         'challenge_text_read': False, 'source_integrity_pass': True}, exclusive=True)
    save(QUEUE / 'state.json', {'status': 'PREREGISTERED', 'utc': utc(), 'pid': None})
    event('preregistered_before_challenge_text_access', protocol_sha256=sha(CONFIG), systems=[x['key'] for x in systems])

def prepare():
    assert not (RUN / 'inputs/freeze.json').exists()
    p = read(CONFIG)
    verify(p['required_files'])
    save(RUN / 'run-manifest.json', {'status': 'preparing', 'utc': utc(), 'protocol_sha256': sha(CONFIG), 'training_updates': 0})
    event('challenge_opened_for_fixed_evaluation', protocol_sha256=sha(CONFIG), no_training=True)
    source = rows(PACKAGE / 'evaluation/challenge.inputs.jsonl')
    refs = rows(PACKAGE / 'evaluation/challenge.references.jsonl')
    canonical = rows(PACKAGE / 'canonical/challenge.jsonl')
    identities = rows(PACKAGE / 'ids/challenge.jsonl')
    assert len(source) == len(refs) == len(canonical) == len(identities) == 100
    assert len({x['segment_id'] for x in source}) == 100
    template = read(PACKAGE / 'prompt.json')
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True, trust_remote_code=False)
    prepared, scoring = [], []
    for index, (s, r, c, identity) in enumerate(zip(source, refs, canonical, identities), 1):
        assert s['segment_id'] == r['segment_id'] == c['segment_id'] == identity['segment_id']
        assert s['source'] == r['source'] == c['source']
        assert r['reference'] == c['target'] and c['split'] == 'challenge'
        assert s['leakage_group_id'] == c['leakage_group_id'] == identity['leakage_group_id']
        expected = [{'role': 'system', 'content': template['system']},
                    {'role': 'user', 'content': Template(template['user_template']).substitute(module=s['module'], context=s['context'], source=s['source'])}]
        assert s['messages'] == expected, 'Prompt export differs from frozen source-only renderer'
        tokens = tokenizer.apply_chat_template(expected, tokenize=True, return_dict=False, add_generation_prompt=True, **template['chat_template_kwargs'])
        assert len(tokens) + 512 <= 4096, 'Full input exceeds local context; no truncation'
        common = {'index': index, 'segment_id': s['segment_id'], 'group_id': c['leakage_group_id'],
                  'key': c['key'], 'source': s['source'], 'module': s['module'], 'context': s['context'], 'split': 'challenge'}
        prepared.append({**common, 'messages': expected, 'tokens': tokens})
        scoring.append({**common, 'reference': r['reference']})
    sets = {'id': {r['segment_id'] for r in canonical}, 'group': {r['leakage_group_id'] for r in canonical},
            'normalized': {normalized(r['source']) for r in canonical},
            'NFKC_normalized': {normalized(unicodedata.normalize('NFKC', r['source'])) for r in canonical}}
    audits = []
    for path in p['isolation_files']:
        other = rows(path)
        other_sets = {'id': {r['segment_id'] for r in other}, 'group': {r['leakage_group_id'] for r in other},
                      'normalized': {normalized(r['source']) for r in other},
                      'NFKC_normalized': {normalized(unicodedata.normalize('NFKC', r['source'])) for r in other}}
        audits.append({'file': item(path), 'count': len(other), 'intersections': {k: sorted(sets[k] & other_sets[k]) for k in sets}})
    passed = all(not overlap for a in audits for overlap in a['intersections'].values())
    save(RUN / 'inputs/isolation-audit.json', {'utc': utc(), 'pass': passed, 'population': 100, 'groups': len(sets['group']), 'audits': audits}, exclusive=True)
    assert passed, 'Challenge overlap detected; no rows removed'
    for filename, values in [('prompts.jsonl', prepared), ('scoring_rows.jsonl', scoring)]:
        for v in values:
            append(RUN / 'inputs' / filename, v)
    save(RUN / 'inputs/profile.json', {'records': 100, 'groups': len(sets['group']), 'max_prompt_tokens': max(len(r['tokens']) for r in prepared),
         'max_source_words': max(len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", r['source'])) for r in prepared),
         'no_exclusion': True, 'prompt_renderer_exact_match': True, 'isolation_pass': passed}, exclusive=True)
    frozen = p['required_files'] + [item(CONFIG)] + [item(f) for f in sorted((RUN / 'inputs').glob('*.json*'))]
    save(RUN / 'inputs/freeze.json', {'utc': utc(), 'files': frozen}, exclusive=True)
    save(RUN / 'run-manifest.json', {'status': 'prepared', 'utc': utc(), 'protocol_sha256': sha(CONFIG), 'freeze_sha256': sha(RUN / 'inputs/freeze.json'),
         'challenge_population': 100, 'challenge_groups': len(sets['group']), 'challenge_opened': True, 'training_updates': 0})
    save(QUEUE / 'state.json', {'status': 'PREPARED', 'utc': utc(), 'pid': None})
    event('preparation_complete', records=100, groups=len(sets['group']), max_prompt_tokens=max(len(r['tokens']) for r in prepared))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=['register', 'prepare']); args = parser.parse_args()
    try:
        register() if args.mode == 'register' else prepare()
    except BaseException:
        failure('preparation-' + args.mode)
        raise
