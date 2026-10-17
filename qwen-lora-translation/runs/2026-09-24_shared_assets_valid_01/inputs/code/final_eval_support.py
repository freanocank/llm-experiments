"""Small, model-free helpers for the frozen final translation evaluation."""
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import re

from sft_support import read_jsonl, sha, write_json

ROOT = Path(__file__).resolve().parents[1]


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def event(run, phase, **values):
    row = {'utc': timestamp(), 'phase': phase, **values}
    with (run/'logs/final_events.jsonl').open('a') as stream:
        stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False)+'\n')
    print(json.dumps(row, ensure_ascii=False, allow_nan=False), flush=True)


def verify_file_list(base, items):
    for item in items:
        path = base/item['path']
        if path.stat().st_size != item['bytes'] or sha(path) != item['sha256']:
            raise ValueError('Recorded file changed: '+str(path))


def frozen(run):
    snapshot = json.loads((run/'inputs/freeze.json').read_text())
    verify_file_list(ROOT, snapshot['source_files'])
    verify_file_list(run, snapshot['prepared_files'])
    return snapshot


def file_item(path, base):
    return {'path': path.relative_to(base).as_posix(), 'bytes': path.stat().st_size,
            'sha256': sha(path)}


def check_result_ids(rows, prompts, cell):
    expected = [(r['segment_id'], r['group_id'], r['split']) for r in prompts
                if r['condition'] == int(cell[1])]
    actual = [(r['segment_id'], r['group_id'], r['split']) for r in rows]
    if actual != expected or any(r['cell'] != cell for r in rows):
        raise ValueError('Incomplete, duplicated or reordered output: '+cell)


def source_words(text):
    return len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", text))


def sample_ids(rows, count, rng):
    """Proportional allocation, with deterministic ties and no output access."""
    strata = defaultdict(list)
    for row in rows:
        words = source_words(row['source'])
        bucket = 'short' if words <= 20 else 'medium' if words <= 60 else 'long'
        strata[(row['module'], bucket)].append(row['segment_id'])
    exact = {k: count*len(v)/len(rows) for k, v in strata.items()}
    quota = {k: int(value) for k, value in exact.items()}
    remainder = count-sum(quota.values())
    for key in sorted(strata, key=lambda k: (-(exact[k]-quota[k]), k))[:remainder]:
        quota[key] += 1
    ids = [identity for key in sorted(strata)
           for identity in rng.sample(sorted(strata[key]), quota[key])]
    if len(ids) != count or len(set(ids)) != count:
        raise ValueError('Review sampling count mismatch')
    return ids


def make_prompts(rows, base_prompt, shared_prompt, tokenizer):
    """Source-only chat messages; references are neither accepted nor read."""
    prompts = []
    for index, row in enumerate(rows):
        messages = row['messages']
        if ([m['role'] for m in messages] != ['system', 'user']
                or messages[0]['content'] != base_prompt['system']):
            raise ValueError('Source-side message schema changed')
        for condition in (0, 1):
            altered = [dict(m) for m in messages]
            if condition:
                altered[0]['content'] = shared_prompt['system']
            if altered[1] != messages[1]:
                raise ValueError('Source-side user context changed')
            tokens = tokenizer.apply_chat_template(altered, tokenize=True,
                return_dict=False, add_generation_prompt=True,
                **base_prompt['chat_template_kwargs'])
            if len(tokens)+512 > 4096:
                raise ValueError('Prompt would exceed the frozen local token budget')
            prompts.append({'index': index+1, 'condition': condition,
                'segment_id': row['segment_id'], 'group_id': row['leakage_group_id'],
                'split': row['split'], 'source': row['source'], 'module': row['module'],
                'source_words': source_words(row['source']), 'context': row['context'],
                'messages': altered, 'tokens': tokens})
    return prompts


def write_jsonl(path, rows):
    with path.open('x') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False)+'\n')


def review_assignment(rows, sizes):
    rng = random.Random(42)
    selected = {split: sample_ids([r for r in rows if r['split'] == split], size, rng)
                for split, size in sizes.items()}
    assignments = []
    for split, identities in selected.items():
        for identity in identities:
            for condition in (0, 1):
                arms = list('ABCDEF')
                rng.shuffle(arms)
                assignments.append({'split': split, 'segment_id': identity,
                    'condition': condition,
                    'candidate_to_cell': {str(i+1): arm+str(condition)
                                          for i, arm in enumerate(arms)}})
    return {'selection': selected, 'assignments': assignments,
            'seed': 42, 'made_before_any_generation': True}
