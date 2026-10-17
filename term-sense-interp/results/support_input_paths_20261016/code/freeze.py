"""Freeze positional attention-edge cuts and natural semantic controls."""
import hashlib
import json
from datetime import datetime,timezone
from pathlib import Path

from transformers import AutoTokenizer

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'results/support_mechanism_20261016'
JOINT=ROOT/'results/support_mechanism_joint_20261016'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def main():
    frozen=HERE/'frozen'
    frozen.mkdir(exist_ok=False)
    previous=json.loads((FIRST/'frozen/design.json').read_text())
    tok=AutoTokenizer.from_pretrained(previous['model'],local_files_only=True)
    saved={r['record_id']:r for r in read(FIRST/'frozen/observations.jsonl')}
    sources=[('A','factorial_0000'),('B','factorial_1100'),('C','factorial_1111'),
             ('D','context_daily_everyday'),('E','context_daily_balanced')]
    prompts={}
    def regions(prompt):
        lines=prompt.splitlines(keepends=True)
        assert len(lines)==28
        offsets=tok(prompt,add_special_tokens=False,return_offsets_mapping=True)['offset_mapping']
        def boundary(line):
            char=sum(len(x) for x in lines[:line])
            assert not any(a<char<b for a,b in offsets),('cross-boundary token',line)
            return next((i for i,(a,b) in enumerate(offsets) if b>char),len(offsets))
        demo,sentence,term,answer=map(boundary,[1,25,26,27])
        return dict(instruction=list(range(demo)),demos=list(range(demo,sentence)),
            sentence=list(range(sentence,term)),term_answer=list(range(term,len(offsets))),
            target=list(range(sentence,len(offsets))),last=[len(offsets)-1],
            slots={str(i+1):list(range(boundary(1+3*i),boundary(4+3*i))) for i in range(8)},
            boundaries=dict(demo=demo,sentence=sentence,term=term,answer=answer))
    for label,source_id in sources:
        source=saved[source_id]
        prompts[label]=dict(source,label=label,source_record_id=source_id,regions=regions(source['prompt']))
    for a,b,start in [('A','B','sentence'),('A','D','term'),('C','E','term')]:
        x,y=prompts[a],prompts[b]
        index=x['regions']['boundaries'][start]
        assert index==y['regions']['boundaries'][start]
        assert x['prompt_token_ids'][index:]==y['prompt_token_ids'][index:]
        assert len(x['prompt_token_ids'])==len(y['prompt_token_ids'])
    records=[]
    def path(label,name,query='target',keys='demos',layers=None,mode='mask',**extra):
        source=prompts[label]
        region=source['regions']
        if keys.startswith('slots:'):
            keys_list=[i for s in keys.split(':')[1].split(',') for i in region['slots'][s]]
        else:
            keys_list=region[keys]
        rows=dict(source,record_id=f'{label}__{name}',family='path',condition=name,mode=mode,
            query_positions=region[query],key_positions=keys_list,
            masked_layers=list(range(1,29)) if layers is None else layers,**extra)
        if mode in ['native','neutral']:
            rows['masked_layers']=[]
        records.append(rows)
    for label,_ in sources:
        path(label,'native',mode='native')
    for label,_ in sources:
        path(label,'neutral',mode='neutral')
    for label,_ in sources:
        path(label,'demos_to_target',save_full_region=label in ['A','B'])
        path(label,'demos_to_sentence',query='sentence')
        path(label,'demos_to_term_answer',query='term_answer')
        path(label,'demos_to_last',query='last')
        path(label,'first4_to_target',keys='slots:1,2,3,4')
        path(label,'last4_to_target',keys='slots:5,6,7,8')
        for slot in [5,6,7,8]:
            path(label,f'slot{slot}_to_target',keys=f'slots:{slot}')
        path(label,'sentence_to_term_answer',query='term_answer',keys='sentence',
             save_full_region=label in ['A','C','D','E'])
    for label in ['A','B']:
        for end in range(1,28):
            path(label,f'prefix_{end:02d}',layers=list(range(1,end+1)),sweep='prefix',boundary=end)
        for start in range(2,29):
            path(label,f'suffix_{start:02d}',layers=list(range(start,29)),sweep='suffix',boundary=start)
    assert len(records)==173
    native=saved['factorial_0000']
    mixed=saved['factorial_1111']
    lines=native['prompt'].splitlines()
    ordinary=[lines[1+3*i:4+3*i] for i in range(8)]
    games=[mixed['prompt'].splitlines()[1+3*i:4+3*i] for i in range(8)]
    behavior=[]
    def add(rid,demos,sentence=native['sentence'],domain=None,collapse=None,**extra):
        header=lines[0]+('\n文本领域：'+domain+'。' if domain else '')
        chunks=[' '.join(d) if i==collapse else '\n'.join(d) for i,d in enumerate(demos)]
        prompt='\n'.join([header]+chunks+[sentence,'support','翻译成中文是：'])
        ids=tok(prompt,add_special_tokens=False)['input_ids']
        row=dict(record_id='behavior__'+rid,family='behavior',mode='native',condition=rid,
            sentence=sentence,prompt=prompt,prompt_token_ids=ids,token_count=len(ids),
            cand_everyday='支持',cand_gaming='辅助位',domain_label=domain,**extra)
        records.append(row)
        behavior.append(row)
        return row
    for kind,sentence in [('combat','Heavy armor reduced the incoming damage.'),
                          ('museum',"The museum displayed the knight's armor.")]:
        for translation in ['护甲','铠甲']:
            demos=[list(x) for x in ordinary]
            demos[7]=[sentence,'armor','翻译成中文是：'+translation]
            add(f'armor_{kind}_{translation}',demos,group='armor_2x2',armor_context=kind,armor_translation=translation)
    ordinary_game='The game has full support for keyboard and mouse.'
    for name,sentence in [('main',native['sentence']),('daily',saved['context_daily_everyday']['sentence']),
                          ('game_ordinary',ordinary_game)]:
        for domain in ['电子游戏','日常生活']:
            add(f'domain_{name}_{domain}',ordinary,sentence,domain=domain,group='domain',target_context=name)
    add('format_daily_collapsed',ordinary,collapse=5,group='format')
    cooldown=[list(x) for x in ordinary]
    cooldown[5]=games[5]
    add('format_cooldown_collapsed',cooldown,collapse=5,group='format')
    cooldown_row=add('format_cooldown_original',cooldown,group='format')
    expanded=[list(x) for x in ordinary]
    expanded[5][0]='The library closes at exactly six on weekdays.'
    equal=add('length_natural_exactly',expanded,group='length')
    assert equal['token_count']==cooldown_row['token_count']==178
    player=add('target_player',ordinary,'Their support player roamed mid and set up two kills.',group='role')
    quickly=add('target_quickly',ordinary,'Their support quickly roamed mid and set up two kills.',group='role')
    assert player['token_count']==quickly['token_count']==178
    heal=[list(x) for x in ordinary]
    heal[4]=games[4]
    add('heal_original',heal,group='heal_form')
    healing=[list(x) for x in ordinary]
    healing[4]=["Healing restored the injured warrior's health.",'healing','翻译成中文是：治疗']
    add('healing_noun',healing,group='heal_form')
    add('no_examples_main',[],group='no_examples')
    add('no_examples_daily',[],saved['context_daily_everyday']['sentence'],group='no_examples')
    new_sentences=[
        ('game_scout','The support scouted the enemy jungle before the first objective spawned.','role'),
        ('game_level','Our support reached level six just before the team fight began.','role'),
        ('game_draft','Their support picked a ranged champion during the draft.','role'),
        ('daily_proposal','The proposal received support from every department.','abstract'),
        ('daily_shelf','The shelf needs extra support to hold the books.','physical'),
        ('game_ordinary',ordinary_game,'functional')]
    historic=read(ROOT/'results/replication_20260918/runs/qwen7b_base_plain/observations.jsonl')
    old_sentences={r['sentence'] for r in historic}
    for name,sentence,sense in new_sentences:
        assert sentence not in old_sentences,('previously observed sentence',sentence)
        for condition,demos in [('everyday',ordinary),('balanced',games)]:
            add(f'new_{name}_{condition}',demos,sentence,group='new_sentence',
                sentence_id=name,example_condition=condition,expected_sense=sense)
    assert len(behavior)==32 and len(records)==205
    # Freeze cross-sentence path checks before seeing any new model output.
    for index,row in enumerate([r for r in behavior if r.get('group')=='new_sentence' and
                               r['sentence_id'] in ['game_scout','game_level','daily_proposal','game_ordinary']],1):
        label=f'F{index}'
        prompts[label]=dict(row,label=label,source_record_id=row['record_id'],
                           native_baseline_id=row['record_id'],regions=regions(row['prompt']))
        before=len(records)
        path(label,'neutral',mode='neutral')
        path(label,'demos_to_target')
        path(label,'demos_to_sentence',query='sentence')
        path(label,'demos_to_term_answer',query='term_answer')
        path(label,'sentence_to_term_answer',query='term_answer',keys='sentence')
        for record in records[before:]:
            record['family']='confirmation_path'
    assert len(records)==245 and len({r['record_id'] for r in records})==245
    (frozen/'records.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    design=dict(schema='support-input-paths-20261016-v1',frozen_utc=datetime.now(timezone.utc).isoformat(),
        authorization='用户：继续啊，你有信心查清楚吗',model=previous['model'],dtype='bfloat16',device='mps',
        backend='sdpa',mask_dtype='bool: True is allowed',max_new_tokens=8,generation_units=245,
        units=dict(native_path_baselines=5,explicit_neutral=5,primary_cuts=55,layer_sweeps=108,
                   natural_behavior=32,new_sentence_path_checks=40),
        primary_outcomes=['first selected token','raw logit(辅助)-raw logit(支持)'],
        intervention='所有mask条件均显式构造完整下三角；仅prefill阶段切指定query×key边；28层均走同一显式mask接口。之后正常缓存生成。',
        strict_identities=[dict(left='A__demos_to_target',right='B__demos_to_target',region='target'),
                           dict(left='A__sentence_to_term_answer',right='D__sentence_to_term_answer',region='term_answer'),
                           dict(left='C__sentence_to_term_answer',right='E__sentence_to_term_answer',region='term_answer')],
        checks=dict(expected_unique_keys=245,neutral_same_first_token=True,neutral_candidate_max_abs_error=.25,
                    neutral_margin_max_abs_error=.25,
                    saved_final_norm_readout_margin_max_abs_error=.25,
                    strict_identity_all_selected_region_states_and_first_logits=True,
                    hooks_only_prefill_once_per_layer=True,no_future_edges=True),
        semantic_judgment='新增六句只看实际首词的义项；支持/辅助差值不判物理支撑义质量。另做条件隐藏Agent初评，非独立人工。',
        limitations=['按既有结果设计的探索性后续。','局部demo切边仍可经其他demo位置转发，非删去全部该组信息。',
                     '阻断并重新归一化attention会改变可读信息的分配，非自然输入。',
                     '只研究首token的信息路径，后续生成恢复正常，可再次读取缓存。',
                     '显式mask可能改变SDPA/GQA内核路径，必须先过neutral核对。',
                     'layer sweep显示阻断敏感范围，非证明唯一读取层或语义知识储存位置。',
                     '自然输入对照同时有词元与词形变化，等长条件单列，其余明确记录。',
                     'heal与healing对照同时改变例句与词形，不是纯词性因果实验。'],
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [FIRST/'code/run.py',
            FIRST/'frozen/observations.jsonl',FIRST/'runs/qwen7b_base_plain/records.jsonl',
            FIRST/'runs/qwen7b_base_plain/readout_weights.pt',
            ROOT/'results/replication_20260918/runs/qwen7b_base_plain/observations.jsonl',JOINT/'analysis/summary.json']},
        data_sha256={'records.jsonl':sha(frozen/'records.jsonl')},
        code_sha256={p.name:sha(p) for p in (HERE/'code').glob('*.py')})
    (frozen/'design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(generations=245,units=design['units']),ensure_ascii=False))


if __name__=='__main__':
    main()
