"""Read-only verification of the archived run01, independent of the study code.

python audit.py                 checks manifests, recorded IDs, stops and predictions
python audit.py --tokenizers    additionally re-encodes inputs and decodes outputs

The second mode uses only local model snapshots under LOCAL_MODEL_ROOT (default
~/Models). It loads no model weights. Neither mode regenerates logits. Probes
compare saved first-step statistics, changing both batching and prefix reuse.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Repository, revision, EOS ID and the standalone newline observed in this archive.
MODELS = {
    'qwen': ('Qwen/Qwen2.5-7B', 'd149729398750b98c0af14eb82c78cfe92750796', 151643, 198),
    'yi': ('01-ai/Yi-1.5-9B', '80d5471b1eae28beae33e06eadbd4b48e74d4ce1', 2, 144),
}
ARMS = {'early': 'A1 B1 A2 B2'.split(), 'test': 'G1 E1 G2 E2 G3 E3'.split()}
ALL = ARMS['early'] + ARMS['test']
RUN_FILES = 'settings.json records.jsonl probes.jsonl finished.json'.split()
DESIGN_FILES = ('general.txt tech.txt games.txt examples.txt design.py freeze.py forecast.py '
                'run.py protocol.md disjoint.json packs.json sources.jsonl qwen_inputs.json yi_inputs.json').split()


def check(ok, label):
    if not ok:
        raise ValueError(str(label))


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


def rows(name):
    return [json.loads(line) for line in read(name).splitlines()]


def sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def lock(name, expected):
    data = json.loads(read(name))
    check(set(data['files']) == set(expected), (name, 'manifest membership'))
    for path, h in data['files'].items():
        check(sha(path) == h, (name, path, 'SHA-256 mismatch'))
    return dt.datetime.fromisoformat(data['utc'])


def materials():
    sources = {}
    for family in ('games', 'tech', 'general'):
        lines = read(family + '.txt').splitlines()
        check(len(lines) == 32, family)
        for i, line in enumerate(lines, 1):
            term, *sentences = line.split('|')
            check(len(sentences) == 4 and re.fullmatch('[a-z]+', term), term)
            for j, text in enumerate(sentences, 1):
                key = f'{family[:2]}{i:02}-{j}'
                check(re.findall(r'\b' + term + r'\b', text, re.I) == [term], key)
                sources[key] = dict(id=key, family=family, term=term, source=text)
    words = {s['term'] for s in sources.values()}
    check(len(words) == 96 and len({s['source'] for s in sources.values()}) == 384, 'inventory')
    check(list(sources.values()) == rows('sources.jsonl'), 'source order/content')
    packs = json.loads(read('packs.json'))
    check(set(packs) == set(ALL), 'arms')
    pool = {}
    for line in read('examples.txt').splitlines():
        if line.startswith('['):
            group = line[1:-1]
        else:
            pool[line] = group
    used = set()
    for arm in ALL:
        game_pos = {'B1': [2, 3], 'B2': [4, 5]}.get(arm, list(range(1, 7)) if arm[0] == 'G' else [])
        check(len(packs[arm]) == 6, arm)
        for pos, example in enumerate(packs[arm], 1):
            source, target, answer = example.split('|')
            check(pool[example] == ('game' if pos in game_pos else 'daily'), (arm, pos))
            check(answer and re.search(r'\b' + target + r'\b', source), example)
            check(not words.intersection(re.findall(r'\b[a-z]+\b', source.lower())), example)
            if arm[0] == 'B' and pos not in game_pos:
                check(packs['A' + arm[1]][pos-1] == example, (arm, pos))
            else:
                check(example not in used, ('unexpected reuse', example))
            used.add(example)
    check(len(used) == 52, 'example count')
    return sources, packs


def tokenizer_for(model):
    from transformers import AutoTokenizer
    repo, rev, eos, newline = MODELS[model]
    path = Path(os.getenv('LOCAL_MODEL_ROOT', Path.home() / 'Models'))
    path = path / 'huggingface/hub' / ('models--' + repo.replace('/', '--')) / 'snapshots' / rev
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    check(tok.eos_token_id == eos and tok.decode([newline]) == '\n', (model, 'stop IDs'))
    return tok


def valid_ids(ids):
    return isinstance(ids, list) and bool(ids) and all(type(t) is int and t >= 0 for t in ids)


def verify_inputs(model, sources, packs, tok):
    data = json.loads(read(model + '_inputs.json'))
    check(set(data) == set(ALL), model)
    for left, right in zip(ALL[::2], ALL[1::2]):
        a, b = data[left], data[right]
        check(len(a['prefix']) == len(b['prefix']) and a['items'] == b['items'], (model, left, right))
    lengths = []
    for arm in ALL:
        prefix, items = data[arm]['prefix'], data[arm]['items']
        check(valid_ids(prefix) and list(items) == list(sources), (model, arm))
        head = '把最后给出的那个词翻译成中文，只输出译文，不要解释。\n'
        for line in packs[arm]:
            s, t, w = line.split('|')
            head += f'{s}\n{t}\n翻译成中文是：{w}\n'
        if tok is not None:
            check(tok.encode(head, add_special_tokens=False) == prefix, (model, arm, 'prefix'))
        for key, item in items.items():
            label = (model, arm, key)
            tail, target = item['suffix'], item['target']
            check(valid_ids(tail) and tail == data['A1']['items'][key]['suffix'], label)
            ids = prefix + tail
            lengths.append(len(ids))
            check(valid_ids(target) and len(prefix) <= target[0] <= target[-1] < item['last'] == len(ids)-1, label)
            if tok is not None:
                c = sources[key]
                s, t = c['source'], c['term']
                prompt = head + f'{s}\n{t}\n翻译成中文是：'
                enc = tok(prompt, add_special_tokens=False, return_offsets_mapping=True)
                start = len(head) + re.search(r'\b' + t + r'\b', s).start()
                covered = [i for i, (x,y) in enumerate(enc.offset_mapping) if y > start and x < start + len(t)]
                check(ids == enc.input_ids and target == covered, (label, 'encoding or target positions'))
    return data, dict(prompts=len(lengths), length_range=[min(lengths), max(lengths)],
                     prefix_lengths={k: len(data[k]['prefix']) for k in ALL},
                     target_widths=Counter(len(r['target']) for r in data['A1']['items'].values()))


def verify_stats(r):
    ids, z = r['top'], r['logits']
    label = (r['arm'], r['id'], 'invalid first-step statistics')
    check(valid_ids(ids) and len(ids) == len(set(ids)) == len(z) == 6, label)
    check(all(map(math.isfinite, z)) and z == sorted(z, reverse=True), label)
    p, h = r['p1'], r['h']
    check(0 < p <= 1 and math.isfinite(h) and h >= 0, label)
    # Recover mass and entropy lower bounds from the top probability and six logits.
    ps = [p * math.exp(v - z[0]) for v in z]
    check(sum(ps) <= 1.00001 and -sum(q*math.log(q) for q in ps if q) <= h + 1e-5, label)


def greedy(r):
    # topk can permute ties. argmax selects the lowest ID among all tied maxima.
    z = r['logits']
    check(z[0] > z[-1], (r['arm'], r['id'], 'top six do not resolve argmax'))
    return min(t for t, v in zip(r['top'], z) if v == z[0])


def verify_generation(r, model, tok):
    tokens = r['tokens']
    label = (model, r['arm'], r['id'])
    check(valid_ids(tokens) and len(tokens) <= 12 and tokens[0] == greedy(r), (label, 'greedy first'))
    eos, newline = MODELS[model][2:]
    reason = 'limit'
    for i, t in enumerate(tokens, 1):
        if t == eos:
            reason = 'eos'
        elif ('\n' in tok.decode([t]) if tok is not None else t == newline):
            reason = 'newline'
        if reason != 'limit':
            check(i == len(tokens), (label, 'token after stop'))
            break
    check(reason == r['stop'] and (reason != 'limit' or len(tokens) == 12), (label, 'stop'))
    text = r['output']
    check(text == text.strip() and '\n' not in text, (label, 'line'))
    if tok is not None:
        decoded = tok.decode(tokens[:-1] if reason == 'eos' else tokens, clean_up_tokenization_spaces=False)
        check(decoded.partition('\n')[0].strip() == text, (label, 'decode'))


def gap(r):
    return r['logits'][0] - r['logits'][1]


def forecast(model, key, records):
    rr = [records[k, key] for k in ARMS['early']]
    text, first = rr[0]['output'], rr[0]['tokens'][0]
    gaps = list(map(gap, rr))
    reason = 'eligible'
    if any(r['output'] != text for r in rr):
        reason = 'unstable'
    elif not text:
        reason = 'empty'
    elif any(r['tokens'][0] != first for r in rr):
        reason = 'firstvar'
    elif 0 in gaps:
        reason = 'tie'
    result = dict(model=model, id=key, reason=reason, original=text, first=first)
    if reason == 'eligible':
        seconds = [r['top'][1] for r in rr]
        strict = [r['logits'][1] != r['logits'][2] for r in rr]
        b2 = rr[-1]
        a, b = (gaps[0]+gaps[2])/2, (gaps[1]+gaps[3])/2
        result.update(margin=-(a+b)/2, single=-gaps[3], recent=-b, change=a-b,
                      entropy=sum(r['h'] for r in rr)/4, uncertainty=1-sum(r['p1'] for r in rr)/4,
                      consensus=all(strict) and len(set(seconds)) == 1, second=seconds[3],
                      third=b2['top'][2], clear=strict[3] and b2['logits'][2] > b2['logits'][3],
                      second_unique=strict[3], consecutive=seconds, unique2=strict, early_gaps=gaps)
    return result


def verify_stage(model, stage, inputs, tok, design_time, prediction_time):
    path = f'{model}_{stage}_run01/'
    meta = json.loads(read(path + 'settings.json'))
    done = json.loads(read(path + 'finished.json'))
    keys = ['design_lock.json'] + (['prediction_lock.json'] if stage == 'test' else [])
    check(meta['locks'] == {k: sha(k) for k in keys}, (path, 'locks'))
    check(meta['model'] == list(MODELS[model][:2]) and meta['eos'] == MODELS[model][2], path)
    check(meta['stage'] == stage and meta['seed'] == 121296 and meta['dtype'] == 'bfloat16', path)
    start, end = map(dt.datetime.fromisoformat, [meta['start'], done['end']])
    check(design_time < start < end and done['seconds'] > 0, (path, 'run times'))
    check(end < prediction_time if stage == 'early' else prediction_time < start, (path, 'forecast time'))
    for name, key in [('records', 'sha256'), ('probes', 'probes')]:
        check(sha(path + name + '.jsonl') == done[key], (path, name, 'SHA-256 mismatch'))
    records, probes = rows(path + 'records.jsonl'), rows(path + 'probes.jsonl')
    expected, spot = [], []
    batch = 0
    for arm in ARMS[stage]:
        groups = defaultdict(list)
        for key, item in inputs[arm]['items'].items():
            groups[len(item['suffix'])].append(key)
        for ids in groups.values():
            for i in range(0, len(ids), 48):
                chunk = ids[i:i+48]
                expected.extend((arm, key, batch, len(chunk)) for key in chunk)
                batch += 1
        spot.extend((arm, key) for key in list(inputs[arm]['items'])[::48])
    check(len(records) == done['records'] == len(expected), (path, 'count'))
    check([(r['arm'], r['id'], r['batch'], r['n']) for r in records] == expected, (path, 'batch membership'))
    check([(r['arm'], r['id']) for r in probes] == spot, (path, 'probe membership'))
    for r in records + probes:
        verify_stats(r)
    for r in records:
        verify_generation(r, model, tok)
    return records, probes, dict(start=meta['start'], end=done['end'], batches=batch,
                                 files={name: sha(path + name) for name in RUN_FILES})


def record_counts(rr):
    tied = [r for r in rr if not gap(r)]
    return dict(n=len(rr), top_ties=len(tied), rank2_3_ties=sum(r['logits'][1] == r['logits'][2] for r in rr),
                emitted_differs_from_topk=sum(r['tokens'][0] != r['top'][0] for r in rr),
                stop=Counter(r['stop'] for r in rr), empty=sum(not r['output'] for r in rr))


def probe_summary(pairs):
    errors = [abs(gap(a) - gap(b)) for a,b in pairs]
    unique1 = [(a,b) for a,b in pairs if gap(a) and gap(b)]
    unique2 = [(a,b) for a,b in unique1 if all(r['logits'][1] > r['logits'][2] for r in (a,b))]
    def matches(rows, rank):
        return sum(a['top'][rank] == b['top'][rank] for a,b in rows)
    return dict(n=len(pairs), first_topk_match=matches(pairs, 0), second_topk_match=matches(pairs, 1),
                first_greedy_match=sum(a['tokens'][0] == greedy(b) for a,b in pairs),
                both_unique_first=len(unique1), unique_first_match=matches(unique1, 0),
                both_unique_second=len(unique2), unique_second_match=matches(unique2, 1),
                cached_top_ties=sum(not gap(a) for a,b in pairs), full_top_ties=sum(not gap(b) for a,b in pairs),
                cached_rank2_3_ties=sum(a['logits'][1] == a['logits'][2] for a,b in pairs),
                full_rank2_3_ties=sum(b['logits'][1] == b['logits'][2] for a,b in pairs),
                gap_exact=errors.count(0), gap_abs_mean=statistics.mean(errors),
                gap_abs_median=statistics.median(errors), gap_abs_max=max(errors))


def details(pairs):
    def brief(r):
        return dict(top3=r['top'][:3], logits3=r['logits'][:3], greedy=greedy(r), gap=gap(r))
    for a,b in pairs:
        if (a['top'][:2] != b['top'][:2] or gap(a) != gap(b)
                or any(len(set(r['logits'][:3])) < 3 for r in (a,b))):
            yield dict(arm=a['arm'], id=a['id'], cached=brief(a), full=brief(b),
                       gap_abs=abs(gap(a) - gap(b)))


def main(with_tokenizers):
    design = lock('design_lock.json', DESIGN_FILES)
    expected = ['design_lock.json', 'predictions.jsonl']
    expected += [f'{m}_early_run01/{f}' for m in MODELS for f in RUN_FILES]
    prediction = lock('prediction_lock.json', expected)
    sources, packs = materials()
    report = dict(status='ok', design_utc=design.isoformat(), prediction_utc=prediction.isoformat(),
                  lock_sha256={k: sha(k) for k in ['design_lock.json', 'prediction_lock.json']},
                  sources=len(sources), models={}, tokenizers_checked=with_tokenizers,
                  scope='Saved records only. No inference, external timestamp or prior inventory verification.',
                  probe_definition='Cached batch vs full singleton. Greedy uses smallest tied top ID. '
                                   'Unique second requires strict top three in both passes. '
                                   'Details include any first/second topk discrepancy, gap change or top-three tie.')
    if with_tokenizers:
        sys.dont_write_bytecode = True
        os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
        import tokenizers
        import transformers
        report['versions'] = dict(transformers=transformers.__version__, tokenizers=tokenizers.__version__)
    else:
        report['skipped'] = 'Text re-encoding, offset reconstruction and decoding. Stops use archived standalone newline IDs.'
    forecasts = []
    all_pairs, all_rows = [], []
    for model in MODELS:
        tok = tokenizer_for(model) if with_tokenizers else None
        inputs, stats = verify_inputs(model, sources, packs, tok)
        summary = report['models'][model] = dict(inputs=stats, runs={}, records={}, probes={})
        records, pairs = {}, []
        for stage in ARMS:
            rr, pp, receipt = verify_stage(model, stage, inputs, tok, design, prediction)
            summary['runs'][stage] = receipt
            records.update({(r['arm'], r['id']): r for r in rr})
            pairs.extend((records[p['arm'], p['id']], p) for p in pp)
            if stage == 'early':
                pred = [forecast(model, key, records) for key in sources]
                forecasts.extend(pred)
                summary['reasons'] = Counter(p['reason'] for p in pred)
                eligible = {p['id'] for p in pred if p['reason'] == 'eligible'}
        decoded = {}
        for r in records.values():
            text = decoded.setdefault(tuple(r['tokens']), r['output'])
            check(text == r['output'], (model, r['arm'], r['id'], 'inconsistent sequence text'))
        for key, arms in {**ARMS, **{k: [k] for k in ALL}, 'all': ALL}.items():
            rr = [r for r in records.values() if r['arm'] in arms]
            summary['records'][key] = record_counts(rr)
            summary['records'][key]['eligible_top_ties'] = sum(r['id'] in eligible and gap(r) == 0 for r in rr)
            summary['probes'][key] = probe_summary([(a,b) for a,b in pairs if a['arm'] in arms])
        summary['probe_details'] = list(details(pairs))
        all_pairs.extend(pairs)
        all_rows.extend(records.values())
    check(forecasts == rows('predictions.jsonl'), 'reconstructed forecasts differ')
    report['forecasts_reproduced'] = len(forecasts)
    report['probes'] = probe_summary(all_pairs)
    report['records'] = record_counts(all_rows)
    report['by_stage'] = {
        stage: dict(records=record_counts([r for r in all_rows if r['arm'] in arms]),
                    probes=probe_summary([(a,b) for a,b in all_pairs if a['arm'] in arms]))
        for stage, arms in ARMS.items()
    }
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tokenizers', action='store_true', help='verify encodings and decoded text offline')
    args = parser.parse_args()
    try:
        result = main(args.tokenizers)
    except Exception as error:
        print(json.dumps(dict(status='failed', error=repr(error)), ensure_ascii=False))
        sys.exit(1)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
