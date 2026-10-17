"""Natural-background cue exchange with four fixed random directions per layer."""
import hashlib
import json
from datetime import datetime,timezone
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
MED=ROOT/'results/support_sentence_mediation_20261016'
CUE=ROOT/'results/support_cue_mediation_20261016'
PATHS=ROOT/'results/support_input_paths_20261016'
FIRST=ROOT/'results/support_mechanism_20261016'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def main():
    frozen=HERE/'frozen'
    frozen.mkdir(exist_ok=False)
    parent=json.loads((CUE/'frozen/design.json').read_text())
    assert json.loads((CUE/'evidence/independent_verification.json').read_text())['status']=='passed'
    previous=read(MED/'frozen/records.jsonl')
    baselines=[dict(r,family='natural_cue') for r in previous if r['mode']=='baseline']
    a=next(r for r in baselines if r['baseline_key']=='A_native')
    b=next(r for r in baselines if r['baseline_key']=='B_native')
    selected=sorted(i for word in ['roamed','mid','kills'] for i in parent['groups'][word])
    assert selected==[161,162,163,168]
    records=list(baselines)
    for block in range(1,29):
        for kind in ['forward','reverse','self']:
            template=a if kind=='forward' else b
            records.append(dict(template,record_id=f'natural_b{block:02d}_{kind}',mode='span',kind=kind,
                selected_positions=selected,block=block,target_baseline='A_native' if kind=='forward' else 'B_native',
                source_baseline='B_native' if kind=='forward' else 'A_native',
                seed=2026108600+block,capture_suffix=block==28,family='natural_cue'))
        for number in range(4):
            records.append(dict(b,record_id=f'natural_b{block:02d}_random{number}',mode='span',kind='random',
                random_index=number,selected_positions=selected,block=block,target_baseline='B_native',
                source_baseline='A_native',seed=2026109600+number*1000+block,
                capture_suffix=block==28,family='natural_cue'))
    assert len(records)==len({r['record_id'] for r in records})==200
    (frozen/'records.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    sources=[CUE/'frozen/design.json',CUE/'analysis/summary.json',CUE/'evidence/independent_verification.json',
        MED/'code/run.py',MED/'code/verify_analyze.py',MED/'runs/qwen7b_base_plain/records.jsonl',
        PATHS/'runs/qwen7b_base_plain/records.jsonl',FIRST/'code/run.py',
        FIRST/'runs/qwen7b_base_plain/readout_weights.pt']
    design=dict(schema='support-natural-cue-20261016-v1',frozen_utc=datetime.now(timezone.utc).isoformat(),
        authorization='用户：继续啊，你有信心查清楚吗',model=parent['model'],device='mps',dtype='bfloat16',backend='sdpa',
        max_new_tokens=8,generation_units=200,units=dict(baselines=4,forward=28,reverse=28,self=28,random=112),
        selected_positions=selected,selected_words=['roamed','mid','kills'],
        rationale='持续回放该词组位置可恢复屏蔽后的辅助，但单层cue恢复失败。检验自然输入中的局部反向作用，以区分屏蔽背景的恢复与自然计算中的影响。',
        intervention='保持自然输入的显式neutral因果mask，仅在一个block输出处交换四个位置的状态。',
        random_geometry='随机对照作用于自然B，Frobenius距离匹配同层A供体的四位置改动，四个固定独立seed。',
        checks=dict(expected_unique_keys=200,baseline_exact_prior=True,self_exact_prefix=True,
            random_distance_ratio=[.95,1.05],saved_norm_readout_margin_error=.25,
            last_block_sentence_patch_exact_prefix=True,blocked_A_B_sentence_states_exact=True,
            validate_existing_controls_before_resume=True),
        primary_outcomes=['first token','logit(辅助)-logit(支持)及相对自然B的变化'],
        limitations=['站点与词组依据前批结果选择，探索性而非独立样本确认。','自然B的优势仅+.375，须同时看分数与随机方向。',
            '四次随机只是小型方向对照，不是扰动总体的概率估计。','只交换完整位置状态，不拆分具体语义特征。',
            'Frobenius匹配只控制四位置整体距离，未逐token匹配。','双向影响的接收背景不同，不要求对称。'],
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in sources},
        data_sha256={'records.jsonl':sha(frozen/'records.jsonl')},
        code_sha256={p.name:sha(p) for p in (HERE/'code').glob('*.py')})
    (frozen/'design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(generations=200,selected_positions=selected),ensure_ascii=False))


if __name__=='__main__':
    main()
