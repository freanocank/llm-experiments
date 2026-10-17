#!/usr/bin/env python3
"""Freeze a small experimental shared glossary from SFT-train evidence only."""
import json
from pathlib import Path
import re
import shutil
from sft_support import read_jsonl, sha, write_json

ROOT = Path(__file__).resolve().parents[1]
SPECS = [
    ('Tamriel', r'Tamriel', ['泰姆瑞尔']),
    ('Khajiit', r'Khajiit', ['卡吉特']),
    ('Ayleid / Ayleids', r'Ayleids?', ['亚历德']),
    ('Skyrim', r'Skyrim', ['天际']),
    ('Black Marsh', r'Black Marsh', ['黑沼泽']),
    ('Ice Wraith / Ice Wraiths', r'Ice Wraiths?', ['冰怨灵']),
    ('Cyrodiil', r'Cyrodiil', ['赛洛迪尔']),
    ('Valenwood', r'Valenwood', ['瓦伦伍德']),
    ('Morrowind', r'Morrowind', ['晨风']),
    ('Oblivion', r'Oblivion', ['湮灭', '湮灭位面']),
    ('Nord / Nords', r'Nords?', ['诺德', '诺德人']),
    ('Hammerfell', r'Hammerfell', ['落锤']),
    ('Alessian Rebellion', r'Alessian Rebellion', ['阿莱西亚起义', '阿莱西亚叛乱']),
    ('Bosmer', r'Bosmer', ['波斯莫', '波兹莫']),
    ('Dunmer', r'Dunmer', ['丹莫']),
    ('Altmer', r'Altmer', ['傲特莫']),
    ("M'aiq", r"M'aiq", ['麦奎']),
]


def main():
    source = ROOT/'data/prepared/ek2-real-v0.1/canonical/train_sft.jsonl'
    output = ROOT/'resources/shared-project-assets-20260922'
    if output.exists():
        raise ValueError('Shared assets are versioned; do not overwrite a package')
    rows = read_jsonl(source)
    if len(rows) != 1006 or any(r['split'] != 'train_sft' or r['synthetic'] for r in rows):
        raise ValueError('Only the frozen real SFT training split may supply assets')
    terms = []
    for label, expression, variants in SPECS:
        hits = [r for r in rows if re.search(r'\b(?:'+expression+r')\b', r['source'], re.I)]
        supporting = [r for r in hits if any(t in r['target'] for t in variants)]
        if len(supporting) < 2:
            raise ValueError('Insufficient observed bilingual support: '+label)
        terms.append({'source':label, 'source_regex':expression, 'observed_target_variants':variants,
            'status':'EXPERIMENTAL_CANDIDATE_NOT_OFFICIAL_APPROVAL',
            'source_matching_rows':len(hits), 'variant_containing_rows':len(supporting),
            'evidence_segment_ids':[r['segment_id'] for r in supporting],
            'rows_without_listed_surface_form':[r['segment_id'] for r in hits if r not in supporting],
            'scope':'Use only when the source denotes this project entity or concept; preserve grammatical context',
            'count_interpretation':'Surface co-occurrence evidence, not terminology accuracy or a human audit'})
    evidence_ids = ['EK2-41cffa57720c9e1c30d9','EK2-d9656a52fd9da965f9c4','EK2-1c3ba37e98134e762565','EK2-e66e3a064f510f50ec0f']
    by_id = {r['segment_id']:r for r in rows}
    if any(i not in by_id for i in evidence_ids):
        raise ValueError('Style example is outside SFT train')
    brief = '项目是《上古之王2》（Elder Kings 2），背景为上古卷轴世界，文本用于角色、事件、历史设定及玩法说明。'
    style = [
        '叙事与事件文本保持原文的人称、情绪和行动先后；人物以自己的名字自称时，保留这种口吻。',
        '设定与机制说明采用自然、清楚的中文；按原文保留条件、因果、数字和专名。',
        '下列项目用语按上下文使用；斜线列出的中文是语料中出现的可用变体。工程占位符、引用和标签仍遵守基本翻译指令。',
    ]
    prompt = '\n'.join(['本次实验共享项目资料：', brief, *style, '项目用语：',
        *[t['source']+' = '+' / '.join(t['observed_target_variants']) for t in terms]])
    output.mkdir()
    write_json(output/'glossary.local.json', terms)
    write_json(output/'evidence.local.json', {'source':str(source.relative_to(ROOT)),
        'style_examples':[{k:by_id[i][k] for k in ('segment_id','source','target','module')} for i in evidence_ids],
        'style_rules':style, 'note':'These are conservative experimental instructions, not a mined or project-approved full style guide. No examples are included in the model prompt.',
        'excluded_candidates':{'Hist':'Standalone deity/tree name versus month compounds needs separate treatment',
            'Necromancy':'Observed surface forms vary, including paraphrases; do not force one translation',
            'Magicka':'Arts of magic and resource sense need separate contextual treatment'}})
    (output/'prompt_suffix.txt').write_text(prompt+'\n')
    shutil.copyfile(Path(__file__),output/Path(__file__).name)
    write_json(output/'manifest.json', {'version':'2026-09-22-v1', 'status':'FROZEN_EXPERIMENTAL_SHARED_ASSET',
        'source_split':'train_sft', 'source_rows':1006, 'source_sha256':sha(source),
        'terms':len(terms), 'style_rules':len(style), 'few_shot_examples_in_prompt':0,
        'validation_or_test_answers_used':False, 'project_glossary_approval':'NOT_CLAIMED',
        'all_systems_same_content_order_and_full_length':True, 'retrieval':'none; identical full suffix for every source',
        'rendering':'Append two newlines plus prompt_suffix.txt to the frozen condition-0 system instruction; leave the user message unchanged',
        'condition0_and_training_prompts_unchanged':True,
        'files':[{'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'terms':len(terms),'source_rows':1006,'few_shot_examples':0,'output':str(output)},ensure_ascii=False))


if __name__ == '__main__':
    main()
