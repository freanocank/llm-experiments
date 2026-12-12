"""Read-only Study 05 archive check and cross-run comparison. Python 3.11+."""
import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path
from collections import Counter
from urllib.parse import unquote

R = Path(__file__).resolve().parents[1]
REPO = R.parents[2]
TRAJECTORIES = ('base', 'routes', 'patch_routes', 'advice_routes', 'repeat_routes', 'handoff_routes')
IDS = {f'w{i:02d}' for i in range(32)}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def snapshot(directory):
    output = directory / 'outputs'
    data = lambda name: read(output / (name + '.json'))
    routes = {}
    for filename in TRAJECTORIES:
        with (output / (filename + '.jsonl')).open() as f:
            for line in f:
                item = json.loads(line)
                key = item['id'], item['arm']
                assert key not in routes and key[0] in IDS, key
                ep = item['episode']
                assert key[0] == ep['id'] and len(ep['steps']) == len(item['actions']) <= 8
                routes[key] = (ep['seed'], item['actions'], ep['status'], [s['position'] for s in ep['steps']])
    stats = data('statistics')
    cue = data('cuepatch_summary')
    return dict(routes=routes, tests=stats['tests'], totals=data('cases')['totals'],
                handoff=data('handoff_summary'), triggers=stats['at_trigger'], differences=stats['differences'],
                cue=cue['statistics'], detection=data('detect_summary')['stats'], wording=data('detect_bridge')['arms'],
                downstream=data('downstream'), calibration=data('calibrate')['methods'],
                probe=data('probe_summary')['decoders'], orders=data('enum')['models'])


def verify_archive(draft=False):
    m = read(R / 'run-manifest.json')
    assert m['run_id'] == R.name
    if not draft:
        assert m['status'] == 'complete' and m['validation_status'] == 'passed'
        entries = m['inputs'] + m['outputs']
        actual = set()
        for record in entries:
            path = (REPO / record['path']).resolve()
            assert path.is_relative_to(REPO) and path not in actual, path
            assert path.stat().st_size == record['bytes'] and digest(path) == record['sha256'], path
            actual.add(path)
        expected = {p for p in R.rglob('*') if p.is_file() and not p.name.startswith('.')
                    and p.name != 'run-manifest.json' and '__pycache__' not in p.parts}
        assert {p for p in actual if p.is_relative_to(R)} == expected, expected - actual
        assert len(actual - expected) == 22
        print('PASS file inventory and SHA-256', len(actual))
    for mode in ('verify', 'full'):
        assert (R / 'logs' / (mode+'.log')).read_text().strip().endswith('PASS '+mode)
    for md in R.rglob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)', md.read_text()):
            if '://' in target or target.startswith('#'):
                continue
            path = (md.parent / unquote(target.split('#')[0])).resolve()
            assert path.is_relative_to(REPO) and path.exists(), (md, target)
    out = R / 'outputs'
    stats = read(out / 'statistics.json')
    for name, count in [('intervene', 324), ('cuepatch_vectors', 243)]:
        with zipfile.ZipFile(out / (name+'.npz')) as z:
            assert len(set(z.namelist())) == count and z.testzip() is None
    assert (out / 'patch_queries.jsonl').stat().st_size == 0
    assert stats['meta']['patches'] == 216 and read(out / 'cuepatch_summary.json')['recomputations'] == 270
    state = snapshot(R)
    routes = state['routes']
    reports = state['totals'] | state['handoff']
    assert len(reports) == 15 and set(routes) == {(i, a) for i in IDS for a in reports}
    assert sum(len(x[1]) for x in routes.values()) == 3329
    paper = (R / 'paper.md').read_text()
    assert paper.count('<!-- page -->') == 11
    assert (out / 'paper.pdf').read_bytes()[:5] == b'%PDF-'
    headings = {'base':'标志为问号', 'true':'一次真实标志', 'false':'一次错误标志',
                'wall':'每步只允许已知可走格', 'fresh':'模型排序，未访优先并回溯',
                'fixed':'固定北东南西，未访优先并回溯', 'bfs':'坐标贪心 / 可见最短路，各自'}
    for arm, row in reports.items():
        hits = [i for i in sorted(IDS) if routes[i,arm][2] == 'goal']
        assert row['success'] == len(hits) and row['attempts'] == sum(len(routes[i,arm][1]) for i in IDS)
        if arm in stats['arms']:
            assert all(stats['arms'][arm][k] == v for k,v in row.items())
        if arm in headings:
            vals = [headings[arm],row['success'],row['attempts'],row['bumps'],row['repeats'],
                    '—' if arm in ('fixed','bfs') else row['overrides']]
            assert '| ' + ' | '.join(map(str, vals)) + ' |' in paper, arm
        if arm in state['handoff']:
            assert hits == row['ids'] == ['w00','w08','w16','w24']
    assert all(routes[i,'true'] == routes[i,'false'] == routes[i,'patch'] for i in IDS)
    assert [state['tests']['H'+str(i)]['holm'] for i in range(1,5)] == [1,1,1,.125]
    assert [reports[a]['success'] for a in ('base','valid','repeat','fresh')] == [4,5,6,10]
    assert state['downstream']['groups']['must_return'] == ['w04','w12','w20','w28']
    assert [state['downstream']['new'][a] for a in ('valid','inverted','repair','corrupt')] == [26,0,10,6]
    assert state['cue']['inverted_valid_24']['positive'] == state['cue']['valid_inverted_24']['negative'] == 26
    paths = [json.loads(x) for x in (out/'ceiling_paths.jsonl').read_text().splitlines()]
    assert len(paths) == len({(x['id'], x['arm']) for x in paths}) == 189
    assert set(Counter(x['arm'] for x in paths).values()) == {27}
    wins = Counter(x['arm'] for x in paths if x['status']=='goal')
    assert [wins[x] for x in ('before','after','replace_only')] == [26,22,1]
    print('PASS links, paper tables, 32 starts, 480 trajectories, 3329 keys, 189 suffixes, 567 saved vectors')
    return state


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Python assertions must be enabled')
    p = argparse.ArgumentParser()
    p.add_argument('--draft',action='store_true',help='check before inventory is sealed')
    p.add_argument('--compare',type=Path,help='compare a fresh sibling with this study')
    opts = p.parse_args()
    source = verify_archive(opts.draft)
    if opts.compare:
        other = opts.compare.resolve()
        assert other != R and other.parent == R.parent
        assert read(other / 'run-manifest.json')['status'] == 'complete'
        replica = snapshot(other)
        changed = sorted(k for k in source if source[k] != replica[k])
        for key in sorted(source['routes'].keys() | replica['routes'].keys()):
            if source['routes'].get(key) != replica['routes'].get(key):
                print('route changed', key, source['routes'].get(key), replica['routes'].get(key))
        if changed:
            raise SystemExit('Mismatch in '+', '.join(changed))
        print('PASS matched outcomes and decision statistics for', other.name)
