"""Freeze the bounded support follow-up before new model inference."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from transformers import AutoTokenizer

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
MODEL = Path('/home/researcher/.cache/huggingface/hub/models--Qwen--Qwen2.5-7B/snapshots/d149729398750b98c0af14eb82c78cfe92750796')
SOURCE = ROOT / 'results/replication_20260918/runs/qwen7b_base_plain/observations.jsonl'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    frozen = HERE / 'frozen'
    frozen.mkdir(exist_ok=False)
    saved = {r['record_id']: r for r in map(json.loads, SOURCE.read_text().splitlines())}
    original = saved['support__game_s0_everyday']
    balanced = saved['support__game_s0_balanced']
    a, b = original['prompt'].splitlines(), balanced['prompt'].splitlines()
    assert len(a) == len(b) == 28 and a[0] == b[0] and a[-3:] == b[-3:]
    everyday = [a[1+3*i:4+3*i] for i in range(8)]
    mixed = [b[1+3*i:4+3*i] for i in range(8)]
    assert everyday[:4] == mixed[:4]
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    observations = []

    def make(rid, demos, sentence, family, **extra):
        prompt = '\n'.join([a[0]] + [line for d in demos for line in d] + [sentence, 'support', '翻译成中文是：'])
        prompt = extra.pop('prefix', '') + prompt
        ids = tok(prompt, add_special_tokens=False)['input_ids']
        row = dict(record_id=rid, family=family, term='support', sentence=sentence,
                   prompt=prompt, prompt_token_ids=ids, token_count=len(ids),
                   cand_everyday='支持', cand_gaming='辅助位', **extra)
        observations.append(row)
        return row

    # Endpoints first, then every other combination. Bit order is explicit.
    for number in [0, 15] + list(range(1, 15)):
        flags = [(number >> i) & 1 for i in range(4)]
        mask = ''.join(map(str, flags))
        demos = everyday[:4] + [mixed[i+4] if flags[i] else everyday[i+4] for i in range(4)]
        make('factorial_' + mask, demos, original['sentence'], 'factorial',
             mask=mask, factors=dict(zip(['heal', 'cooldown', 'mana', 'armor'], flags)))
    assert observations[0]['prompt'] == original['prompt']
    assert observations[1]['prompt'] == balanced['prompt']
    assert observations[0]['prompt_token_ids'] == original['prompt_token_ids']
    assert observations[1]['prompt_token_ids'] == balanced['prompt_token_ids']
    for label, source_id in [('daily', 'support__daily_original'), ('explicit_game', 'support__game_s1_everyday')]:
        for kind, demos in [('everyday', everyday), ('balanced', mixed)]:
            make(f'context_{label}_{kind}', demos, saved[source_id]['sentence'], 'context',
                 context=label, examples=kind)
    for i, prefix in enumerate(['\n \n \n', '\n\n \n'], 1):
        row = make(f'length_whitespace_{i}', everyday, original['sentence'], 'length', prefix=prefix,
                   whitespace_prefix=prefix)
        assert row['token_count'] == observations[1]['token_count'] == 179
    for label, order in [('game_first', [4, 5, 6, 7, 0, 1, 2, 3]),
                         ('alternating', [0, 4, 1, 5, 2, 6, 3, 7])]:
        make('order_' + label, [mixed[i] for i in order], original['sentence'], 'order', demo_order=order)
    assert len(observations) == 24

    sites = [dict(block=block, component=c) for block in [26, 27, 28] for c in ['attn', 'mlp']]
    sites.append(dict(block=25, component='resid'))
    patches = []
    for i, site in enumerate(sites):
        for kind in ['forward', 'reverse', 'self', 'random']:
            target = 'factorial_1111' if kind == 'reverse' else 'factorial_0000'
            donor = 'factorial_0000' if kind in ['reverse', 'self'] else 'factorial_1111'
            patches.append(dict(record_id=f"patch_b{site['block']:02d}_{site['component']}_{kind}",
                                family='patch', kind=kind, target_record_id=target,
                                source_record_id=donor, seed=2026101600+i, **site))
    assert len(patches) == 28
    for name, rows in [('observations', observations), ('patches', patches)]:
        (frozen / f'{name}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows))
    design = dict(
        schema='support-mechanism-20261016-v1', frozen_utc=datetime.now(timezone.utc).isoformat(),
        authorization='用户2026-10-16：那应该继续研究才对啊。',
        question='在同一个 support 游戏句中，示例组合如何改变输出？哪些末尾计算的替换会改变译词？',
        model=str(MODEL), scope='单模型、单主术语、人工构造材料；探索性案例，不估计普遍准确率。',
        factors=['heal', 'cooldown', 'mana', 'armor'],
        factor_unit='每个因素同时改变该槽位的英文句、待译词、中文译文及token长度，属于示例整组效应。',
        observation_units=24, patch_units=28, generation_units=52, separate_technical_prefills=1,
        max_new_tokens=8, dtype='bfloat16', device='mps',
        algorithm='manual greedy raw logits; cached decoding; no logits processors; no sampling',
        intervention='一次prefill，仅最后token；block按1起算；attn为输出投影后的更新量，mlp为MLP更新量，resid为整block输出。',
        primary_outcomes=['first generated token', 'first complete line if available', 'raw logit(辅助)-raw logit(支持)'],
        auxiliary_outcomes=['all 16 combination finite differences and exact four-factor Shapley',
                            'actual-final-RMS-scaled component projections, descriptive only'],
        checks=dict(expected_unique_keys=52, self_patch_exact_token_ids_and_margin=True,
                    hooks_prefill_only_exact_calls=1, random_distance_ratio=[0.95, 1.05],
                    direct_manual_firststep_max_candidate_error=0.125,
                    direct_projection_margin_error_max=0.25,
                    residual_sum_relative_l2_max=0.10),
        limitations=['终止行为只观察8 token窗口。', '只测三个后段block与一个残差站点，未穷尽路径。',
                     '单个随机方向只作局部对照，非完整随机基线分布。',
                     '空白长度匹配同时改变格式，属于部分排查。',
                     '逆向替换的作用不等于数学上的必要性。',
                     '直接logit投影是当前轨迹的线性分解，单独不证明因果或语义含义。',
                     '模块替换保留目标上游状态；供体与目标混合可能偏离自然状态。',
                     '历史环境可能不同，历史核对与当前自对照分开报告。'],
        source_sha256={str(SOURCE.relative_to(ROOT)): digest(SOURCE)},
        data_sha256={p.name:digest(p) for p in frozen.glob('*.jsonl')},
        code_sha256={p.name:digest(p) for p in sorted((HERE/'code').glob('*.py'))},
        weight_identity='运行清单记录本地路径、大小和mtime；未验证远端来源真实性。')
    (frozen / 'design.json').write_text(json.dumps(design, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k:design[k] for k in ['observation_units','patch_units','generation_units']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
