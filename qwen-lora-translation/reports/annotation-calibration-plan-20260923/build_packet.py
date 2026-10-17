"""Prepare a discussion/calibration packet only; never edit training data or label it."""
from pathlib import Path
import hashlib
import json
import re

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
REVIEW = ROOT / 'reports/data-work-review-v1-20260923'
MOD = Path('/home/researcher/Library/Application Support/Steam/steamapps/workshop/content/1158310/2887120253')
INPUTS = [REVIEW/'review-decisions.jsonl', REVIEW/'luna-round2/triage.jsonl',
          REVIEW/'luna-round2/current-train-32-audit.jsonl',
          REVIEW/'luna-round2/source-context-checks-v2.jsonl']

def read(p):
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

reviews, triage, audit, contexts = [read(p) for p in INPUTS]
by_id = {r['segment_id']: r for r in reviews}
t_by_id = {r['segment_id']: r for r in triage}
a_by_id = {r['segment_id']: r for r in audit}
c_by_id = {r['segment_id']: r for r in contexts}
chosen = []
used_groups = set()

def add(sid, reason):
    assert sid not in {s for s, _ in chosen}
    chosen.append((sid, reason))
    used_groups.add(t_by_id[sid]['leakage_group_id'])

# Deliberate calibration cases, not a random sample for estimating corpus accuracy.
for sid, reason in [
    ('EK2-4b400e230744f72018da', '旧理由误称中文没有大厅和心跳；其他遗漏另行判断'),
    ('EK2-6fa47baaa442ed251768', '角色口吻与事件按钮的创译边界'),
    ('EK2-005edfc73ab7450b5a3a', '习语与喂鸟场景中的可能双关'),
    ('EK2-f133ac47309bb7f14ca5', '旧模型理由疑似串到其他词条'),
    ('EK2-4266b2f8e36454e99c64', '当前英中与key的版本冲突'),
    ('EK2-a91161df91eec32444b1', '重复字与专名判断需要分开'),
]:
    add(sid, reason)

def fill(count, predicate, reason):
    pool = sorted(triage, key=lambda r: hashlib.sha256(
        ('calibration-proposal-v1|' + r['segment_id']).encode()).hexdigest())
    got = 0
    for r in pool:
        if r['leakage_group_id'] in used_groups or not predicate(r):
            continue
        add(r['segment_id'], reason)
        got += 1
        if got == count:
            break
    assert got == count, (reason, got, count)

fill(4, lambda r: r['in_v2_training'] and r['luna_label'] == 'keep', '原在训keep的抽查')
fill(4, lambda r: not r['in_v2_training'] and r['luna_label'] == 'keep'
     and not r['original_project_target_format_flags'], '保留库keep的抽查')
fill(4, lambda r: a_by_id.get(r['segment_id'], {}).get('audit_disposition') == 'clear_issue',
     '旧模型声称明确有问题的条目')
fill(2, lambda r: not r['in_v2_training'] and r['luna_label'] != 'keep', '保留库其他疑似风险')
assert len(chosen) == 20

excluded_sets = {}
for split in ['valid', 'test', 'challenge', 'train_grpo']:
    p = ROOT / f'data/prepared/ek2-real-v0.1/ids/{split}.jsonl'
    records = read(p)
    assert all('segment_id' in r and 'leakage_group_id' in r for r in records)
    excluded_sets[split] = {'ids': {r['segment_id'] for r in records},
                            'groups': {r['leakage_group_id'] for r in records}, 'file': p}
    assert not ({sid for sid, _ in chosen} & excluded_sets[split]['ids'])
    assert not (used_groups & excluded_sets[split]['groups'])

