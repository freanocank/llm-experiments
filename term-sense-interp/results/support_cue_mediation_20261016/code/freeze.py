"""Freeze one-shot cue transfer and natural-word trajectory partitions."""
import hashlib
import json
from datetime import datetime,timezone
from pathlib import Path

from transformers import AutoTokenizer

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
MED=ROOT/'results/support_sentence_mediation_20261016'
PATHS=ROOT/'results/support_input_paths_20261016'
FIRST=ROOT/'results/support_mechanism_20261016'


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    frozen=HERE/'frozen'
    frozen.mkdir(exist_ok=False)
    parent=json.loads((MED/'frozen/design.json').read_text())
    assert json.loads((MED/'evidence/independent_verification.json').read_text())['status']=='passed'
    previous=read(MED/'frozen/records.jsonl')
    baselines=[dict(r,family='cue_followup') for r in previous if r['mode']=='baseline']
    template=next(r for r in baselines if r['baseline_key']=='B_blocked')
    tok=AutoTokenizer.from_pretrained(parent['model'],local_files_only=True)
    p=template['prompt']
    offsets=tok(p,add_special_tokens=False,return_offsets_mapping=True)['offset_mapping']
    start=p.index(template['sentence'])
    groups={}
    for word in ['roamed','mid','two','kills']:
        a=start+template['sentence'].index(word)
        b=a+len(word)
        groups[word]=[i for i,(x,y) in enumerate(offsets) if x<b and y>a]
    all_cues=sorted(i for v in groups.values() for i in v)
    assert len(all_cues)==len(set(all_cues))==5 and all_cues==parent['groups']['cues']
    records=list(baselines)
    for block in range(1,29):
        for kind in ['forward','natural_A','matched_A','self','random']:
            records.append(dict(template,record_id=f'cue_span_b{block:02d}_{kind}',mode='span',kind=kind,
                selected_positions=all_cues,block=block,target_baseline='B_blocked',
                source_baseline='A_native' if kind=='natural_A' else 'B_native',
                seed=2026106600+block,capture_suffix=block==28,family='cue_followup'))
    for number in range(1,16):
        mask=''.join(str((number>>i)&1) for i in range(4))
        selected=sorted(i for bit,v in zip(mask,groups.values()) if bit=='1' for i in v)
        for kind in ['rescue_B','natural_A','matched_A','self','random']:
            records.append(dict(template,record_id=f'replay_{mask}_{kind}',mode='replay',kind=kind,
                group_mask=mask,selected_positions=selected,target_baseline='B_blocked',
                source_baseline='B_native' if kind=='rescue_B' else 'A_native',
                seed=2026107600+number*100,capture_suffix=False,family='cue_followup'))
    assert len(records)==len({r['record_id'] for r in records})==219
    (frozen/'records.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    sources=[MED/'frozen/design.json',MED/'runs/qwen7b_base_plain/records.jsonl',MED/'analysis/summary.json',
        MED/'evidence/independent_verification.json',MED/'code/run.py',MED/'code/verify_analyze.py',
        PATHS/'runs/qwen7b_base_plain/records.jsonl',FIRST/'code/run.py',
        FIRST/'runs/qwen7b_base_plain/readout_weights.pt']
    design=dict(schema='support-cue-mediation-20261016-v1',frozen_utc=datetime.now(timezone.utc).isoformat(),
        authorization='用户：继续啊，你有信心查清楚吗',model=parent['model'],device='mps',dtype='bfloat16',
        backend='sdpa',max_new_tokens=8,generation_units=219,units=dict(baselines=4,one_shot_cue=140,natural_word_trajectory=75),
        rationale='191批仅持续恢复语境cue组可恢复辅助，word/other/分隔符单组未恢复。检验一次交换是否足够，并在自然词单位内细分cue组。',
        groups=groups,group_bit_order=list(groups),cue_positions=all_cues,
        intervention=parent['intervention'],random_geometry=parent['random_geometry'],
        checks=dict(expected_unique_keys=219,baseline_exact_prior=True,self_exact_prefix=True,
            random_distance_ratio=[.95,1.05],saved_norm_readout_margin_error=.25,
            last_block_sentence_patch_exact_prefix=True,blocked_A_B_sentence_states_exact=True,
            full_cue_four_deterministic_replays_exact_parent=True,validate_existing_controls_before_resume=True),
        primary_outcomes=parent['primary_outcomes'],
        limitations=parent['limitations']+['词组拆分仍是位置干预，不解释该向量的具体语义特征。',
            '一层放回失败不表示该层没有信息；持续回放的成功也不表示自然路径唯一。'],
        engine_origin='沿用191批已审查引擎；修改单位数，并仅在全S恢复时应用原全S严格身份条件。',
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in sources},
        data_sha256={'records.jsonl':sha(frozen/'records.jsonl')},
        code_sha256={p.name:sha(p) for p in (HERE/'code').glob('*.py')})
    (frozen/'design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(generations=219,groups=groups),ensure_ascii=False))


if __name__=='__main__':
    main()
