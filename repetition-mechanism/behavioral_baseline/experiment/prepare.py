"""Freeze a nested 0/1/8 demonstration ablation before inference."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
from transformers import AutoTokenizer

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def main():
    if (OUT / 'plan.json').exists():
        raise RuntimeError('Frozen plan exists; do not overwrite it.')
    source = ROOT / 'results/article_factorial_20260918/long_examples.jsonl'
    old_plan_path = ROOT / 'results/article_longgen_20260918/plan.json'
    old_plan = json.loads(old_plan_path.read_text())
    baseline = [json.loads(x) for x in source.read_text().splitlines()]
    assert len(baseline) == 8
    frozen = OUT / 'frozen'
    frozen.mkdir(exist_ok=True)
    shutil.copy2(source, frozen / 'original_8shot.jsonl')
    model_info = {family: old_plan['variants'][f'qwen7b_{family}_plain']
                  for family in ['base', 'instruct']}
    toks = {}
    for family, info in model_info.items():
        path = Path(info['model_path'])
        identity = info['source_model_identity']
        for name, digest in identity['model_config_tokenizer_sha256'].items():
            assert sha(path / name) == digest, (family, name)
        for name, (resolved, size, modified) in identity['weight_file_stats'].items():
            f = path / name
            assert [str(f.resolve()), f.stat().st_size, f.stat().st_mtime_ns] == [resolved, size, modified], name
        toks[family] = AutoTokenizer.from_pretrained(path, local_files_only=True)
    records = []
    for old in baseline:
        family = 'instruct' if 'instruct' in old['variant'] else 'base'
        style = old['prompt_style']
        assert style in ['plain', 'chat']
        tok = toks[family]
        task = old['task_prompt']
        lines = task.splitlines()
        assert len(lines) == 28, len(lines)
        assert lines[0] == '把最后给出的那个词翻译成中文，只输出译文，不要解释。'
        assert lines[-6:-3] == ['We watched the sunset from the roof.', 'sunset', '翻译成中文是：日落']
        assert lines[-2] == old['term']
        assert lines[-1] == '翻译成中文是：'
        assert old['prompt'].count(task) == 1
        assert tok(old['prompt'], add_special_tokens=False)['input_ids'] == old['prompt_token_ids']
        for shots in [8, 0, 1]:
            examples = lines[1:-3] if shots == 8 else (lines[-6:-3] if shots == 1 else [])
            reduced = '\n'.join([lines[0]] + examples + lines[-3:])
            prompt = old['prompt'].replace(task, reduced)
            if style == 'chat':
                rendered = toks['instruct'].apply_chat_template(
                    [{'role': 'user', 'content': reduced}], tokenize=False, add_generation_prompt=True)
                assert prompt == rendered, 'Chat wrapper changed.'
            else:
                assert prompt == reduced
            ids = tok(prompt, add_special_tokens=False)['input_ids']
            records.append(dict(record_id=f"{old['variant']}__{old['term']}__shots{shots}",
                original_record_id=old['record_id'], variant=old['variant'], family=family,
                prompt_style=style, term=old['term'], sentence=old['sentence'], shots=shots,
                example_terms=lines[2:-3:3] if shots == 8 else (['sunset'] if shots == 1 else []),
                task_prompt=reduced, prompt=prompt, prompt_token_ids=ids,
                prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest()))
    assert len({r['record_id'] for r in records}) == 24
    for term in ['craft', 'support']:
        for style in ['plain', 'chat']:
            for shots in [0, 1, 8]:
                pair = [r for r in records if (r['term'], r['prompt_style'], r['shots']) == (term, style, shots)]
                assert len(pair) == 2 and pair[0]['prompt_token_ids'] == pair[1]['prompt_token_ids']
    input_path = frozen / 'inputs.jsonl'
    input_path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records))
    plan = dict(created_utc=datetime.now(timezone.utc).isoformat(), expected=24,
        research_question='Does removing completed demonstration groups change continuation, repeated loops and stopping in the two original translation cases?',
        counts=[0, 1, 8], terms=['craft', 'support'], models=model_info,
        source_files={str(source): sha(source), str(old_plan_path): sha(old_plan_path)},
        frozen_sha256={p.name: sha(p) for p in frozen.iterdir() if p.is_file()},
        code_sha256={name: sha(OUT / name) for name in ['prepare.py', 'run.py']},
        settings=dict(max_new_tokens=1024, decoding='manual greedy raw logits with KV cache',
            dtype='bfloat16', device='mps', num_threads=4, common_eos_token_ids=[151643, 151645],
            do_sample=False, repetition_penalty=None, stop_on_newline=False, add_special_tokens=False,
            no_internal_hooks=True, no_activation_capture=True),
        loop_rule=dict(kind='exact contiguous token block', min_period=8, max_period=256,
            min_repeats=3, min_span_tokens=48,
            definition='At least 3 complete adjacent copies of an identical 8-256 token block, spanning at least 48 generated tokens. Excludes terminal EOS. Report longest matching span and earliest qualifying onset. Separately inspect all complete outputs.'),
        analysis_limits=['Two terms, not 24 independent terminology samples.',
            'Removing groups also changes content, length and absolute positions; this is a nested prompt ablation, not a pure count mechanism isolation.',
            'Single example fixed to sunset; no claim across all possible single examples.',
            'Reaching 1024 tokens is right-censoring, not evidence of infinite repetition.',
            'Extra lines, exact repetition, semantic appropriateness and natural stopping are separate outcomes.',
            'No layer readouts, activation replacement or mechanistic interpretation in this task.'])
    write_json(OUT / 'plan.json', plan)
    print(json.dumps(dict(preflight='passed', records=len(records), plan_sha256=sha(OUT / 'plan.json')), ensure_ascii=False))


if __name__ == '__main__':
    main()