packets, history = [], []
source_files = {}
for number, (sid, selection_reason) in enumerate(chosen, 1):
    r = by_id[sid]
    p = MOD / r['source_file']
    source_lines = p.read_text(encoding='utf-8-sig').splitlines()
    literal = source_lines[r['source_line'] - 1]
    assert r['key'] in literal, sid
    source_files[str(p)] = sha(p)
    snippets = []
    locations = [(e['file'], e['line'], e['line']) for e in r['source_context_evidence']
                 if e['file'].endswith('.txt')]
    for spec in c_by_id.get(sid, {}).get('evidence', []):
        m = re.fullmatch(r'(.+\.txt):(\d+)(?:-(\d+))?', spec)
        if m:
            locations.append((m[1], int(m[2]), int(m[3] or m[2])))
    for file, start, end in sorted(set(locations)):
        p = MOD / file
        lines = p.read_text(encoding='utf-8-sig').splitlines()
        assert 1 <= start <= end <= len(lines) and end-start < 100
        source_files[str(p)] = sha(p)
        snippets.append({'file': file, 'start_line': start, 'end_line': end,
                         'text': '\n'.join(lines[start-1:end]),
                         'scope': 'existing_reference_span_not_complete_game_context'})
    packet = {'packet_id': f'CAL-{number:02d}', 'segment_id': sid, 'key': r['key'],
              'source': r['source'], 'original_project_target': r['original_target'],
              'source_location': {'file': r['source_file'], 'line': r['source_line'],
                                  'current_literal_line': literal},
              'target_location': {'file': r['target_file'], 'line': r['target_line']},
              'script_evidence': snippets,
              'review_status': 'NOT_STARTED', 'new_decision': None,
              'human_verified': False, 'exported_to_training': False}
    packets.append(packet)
    history.append({'packet_id': packet['packet_id'], 'segment_id': sid,
                    'selection_reason': selection_reason,
                    'old_luna_label': t_by_id[sid]['luna_label'],
                    'old_luna_reasons': t_by_id[sid]['luna_reasons'],
                    'old_second_review': a_by_id.get(sid),
                    'old_context_review': c_by_id.get(sid),
                    'not_a_gold_label': True})

def write_rows(name, records):
    (OUT/name).write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in records))

write_rows('reviewer-inputs.jsonl', packets)
write_rows('selection-and-history.jsonl', history)
case_text = ['# 20条校准候选（尚未重新标注）', '',
             '这是刻意覆盖边界问题的小样本，不用于估计全库标注准确率。历史模型标签未放入 reviewer-inputs.jsonl。', '']
for r, h in zip(packets, history):
    case_text.extend([f"## {r['packet_id']} · {r['key']}", '',
                      '选取目的：'+h['selection_reason'], '',
                      '英文：'+r['source'], '', '项目原译：'+r['original_project_target'], '',
                      f"源位置：{r['source_location']['file']}:{r['source_location']['line']}", '',
                      f"已有脚本证据片段：{len(r['script_evidence'])}；新判断：待标注。", ''])
(OUT/'cases.md').write_text('\n'.join(case_text))
manifest = {'status': 'DISCUSSION_PACKET_PREPARED_NOT_REANNOTATED_NOT_TRAINED',
            'records': len(packets), 'independent_groups': len(used_groups),
            'selection': '6 explicit calibration anchors plus 4 train keep, 4 reserve keep, 4 old clear_issue, 2 reserve flagged; hash ordering, distinct groups',
            'heldout_and_grpo_id_group_overlap': {k: 0 for k in excluded_sets},
            'input_files': [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p)} for p in INPUTS],
            'split_metadata_files': [{'path': str(v['file'].relative_to(ROOT)), 'sha256': sha(v['file'])}
                                     for v in excluded_sets.values()],
            'source_files': source_files,
            'output_files': [{'path': name, 'sha256': sha(OUT/name)} for name in
                             ['reviewer-inputs.jsonl', 'selection-and-history.jsonl', 'cases.md']],
            'limitations': ['Small purposive selection; cannot estimate corpus-wide quality',
                            'Script excerpts may be insufficient; unknown must remain allowed',
                            'No new model annotation, target correction, training export or API call'],
            'builder_sha256': sha(Path(__file__))}
(OUT/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
print(json.dumps({k: manifest[k] for k in ['status', 'records', 'independent_groups',
                  'heldout_and_grpo_id_group_overlap']}, ensure_ascii=False))
