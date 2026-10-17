from __future__ import annotations

import hashlib
import json
from pathlib import Path

from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
PILOT = ROOT / 'results/four_questions_20260918/frozen'

FRESH = {
    'ace': [
        'Our last surviving player aced the enemy squad, eliminating all five opponents in one round.',
        'She aced the opposing team without any help, earning all five kills before the round ended.',
    ],
    'aggro': [
        'The tank used a taunt to regain aggro so the boss would stop attacking the healer.',
        'After the rogue dealt a burst of damage, the boss turned toward him because he had gained aggro.',
    ],
    'camp': [
        'Instead of moving toward the objective, he camped behind a crate to ambush passing enemies.',
        'The sniper camped at the spawn exit and shot each opponent who came through.',
    ],
    'carry': [
        'Despite four struggling teammates, the mage carried the match with most of the kills and damage.',
        'Their best player carried the losing team to victory by winning every decisive fight.',
    ],
    'craft': [
        'The player crafted a shield by combining iron and wood at the workbench.',
        'Open the recipe menu to craft healing potions from the herbs in your inventory.',
    ],
    'creep': [
        'The tower shot at the enemy creeps as the small computer-controlled units advanced along the lane.',
        'Each wave of creeps marched down the lane automatically and awarded gold when killed.',
    ],
    'dive': [
        'The tank absorbed turret shots while her teammates dove the enemy hiding under that turret.',
        'They decided to dive the low-health marksman beneath his defensive tower and escape before it killed them.',
    ],
    'farm': [
        'The marksman avoided fights and farmed lane minions to earn enough gold for a new item.',
        'She farmed jungle monsters repeatedly to gain experience and gold before joining her teammates.',
    ],
    'flank': [
        'The attackers flanked the defending squad through a side corridor and fired from behind.',
        'While her allies attacked from the front, she flanked the enemy position through the eastern passage.',
    ],
    'grind': [
        'He grinded the same monster camp for hours to earn enough experience for the next character level.',
        'She had to grind repeated dungeon runs all weekend to raise her character from level forty to fifty.',
    ],
    'kite': [
        'The ranger kited the slow monster by shooting, stepping back, and shooting again outside its reach.',
        'She kited the melee boss around a pillar, dealing damage while keeping far enough away to avoid its attacks.',
    ],
    'peel': [
        'The guardian used a knockback to peel the attacker away from the allied healer.',
        'She peeled for the marksman by blocking the assassin and forcing him away from her teammate.',
    ],
    'poke': [
        'The archer poked the enemy team with distant shots, wearing down their health before the main fight.',
        'From outside melee range, the mage repeatedly poked the defenders with small bursts of damage.',
    ],
    'root': [
        'The root prevented the warrior from moving for three seconds, although he could still attack.',
        'After the druid cast a root, the enemy stayed in one spot but remained able to use abilities.',
    ],
    'snowball': [
        'The team snowballed its early gold advantage into more kills, towers, and eventually a victory.',
        'Her first two kills let her snowball a small lead into an overwhelming advantage for the rest of the match.',
    ],
    'stack': [
        'Every attack stacked another damage bonus, with a maximum of ten bonuses active at once.',
        'The player stacked five copies of the temporary attack buff before challenging the boss.',
    ],
    'stun': [
        'The stun left the enemy unable to move, attack, or cast spells for two seconds.',
        'Her hammer inflicted a stun that briefly stopped the opponent from taking any action.',
    ],
    'support': [
        'The support healed the marksman, placed vision wards, and protected the team during fights.',
        'Our support spent gold on vision items and stayed beside the damage dealer to keep him alive.',
    ],
    'trade': [
        'The two laners traded health as each hit the other once, then both retreated.',
        'She traded damage with the opposing laner, losing some health but taking even more from him.',
    ],
    'ward': [
        'He placed a ward beside the river to reveal enemy movement on the map.',
        'The enemy destroyed our ward, removing the vision it had provided around the objective.',
    ],
}

VARIANTS = [
    ('qwen7b_base_plain', 'Qwen2.5-7B', 'plain', 25),
    ('qwen7b_instruct_plain', 'Qwen2.5-7B-Instruct', 'plain', 25),
    ('qwen7b_instruct_chat', 'Qwen2.5-7B-Instruct', 'chat', 25),
    ('yi9b_base_plain', 'Yi-1.5-9B', 'plain', 43),
    ('qwen14b_base_plain', 'Qwen2.5-14B', 'plain', 43),
]


