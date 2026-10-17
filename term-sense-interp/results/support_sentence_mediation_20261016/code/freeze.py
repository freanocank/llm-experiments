"""Freeze sentence-state mediation after validated edge-cut evidence."""
import hashlib
import json
from datetime import datetime,timezone
from pathlib import Path

from transformers import AutoTokenizer

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
PATHS=ROOT/'results/support_input_paths_20261016'
FIRST=ROOT/'results/support_mechanism_20261016'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def main():
    frozen=HERE/'frozen'
    frozen.mkdir(exist_ok=True)
    assert not any(frozen.iterdir()),'Refuse to overwrite a nonempty frozen directory'
    prior=json.loads((PATHS/'frozen/design.json').read_text())
    verified=json.loads((PATHS/'evidence/independent_verification.json').read_text())
    assert verified['status']=='passed'
    saved={r['record_id']:r for r in read(PATHS/'frozen/records.jsonl')}
    a,b=saved['A__neutral'],saved['B__neutral']
    assert all(a['regions'][k]==b['regions'][k] for k in
               ['sentence','term_answer','target','demos','instruction','boundaries'])
    assert len(a['prompt_token_ids'])==len(b['prompt_token_ids'])==177
    assert a['prompt_token_ids'][a['regions']['boundaries']['sentence']:]==b['prompt_token_ids'][b['regions']['boundaries']['sentence']:]
    tok=AutoTokenizer.from_pretrained(prior['model'],local_files_only=True)
    offsets=tok(a['prompt'],add_special_tokens=False,return_offsets_mapping=True)['offset_mapping']
    sentence_positions=a['regions']['sentence']
    char_start=a['prompt'].index(a['sentence'])
    def word_positions(text):
        start=char_start+a['sentence'].index(text)
        end=start+len(text)
        return [i for i,(x,y) in enumerate(offsets) if x<end and y>start]
    word=word_positions('support')
    cues=sorted(set(word_positions('roamed mid')+word_positions('two kills')))
    separator=[sentence_positions[-1]]
    assert tok.decode([a['prompt_token_ids'][separator[0]]])=='.\n'
    assert not(set(word)&set(cues) or set(word)&set(separator) or set(cues)&set(separator))
    other=sorted(set(sentence_positions)-set(word)-set(cues)-set(separator))
    groups=dict(support=word,cues=cues,other=other,separator=separator)
    records=[]
    def make(rid,label,blocked,**extra):
        source=a if label=='A' else b
        records.append(dict(source,record_id=rid,family='mediation',label=label,
            sentence_blocked=blocked,mode=extra.pop('mode','baseline'),
            sentence_positions=sentence_positions,term_answer_positions=a['regions']['term_answer'],
            demo_positions=a['regions']['demos'],**extra))
    for label in ['A','B']:
        for blocked in [False,True]:
            key=f"{label}_{'blocked' if blocked else 'native'}"
            make('baseline_'+key,label,blocked,baseline_key=key,
                 prior_record_id=f"{label}__{'demos_to_sentence' if blocked else 'neutral'}",capture_suffix=True)
    for block in range(1,29):
        for kind in ['forward','reverse','self','random']:
            label='B' if kind=='reverse' else 'A'
            make(f'span_b{block:02d}_{kind}',label,False,mode='span',kind=kind,
                 block=block,selected_positions=sentence_positions,seed=2026104600+block,
                 target_baseline=label+'_native',source_baseline='A_native' if kind=='reverse' else 'B_native',
                 capture_suffix=block==28)
    for number in range(1,16):
        mask=''.join(str((number>>i)&1) for i in range(4))
        selected=sorted(i for bit,positions in zip(mask,groups.values()) if bit=='1' for i in positions)
        for kind in ['rescue_B','natural_A','matched_A','self','random']:
            make(f'replay_{mask}_{kind}','B',True,mode='replay',kind=kind,group_mask=mask,
                selected_positions=selected,seed=2026105600+number*100,
                target_baseline='B_blocked',source_baseline='B_native' if kind=='rescue_B' else 'A_native',
                capture_suffix=mask=='1111' and kind=='rescue_B')
    assert len(records)==191 and len({r['record_id'] for r in records})==191
    (frozen/'records.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    sources=[PATHS/'frozen/design.json',PATHS/'runs/qwen7b_base_plain/records.jsonl',
             PATHS/'analysis/summary.json',PATHS/'evidence/independent_verification.json',
             FIRST/'code/run.py',FIRST/'runs/qwen7b_base_plain/readout_weights.pt']
    design=dict(schema='support-sentence-mediation-20261016-v1',frozen_utc=datetime.now(timezone.utc).isoformat(),
        authorization='用户：继续啊，你有信心查清楚吗',model=prior['model'],device='mps',dtype='bfloat16',
        backend='sdpa',max_new_tokens=8,generation_units=191,units=dict(baselines=4,span_patches=112,trajectory_replays=75),
        question='示例引起的句子区域状态差异能否传到回答区？哪组句子位置的干预可恢复被阻断后的首词？',
        rationale='245批通过：B示例→句子阻断把辅助+.375改为支持−6；严格等长对齐及三项28层身份检查通过。',
        groups=groups,group_bit_order=list(groups),
        intervention='每层显式因果mask；仅prefill。span在一个block输出处交换完整句子区域。replay在28个block输出处钳制所选位置。',
        controls='单层交换含正/逆/恒等/Frobenius随机。轨迹重放含B自然恢复、A自然对照、按B实际距离缩放的A方向、动态恒等与随机。',
        random_geometry='每个干预站点按选中位置×隐藏维度矩阵的整体Frobenius距离匹配；不是逐token范数匹配。零半径恒等。',
        checks=dict(expected_unique_keys=191,baseline_exact_prior=True,self_exact_prefix=True,
                    random_distance_ratio=[.95,1.05],saved_norm_readout_margin_error=.25,
                    last_block_sentence_patch_exact_prefix=True,
                    blocked_A_B_sentence_states_exact=True,
                    full_B_replay_exact_native_suffix_and_prefix=True,
                    validate_existing_controls_before_resume=True),
        primary_outcomes=['first selected token','logit(辅助)-logit(支持)'],
        limitations=['根据245批结果选择的探索性中介检验。','人工钳制的混合轨迹，不保证等同自然信息路径。',
                     '局部位置重放可经其他句子位置转发，不证明自然载体唯一。',
                     '随机匹配矩阵整体距离，不控制各token的距离分配。','A自然对照与B恢复的幅度可能不同，matched_A单独报告。',
                     '集合内的恢复不等于普遍必要性，也不是完整语义电路。','只在prefill介入，普通组后续生成恢复正常。'],
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in sources},
        data_sha256={'records.jsonl':sha(frozen/'records.jsonl')},
        code_sha256={p.name:sha(p) for p in (HERE/'code').glob('*.py')})
    (frozen/'design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(generations=191,groups=groups),ensure_ascii=False))


if __name__=='__main__':
    main()
