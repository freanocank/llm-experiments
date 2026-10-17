from __future__ import annotations

import hashlib
import json
from pathlib import Path

from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
PREVIOUS = ROOT / 'results/replication_20260918'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def main():
    frozen = OUT / 'frozen'
    if frozen.exists():
        raise RuntimeError('Frozen design already exists; use a new identity instead of overwriting')
    variant = json.loads((PREVIOUS / 'frozen/variants.json').read_text())[0]
    tok = AutoTokenizer.from_pretrained(variant['model_path'], local_files_only=True)
    original = [json.loads(x) for x in (PREVIOUS / 'frozen/qwen7b_base_plain.jsonl').read_text().splitlines()]
    observations = []
    for r in original:
        if r['condition'] not in {'daily_original', 'game_s0_everyday', 'game_s1_everyday', 'game_s2_everyday'}:
            continue
        r = dict(r)
        prompt, term = r['prompt'], r['term']
        suffix = '\n' + term + '\n翻译成中文是：'
        assert prompt.endswith(suffix)
        start = len(prompt) - len(suffix) + 1
        end = start + len(term)
        encoded = tok(prompt, add_special_tokens=False, return_offsets_mapping=True)
        offsets = encoded['offset_mapping']
        span = [i for i, (a,b) in enumerate(offsets) if a < end and b > start]
        assert span and offsets[span[0]][0] == start and offsets[span[-1]][1] == end
        assert all(start <= offsets[i][0] < offsets[i][1] <= end for i in span)
        assert tok.decode([encoded['input_ids'][i] for i in span]) == term
        r['positions'] = {
            'term': dict(token_index=span[-1], token_id=encoded['input_ids'][span[-1]], token=tok.decode([encoded['input_ids'][span[-1]]]), char_span=[start,end], term_token_indices=span, location='last token of final standalone English term line'),
            'answer': dict(token_index=len(encoded['input_ids'])-1, token_id=encoded['input_ids'][-1], token=tok.decode([encoded['input_ids'][-1]]), char_span=list(offsets[-1]), location='last prompt token before answer')
        }
        assert r['positions']['term']['token_index'] < r['positions']['answer']['token_index']
        r['frozen_prompt_token_ids'] = encoded['input_ids']
        r['capture_blocks'] = [14,25]
        r['block'] = 25
        r['position_name'] = 'answer'
        observations.append(r)
    by_id = {r['record_id']:r for r in observations}
    terms = sorted({r['term'] for r in observations})
    patches = []
    for ti, term in enumerate(terms):
        target = by_id[f'{term}__game_s0_everyday']
        cross_terms = [t for t in ['aggro','flank','stun'] if t != term][:2]
        for block in [14,25]:
            for position in ['term','answer']:
                specs = [dict(kind='self', source_record_id=target['record_id'], donor_record_id=target['record_id'], label='self'),
                         dict(kind='same_daily', source_record_id=f'{term}__daily_original', donor_record_id=f'{term}__daily_original', label='daily')]
                for si in [1,2]:
                    source = f'{term}__game_s{si}_everyday'
                    specs.append(dict(kind='same_game', source_record_id=source, donor_record_id=source, label=f'game_s{si}'))
                    for ci, donor in enumerate(cross_terms):
                        specs.append(dict(kind='cross_game', source_record_id=source, donor_record_id=f'{donor}__game_s{si}_everyday', label=f'cross_s{si}_{donor}'))
                    for ri in [0,1]:
                        seed = 2026091800 + ti * 100 + si * 10 + ri
                        specs.append(dict(kind='random', source_record_id=source, seed=seed, label=f'random_s{si}_{ri}'))
                assert len(specs) == 12
                for spec in specs:
                    spec['target_record_id'] = target['record_id']
                    for role in ['target','source','donor']:
                        if f'{role}_record_id' in spec:
                            spec[f'{role}_vector_id'] = f"{spec[f'{role}_record_id']}__b{block}__{position}"
                    patches.append(dict(target, record_id=f'{term}__b{block}__{position}__{spec["label"]}', condition='position_patch', block=block, position_name=position, patch=spec))
    assert len(observations) == 80 and len(terms) == 20 and len(patches) == 960
    assert len({r['record_id'] for r in patches}) == 960
    design = dict(
        purpose='Test whether intervention effects depend on the term-line versus answer-preparation position across all 20 prior terms.',
        exploratory_followup_to='replication_20260918', frozen_before_new_inference=True,
        model=variant, terms=terms, observations=80, patches=960, blocks=[14,25], layer_count=28,
        positions=['term','answer'], token_position_policy='Last token of standalone English term line versus final prompt token, never source-sentence occurrence; offsets and IDs frozen for every input.',
        input_policy='Same 80 existing inputs, same eight everyday demonstrations, no new terms or sentences. Baselines are repeated measurements for new vector capture, not independent replications.',
        source_policy='Original game sentence target; both s1 and s2 sources retained regardless of provisional correctness; same-daily reversal control.',
        cross_policy='First two of aggro, flank, stun excluding target; donor uses same s1/s2 index as reference; normalized to same-game displacement for that layer and position.',
        random_policy='Two repeats per same-game source; seed 2026091800 + alphabetical_term_index*100 + sentence_index*10 + repeat_index, same draw across compared positions/layers.',
        expected_self=80, expected_same_daily=80, expected_same_game=160, expected_cross=320, expected_random=320,
        precision='bfloat16', generation='Raw greedy, native EOS, max_new_tokens=32, no logits processors; hook once during prefill, removed before decoding.',
        primary_measure='Per-term mean over both same-game sources: delta D at term position minus delta D at answer position, separate blocks. D=gaming-first-token logit minus everyday-first-token logit.',
        statistics='20 paired term units, 5000 seeded bootstrap resamples of terms; keep donor and control repeats nested, never count 160 patches as 160 independent words; pointwise intervals, no uncorrected significance-layer search.',
        sensitivity='Report all 20 and separately exclude known overlapping labels flank/kite/stack; retain negative changes.',
        semantic_policy='Full generated tokens and first line retained; candidate gain is not translation improvement. Agent preliminary review is non-independent and non-blind; existing user-reviewed Excel is pending. All reasonable context-appropriate synonyms accepted, including farm resource farming and kite kiting.',
        repair_eligibility='Target judged incorrect AND source judged context-appropriate; uncertain and already-correct cases not counted as repairs. User input review does not imply output review.',
        technical_requirements=dict(single_prefill_hook=True, changed_positions_only_selected=True, self_full_tokens_and_D_exact=True, final_block_term_negative_control_exact=True, old_baselines_full_tokens_and_D_exact=True, matched_control_distance_ratio=[.95,1.05]),
        stop_rule='Complete frozen 80 + 960 once; failures stop queue; no additional models, layers, inputs, precision changes, or rounds chosen from favorable outcomes.',
        interpretation_limit='One 7B Base model, two selected blocks and two token positions. A stronger position effect does not locate stored knowledge or establish a unique semantic circuit.',
        source_sha256={str(p.relative_to(ROOT)):digest(p) for p in [PREVIOUS/'frozen/qwen7b_base_plain.jsonl', PREVIOUS/'runs/qwen7b_base_plain/observations.jsonl', PREVIOUS/'frozen/rubric.json', PREVIOUS/'code/run.py']})
    frozen.mkdir()
    for name,rows in [('observations',observations),('patches',patches)]:
        (frozen / f'{name}.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    write_json(frozen/'design.json',design)
    (frozen/'rubric.json').write_bytes((PREVIOUS/'frozen/rubric.json').read_bytes())
    write_json(frozen/'integrity.json',{str(p.relative_to(OUT)):digest(p) for p in sorted(frozen.iterdir())})
    print(json.dumps(dict(observations=80,patches=960,terms=20,model=variant['model'],all_positions_verified=True)))


if __name__ == '__main__':
    main()