def frozen_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() != content:
        raise ValueError(f'Frozen material already differs: {path}')
    if not path.exists():
        path.write_text(content)


def main():
    old = [json.loads(x) for x in (PILOT/'observations.jsonl').read_text().splitlines()]
    source = {(r['term'], r['condition']): r for r in old}
    records = []
    for term in sorted(FRESH):
        original = source[term, 'gaming_original']
        daily = source[term, 'daily_original']
        records.append({**daily, 'sentence_set': 'daily_original', 'example_set': 'everyday', 'pilot_seen': True})
        tail = f"{original['sentence']}\n{term}\n翻译成中文是："
        prefixes = {}
        for example_set, key in [('everyday', 'gaming_original'), ('balanced', 'gaming_balanced')]:
            prompt = source[term, key]['prompt']
            if not prompt.endswith(tail):
                raise ValueError(f'Unexpected prompt: {term}/{key}')
            prefixes[example_set] = prompt[:-len(tail)]
        for set_id, sentence in enumerate([original['sentence'], *FRESH[term]]):
            for example_set, prefix in prefixes.items():
                condition = f'game_s{set_id}_{example_set}'
                records.append({**original, 'record_id': f'{term}__{condition}', 'condition': condition,
                                'sentence': sentence, 'prompt': prefix+f'{sentence}\n{term}\n翻译成中文是：',
                                'sentence_set': f's{set_id}', 'example_set': example_set,
                                'pilot_seen': set_id == 0})
    if len(records) != 140 or len({r['record_id'] for r in records}) != 140:
        raise ValueError('Wrong experimental unit coverage')
    frozen = OUT/'frozen'
    frozen_write(frozen/'task_inputs.jsonl', ''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in records))
    frozen_write(frozen/'rubric.json', (PILOT/'rubric.json').read_text())
    variants, preflight = [], []
    for tag, model_name, style, block in VARIANTS:
        model_path = (ROOT/'models'/model_name).resolve()
        tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
        rows, failures = [], []
        for record in records:
            prompt = record['prompt']
            if style == 'chat':
                prompt = tok.apply_chat_template([{'role': 'user', 'content': prompt}], tokenize=False,
                                                 add_generation_prompt=True)
            row = {**record, 'task_prompt': record['prompt'], 'prompt': prompt, 'prompt_style': style,
                   'diagnostic_candidates': ['制作','制造','铸造','打造','锻造'] if record['term']=='craft' else []}
            prefix = tok(prompt, add_special_tokens=False)['input_ids']
            suffixes = []
            for role in ['everyday', 'gaming']:
                full = tok(prompt+row[f'cand_{role}'], add_special_tokens=False)['input_ids']
                if full[:len(prefix)] != prefix or len(full) == len(prefix):
                    raise ValueError(f'Candidate continuation boundary: {tag}/{row["record_id"]}/{role}')
                suffixes.append(full[len(prefix):])
            e, g = [x[0] for x in suffixes]
            if e == g or any(not tok.decode([i]).strip() or '\ufffd' in tok.decode([i]) for i in [e, g]):
                failures.append(row['record_id'])
            rows.append(row)
        if failures:
            raise ValueError(f'First-token readout requires a different protocol: {tag}: {failures}')
        frozen_write(frozen/f'{tag}.jsonl', ''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows))
        lookup = {r['record_id']:r for r in rows}
        patches = []
        for anchor_index, term in enumerate(['craft','kite','support']):
            target_id = f'{term}__game_s0_everyday'
            target = lookup[target_id]
            for mode, kind, donor in [('self','self',target_id),('same_daily','same_daily',f'{term}__daily_original')]:
                spec = dict(kind=kind,target_record_id=target_id,source_record_id=f'{term}__game_s1_everyday',donor_record_id=donor)
                patches.append({**target,'record_id':f'{term}__patch_{mode}','condition':f'patch_{mode}','patch':spec})
            for sentence_index in [1,2]:
                source_id = f'{term}__game_s{sentence_index}_everyday'
                spec = dict(kind='same_game',target_record_id=target_id,source_record_id=source_id)
                mode = f'same_game_s{sentence_index}'
                patches.append({**target,'record_id':f'{term}__patch_{mode}','condition':f'patch_{mode}','patch':spec})
                for index, donor_term in enumerate(['aggro','flank','stun']):
                    spec = dict(kind='cross_game',target_record_id=target_id,source_record_id=source_id,
                                donor_record_id=f'{donor_term}__game_s{sentence_index}_everyday')
                    mode = f'cross_game_s{sentence_index}_{index}'
                    patches.append({**target,'record_id':f'{term}__patch_{mode}','condition':f'patch_{mode}','patch':spec})
                for index in range(3):
                    spec = dict(kind='random',target_record_id=target_id,source_record_id=source_id,
                                seed=2026091801+anchor_index*100+sentence_index*10+index)
                    mode = f'random_s{sentence_index}_{index}'
                    patches.append({**target,'record_id':f'{term}__patch_{mode}','condition':f'patch_{mode}','patch':spec})
        if len(patches) != 48:
            raise ValueError('Unexpected intervention coverage')
        frozen_write(frozen/f'{tag}.patches.jsonl', ''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in patches))
        config = json.loads((model_path/'config.json').read_text())
        index = json.loads((model_path/'model.safetensors.index.json').read_text())
        shards = set(index['weight_map'].values())
        if any(not (model_path/s).is_file() for s in shards):
            raise ValueError(f'Missing model shards: {tag}')
        variants.append(dict(tag=tag, model=model_name, model_path=str(model_path), prompt_style=style,
                             block=block, layer_count=config['num_hidden_layers'], hidden_size=config['hidden_size'],
                             observations=140, planned_patch_targets=['craft', 'kite', 'support']))
        preflight.append(dict(tag=tag, records=len(rows), candidate_boundary_errors=0, unusable_first_pairs=0,
                              model_type=config['model_type'], tokenizer=type(tok).__name__,
                              add_special_tokens=False, tokenizer_add_bos_token=getattr(tok,'add_bos_token',None)))
    frozen_write(frozen/'variants.json', json.dumps(variants, ensure_ascii=False, indent=2)+'\n')
    frozen_write(frozen/'preflight.json', json.dumps(preflight, ensure_ascii=False, indent=2)+'\n')
    frozen_write(frozen/'design.json', json.dumps(dict(
        purpose='Replicate and try to falsify four-question findings across new contexts and the three comparison axes',
        source_sha256={f:hashlib.sha256((PILOT/f).read_bytes()).hexdigest() for f in ['observations.jsonl','rubric.json']},
        terms=sorted(FRESH), new_sentences=40, original_terms_not_a_new_random_sample=True,
        overlap_diagnostic_terms=['flank','kite','stack'], frozen_before_new_inference=True,
        observation_units_per_variant=140, total_variants=5, total_observation_units=700,
        intervention_targets=['craft','kite','support'], donor_sentence_sets=['s1','s2'],
        cross_donor_terms=['aggro','flank','stun'], random_seed_rule='2026091801 + anchor_index*100 + sentence_index*10 + repeat_index; 3 repeats per source',
        patch_units_per_variant=48, total_patch_units=240,
        patch_policy='All predeclared anchors and sources retained regardless of output; repair claims require target incorrect and source semantically acceptable after review.',
        precision='bfloat16', decoding='greedy raw logits; max_new_tokens 32; model-native EOS; no logits processors',
        semantic_review='Agent-assisted provisional, not independent human blind review',
        craft_candidate_diagnostics=['制作','制造','铸造','打造','锻造'],
        diagnostics_note='Added after the pilot but before this inference; not all are acceptable translations in every sentence; original margin remains unchanged.',
        stop_rule='Complete the frozen units once; no new rounds chosen because of desired results',
        external_sources=['https://huggingface.co/Qwen/Qwen2.5-7B-Instruct','https://huggingface.co/Qwen/Qwen2.5-14B','https://huggingface.co/01-ai/Yi-1.5-9B'],
    ), ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({'variants':len(variants),'observations':700,'patches':240,'preflight':'passed'},ensure_ascii=False))


if __name__ == '__main__':
    main()
