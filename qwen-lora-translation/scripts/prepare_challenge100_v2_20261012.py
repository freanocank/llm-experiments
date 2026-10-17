"""Preserve the broad draft-overlap failure; audit actual immutable training ancestry."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
import unicodedata
from string import Template
from challenge100_support_20261012 import *
from corpus_rules import normalized

def main():
    assert not (RUN / 'inputs/freeze.json').exists()
    assert not list((RUN / 'outputs').glob('*.json*'))
    p = read(CONFIG); verify(p['required_files'])
    old = read(RUN / 'inputs/isolation-audit.json')
    bad = [a for a in old['audits'] if any(a['intersections'].values())]
    draft = ROOT / 'data/prepared/ek2-curation-20260922-draft01/canonical/train_sft.jsonl'
    assert len(bad) == 1 and bad[0]['file']['path'] == str(draft)
    evidence = [ROOT / 'runs' / run / 'inputs' / f for run in (
        '2026-09-27_metricx_half_lr_seed44_train_01',
        '2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01') for f in ('config.json', 'training_order.json')]
    grpo_config, sft_config = read(evidence[0]), read(evidence[2])
    sft_path = ROOT / grpo_config['sft_training_canonical']
    grpo_path = PACKAGE / 'canonical/train_grpo.jsonl'
    assert sft_path == ROOT / sft_config['dataset'] / 'canonical/train_sft.jsonl'
    assert sft_config['initialization'] == 'fresh_base'
    assert grpo_config['sft_adapter_sha256'] == '4c70830084ad5615bcc683334b4072daff1f5630d75640f5b01624edb9a6dd19'
    sft_order, grpo_order = read(evidence[3])['ids'], read(evidence[1])['ids']
    sft_rows, grpo_rows = rows(sft_path), rows(grpo_path)
    assert len(sft_rows) == 6928 and len(grpo_rows) == 1003
    assert isinstance(sft_order, list) and isinstance(grpo_order, list)
    assert set(sft_order) == {r['segment_id'] for r in sft_rows}
    assert set(grpo_order) == {r['segment_id'] for r in grpo_rows}
    amendment = {'utc': utc(), 'original_protocol': item(CONFIG), 'original_failure_preserved': item(RUN / 'inputs/isolation-audit.json'),
        'reason': 'The first audit treated every prepared draft as actual training. Only one abandoned draft overlaps (3 IDs); immutable selected-run configs and complete exposure orders point to expanded v2 SFT and real-v0.1 GRPO, not that draft.',
        'actual_training_ancestry': [item(sft_path), item(grpo_path)], 'ancestry_evidence': [item(e) for e in evidence],
        'retained_global_draft_overlap': bad, 'all_other_prepared_canonical_training_files_zero_overlap': True,
        'change': 'Classify unused draft overlap separately from actual training exposure; no challenge entry, model, prompt, score, decoding setting or system selection changes.',
        'challenge_population_unchanged': 100, 'challenge_generation_already_done': 0,
        'new_preparation_code': item(Path(__file__))}
    save(ROOT / 'configs/challenge100_isolation_amendment_20261012.json', amendment, exclusive=True)
    source = rows(PACKAGE / 'evaluation/challenge.inputs.jsonl'); refs = rows(PACKAGE / 'evaluation/challenge.references.jsonl')
    canonical = rows(PACKAGE / 'canonical/challenge.jsonl'); ids = rows(PACKAGE / 'ids/challenge.jsonl')
    assert len(source) == len(refs) == len(canonical) == len(ids) == 100
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True, trust_remote_code=False)
    template = read(PACKAGE / 'prompt.json'); prompts, scoring = [], []
    for index, (s, r, c, i) in enumerate(zip(source, refs, canonical, ids), 1):
        assert s['segment_id'] == r['segment_id'] == c['segment_id'] == i['segment_id']
        assert s['source'] == r['source'] == c['source'] and r['reference'] == c['target'] and c['split'] == 'challenge'
        assert s['leakage_group_id'] == c['leakage_group_id'] == i['leakage_group_id']
        messages = [{'role': 'system', 'content': template['system']}, {'role': 'user', 'content': Template(template['user_template']).substitute(module=s['module'], context=s['context'], source=s['source'])}]
        assert messages == s['messages']
        tokens = tok.apply_chat_template(messages, tokenize=True, return_dict=False, add_generation_prompt=True, **template['chat_template_kwargs'])
        assert len(tokens) + 512 <= 4096
        common = {'index': index, 'segment_id': s['segment_id'], 'group_id': c['leakage_group_id'], 'key': c['key'], 'source': s['source'], 'module': s['module'], 'context': s['context'], 'split': 'challenge'}
        prompts.append({**common, 'messages': messages, 'tokens': tokens}); scoring.append({**common, 'reference': r['reference']})
    sets = {'id': {r['segment_id'] for r in canonical}, 'group': {r['leakage_group_id'] for r in canonical},
        'normalized': {normalized(r['source']) for r in canonical}, 'NFKC_normalized': {normalized(unicodedata.normalize('NFKC', r['source'])) for r in canonical}}
    current = []
    for path in (sft_path, grpo_path, PACKAGE / 'canonical/valid.jsonl', PACKAGE / 'canonical/test.jsonl'):
        other = rows(path)
        other_sets = {'id': {r['segment_id'] for r in other}, 'group': {r['leakage_group_id'] for r in other},
            'normalized': {normalized(r['source']) for r in other}, 'NFKC_normalized': {normalized(unicodedata.normalize('NFKC', r['source'])) for r in other}}
        intersections = {k: sorted(sets[k] & other_sets[k]) for k in sets}
        assert not any(intersections.values())
        current.append({'file': item(path), 'records': len(other), 'intersections': intersections})
    save(RUN / 'inputs/isolation-audit-v2.json', {'utc': utc(), 'pass': True, 'audits': current, 'draft_overlap_not_hidden': bad, 'population': 100, 'groups': len(sets['group'])}, exclusive=True)
    for name, values in [('prompts.jsonl', prompts), ('scoring_rows.jsonl', scoring)]:
        assert not (RUN / 'inputs' / name).exists()
        for value in values: append(RUN / 'inputs' / name, value)
    save(RUN / 'inputs/profile.json', {'records': 100, 'groups': len(sets['group']), 'max_prompt_tokens': max(len(x['tokens']) for x in prompts), 'isolation_actual_training_pass': True, 'unused_draft_overlap': 3, 'no_exclusion': True}, exclusive=True)
    paths = [CONFIG, ROOT / 'configs/challenge100_isolation_amendment_20261012.json', Path(__file__), *evidence]
    paths += sorted((RUN / 'inputs').glob('*.json*'))
    save(RUN / 'inputs/freeze.json', {'utc': utc(), 'files': p['required_files'] + [item(x) for x in paths]}, exclusive=True)
    save(RUN / 'run-manifest.json', {'status': 'prepared', 'utc': utc(), 'protocol_sha256': sha(CONFIG), 'freeze_sha256': sha(RUN / 'inputs/freeze.json'), 'challenge_opened': True, 'challenge_population': 100, 'training_updates': 0, 'preparation_attempt': 2})
    save(QUEUE / 'state.json', {'status': 'PREPARED', 'utc': utc(), 'pid': None})
    event('preparation_v2_complete', records=100, groups=len(sets['group']), actual_training_isolation=True, retained_unused_draft_overlap=3)

if __name__ == '__main__':
    try: main()
    except BaseException:
        failure('preparation-v2')
        raise
