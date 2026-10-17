"""Read-only collection of existing evidence. Never imports or invokes a model.

Writes only beneath this new evidence package. Source rows with internal research
fields are projected to an explicit behavioral whitelist, with field omissions
and original row hashes recorded. No credentials or model weights are collected.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil

HERE = Path(__file__).resolve().parents[1]
ABL = HERE.parent
PROJECT = ABL.parent / 'term-sense-interp'
INDEX = []
SENTENCES = {
    'craft': 'She crafted a health potion from three green herbs at camp.',
    'support': 'Their support roamed mid and set up two kills.',
}
BEHAVIOR_FIELDS = {
    'record_id', 'term', 'condition', 'sentence', 'prompt', 'task_prompt',
    'prompt_token_ids', 'prompt_token_sha256', 'trace', 'generated_token_ids',
    'gen', 'gen_first_line', 'stop_reason', 'first_line_complete', 'has_extra_lines',
    'prompt_style', 'sentence_set', 'example_set', 'elapsed_seconds', 'max_new_tokens',
    'variant', 'common_eos_token_ids', 'native_eos_token_ids', 'model_path',
    'original_native_eos_token_ids', 'same_input_tokens_as_instruct_chat',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def copy(source, destination):
    source, destination = Path(source), HERE / destination
    payload = source.read_bytes()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(payload)
    INDEX.append(dict(source_path=str(source), package_path=str(destination.relative_to(HERE)),
                      kind='原文件逐字节副本', source_sha256=sha(payload), package_sha256=sha(payload)))


def selected(source, destination, predicate, *, project=False):
    payload = source.read_bytes()
    selected_rows, records = [], []
    for number, raw in enumerate(payload.splitlines(keepends=True), 1):
        row = json.loads(raw)
        if not predicate(row):
            continue
        omitted = sorted(set(row) - BEHAVIOR_FIELDS) if project else []
        out = {k: v for k, v in row.items() if k in BEHAVIOR_FIELDS} if project else row
        if project:
            assert all(out[k] == row[k] for k in out)
        else:
            assert not row.get('layer_readouts'), 'Do not package internal readout data.'
        selected_rows.append(json.dumps(out, ensure_ascii=False) + '\n' if project else raw.decode())
        records.append(dict(source_line=number, record_id=row.get('record_id'),
                            variant=row.get('variant'), original_line_sha256=sha(raw),
                            original_line_hash_includes_ending=raw.endswith(b'\n'),
                            omitted_fields=omitted))
    target = HERE / destination
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(''.join(selected_rows))
    INDEX.append(dict(source_path=str(source), package_path=destination,
                      kind='行为字段摘录；不是原文件' if project else '原始完整行摘录；不是完整源文件',
                      source_sha256=sha(payload), package_sha256=sha(target.read_bytes()), records=records))


def target_row(row):
    return row.get('term') in SENTENCES and row.get('sentence') == SENTENCES[row['term']]


def log_excerpt(source, destination):
    payload = source.read_bytes()
    selected_lines = [(n, line) for n, line in enumerate(payload.decode().splitlines(keepends=True), 1)
                      if any(t in line for t in ['craft__', 'support__', 'COMPLETE', 'Loading', 'complete'])]
    target = HERE / destination
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(''.join(line for _, line in selected_lines))
    INDEX.append(dict(source_path=str(source), package_path=destination, kind='相关日志行摘录',
                      source_sha256=sha(payload), package_sha256=sha(target.read_bytes()),
                      source_line_numbers=[n for n, _ in selected_lines]))


def main():
    for name in ['plan.json', 'status.json', 'observations.jsonl', 'run.log', 'run.py',
                 'prepare.py', 'analyze.py', 'metrics.json', 'validation.json',
                 'frozen/inputs.jsonl', 'frozen/original_8shot.jsonl']:
        copy(ABL / 'experiment' / name, 'sources/ablation/' + name)
    longdir = PROJECT / 'results/article_longgen_20260918'
    for name in ['plan.json', 'status.json', 'run.log', 'observations.jsonl', 'code/run_longgen.py']:
        copy(longdir / name, 'sources/longgen/' + name)
    fact = PROJECT / 'results/article_factorial_20260918'
    for name in ['plan.json', 'status.json', 'code/run_base_chat.py', 'code/analyze_factorial.py']:
        copy(fact / name, 'sources/factorial/' + name)
    selected(fact / 'base_chat_observations.jsonl', 'sources/factorial/selected_observations.jsonl', target_row)
    log_excerpt(fact / 'run.log', 'sources/factorial/run.selected.log')
    selected(fact / 'short_comparison.jsonl', 'sources/factorial/selected_32token_views.jsonl',
             lambda r: r['record_id'] in {f'{t}__game_s0_{e}' for t in SENTENCES for e in ['everyday', 'balanced']})
    rep = PROJECT / 'results/replication_20260918'
    for variant in ['qwen7b_base_plain', 'qwen7b_instruct_plain', 'qwen7b_instruct_chat']:
        base = rep / 'runs' / variant
        dest = 'sources/replication/' + variant + '/'
        selected(base / 'observations.jsonl', dest + 'selected_behavior.jsonl', target_row, project=True)
        for name in ['observations.run.json', 'observations.status.json', 'observations.launch.json']:
            copy(base / name, dest + name)
        log_excerpt(base / 'observations.log', dest + 'observations.selected.log')
    for name in ['run.py', 'prepare.py', 'run_series.py']:
        copy(rep / 'code' / name, 'sources/decoder/replication/' + name)
    for name in ['_readout.py', '_run_guard.py', '_lens.py']:
        copy(PROJECT / 'scripts' / name, 'sources/decoder/helpers/' + name)
    pilot = PROJECT / 'results/four_questions_20260918'
    selected(pilot / 'observations.jsonl', 'sources/pilot/selected_behavior.jsonl', target_row, project=True)
    for name in ['observations.run.json', 'observations.status.json', 'code/run.py']:
        copy(pilot / name, 'sources/pilot/' + name)
    log_excerpt(pilot / 'observations.log', 'sources/pilot/observations.selected.log')
    pos = PROJECT / 'results/position_controls_20260918'
    selected(pos / 'runs/qwen7b_base_plain/observations.jsonl', 'sources/repeated_baselines/selected_behavior.jsonl', target_row, project=True)
    for name in ['observations.run.json', 'observations.status.json', 'observations.launch.json']:
        copy(pos / 'runs/qwen7b_base_plain' / name, 'sources/repeated_baselines/' + name)
    log_excerpt(pos / 'runs/qwen7b_base_plain/observations.log', 'sources/repeated_baselines/observations.selected.log')
    copy(pos / 'code/run.py', 'sources/repeated_baselines/code/run.py')

    plan = json.loads((ABL / 'experiment/plan.json').read_text())
    for family, model in plan['models'].items():
        modeldir = Path(model['model_path'])
        expected = model['source_model_identity']['model_config_tokenizer_sha256']
        for name in ['config.json', 'generation_config.json', 'tokenizer_config.json']:
            assert sha((modeldir / name).read_bytes()) == expected[name]
            copy(modeldir / name, f'sources/model_configs/{family}/{name}')
        # Both families have byte-identical tokenizer.json; one shared copy suffices.
        assert sha((modeldir / 'tokenizer.json').read_bytes()) == expected['tokenizer.json']
    copy(Path(plan['models']['base']['model_path']) / 'tokenizer.json', 'sources/tokenizer/tokenizer.json')
    save(HERE / 'source_index.json', INDEX)
    print(json.dumps({'collected_files': len(INDEX), 'destination': str(HERE)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
