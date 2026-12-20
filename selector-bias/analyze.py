"""Aggregate selection audit functions. Python 3.11+, NumPy 2.x."""
from bisect import bisect_left
from collections import defaultdict
import re

import numpy as np
from snapshot import text_key

SEED = 20261215
REPS = 1000
BINS = (5, 10, 20, 40, 80, 160)
WORDS = ('我觉得', '感觉', '其实', '可能', '但是', '所以', '因为', '如果', '就是', '然后', '好像', '是不是')
NAMES = ('chars', 'sentence', 'short', 'question', 'comma', 'exclaim', 'period',
         'rhetorical_cue', 'contains_wo') + WORDS
END = re.compile(r'[。！？!?…]+|(?<!\d)\.+(?!\d)')
CUE = re.compile(r'难道|难不成|岂不是|何必|怎么可能|哪有|不就[^，。！？!?]{0,20}吗|'
                 r'不是[^，。！？!?]{0,20}吗|还用[^，。！？!?]{0,12}吗|谁会|不然呢')


def features(t):
    n = len(t)
    segments = [len(x.strip()) for x in END.split(t) if x.strip()]
    return (n, sum(segments)/len(segments), n <= 10, bool(re.search('[?？]', t)),
            bool(re.search('[,，]', t)), bool(re.search('[!！]', t)), bool(re.search('[。.]', t)),
            bool(CUE.search(t)), '我' in t, *(w in t for w in WORDS))


def rnd(x):
    return np.round(x, 6).tolist()


def strata(rows, mode):
    groups = defaultdict(list)
    for j, (_, _, channel, thread, q, t, *_) in enumerate(rows):
        length = len(t) if mode == 'exact' else bisect_left(BINS, len(t))
        key = {'quarter': (channel, q), 'band': (channel, q, length),
               'thread': (thread, q, length), 'exact': (channel, q, length)}[mode]
        groups[key].append(j)
    return list(map(np.asarray, groups.values()))


def contrast(x, y, groups, simulate):
    """Direct standardization to retained counts; also report support and nonselected controls."""
    k = int(y.sum())
    obs = x[y].mean(axis=0)
    expected = np.zeros_like(obs)
    selected = np.zeros_like(obs)
    rejected = np.zeros_like(obs)
    supported = 0
    rng = np.random.default_rng(SEED)
    sims = np.zeros((REPS, len(obs))) if simulate else None
    for ix in groups:
        z = y[ix]
        m = int(z.sum())
        if not m:
            continue
        v = x[ix]
        expected += v.mean(axis=0) * m
        if m < len(ix):
            supported += m
            selected += v[z].sum(axis=0)
            rejected += v[~z].mean(axis=0) * m
        if not simulate:
            continue
        if m == len(ix):
            sims += v.sum(axis=0)
        else:
            # Independent simple random samples without replacement inside each stratum.
            take = min(m, len(ix)-m)
            sign = 1 if m == take else -1
            if sign == -1:
                sims += v.sum(axis=0)
            if take == 1:
                sims += sign*v[rng.integers(len(ix), size=REPS)]
            else:
                for b in range(REPS):
                    sims[b] += sign*v[rng.choice(len(ix), take, replace=False)].sum(axis=0)
    out = dict(random_mean=rnd(expected/k), shift=rnd(obs-expected/k), supported=supported)
    if supported:
        out.update(matched_selected=rnd(selected/supported), matched_rejected=rnd(rejected/supported),
                   matched_gap=rnd((selected-rejected)/supported))
    if simulate:
        out['random_95'] = rnd(np.quantile(sims/k, [.025, .975], axis=0))
    return out


def week_check(rows, x, y, groups):
    """Delete one calendar week at a time, re-estimating both stratum weights and means."""
    weeks, labels = np.unique([r[7] for r in rows], return_inverse=True)
    n = len(weeks)
    counts = np.bincount(labels[y], minlength=n)
    if n < 20 or (counts > 0).sum() < 10:
        return None
    removed = np.zeros((n, x.shape[1]))
    np.add.at(removed, labels[y], x[y])
    expected = np.zeros(x.shape[1])
    change = np.zeros_like(removed)
    for ix in groups:
        m = y[ix].sum()
        if not m:
            continue
        w, codes = np.unique(labels[ix], return_inverse=True)
        parts = np.zeros((len(w), x.shape[1]))
        np.add.at(parts, codes, x[ix])
        remaining = len(ix)-np.bincount(codes)
        kept = m-np.bincount(codes[y[ix]], minlength=len(w))
        full = x[ix].mean(axis=0)*m
        expected += full
        change[w] += (parts.sum(axis=0)-parts)*(kept/np.maximum(remaining,1))[:,None]-full
    total = x[y].sum(axis=0)-expected
    loo = (total-removed-change)/(y.sum()-counts)[:,None]
    se = np.std(loo,axis=0)*np.sqrt(n-1)
    shift = total/y.sum()
    return dict(weeks=n, shift_95=rnd(np.stack([shift-1.96*se,shift+1.96*se])),
                leave_one_range=rnd(np.stack([loo.min(axis=0),loo.max(axis=0)])))


def comparison(rows, x, y, full=True):
    k = int(y.sum())
    if min(k, len(y)-k) < 20:
        return dict(n=len(y), selected_n=k)
    out = dict(n=len(y), selected_n=k, selected=rnd(x[y].mean(axis=0)),
               rejected=rnd(x[~y].mean(axis=0)), pool=rnd(x.mean(axis=0)),
               random=contrast(x, y, [np.arange(len(y))], full))
    for mode in (('quarter', 'band', 'exact', 'thread') if full else ('band',)):
        groups = strata(rows, mode)
        out[mode] = contrast(x, y, groups, full and mode=='band')
        if mode=='band' and full:
            out[mode]['week_check'] = week_check(rows, x, y, groups)
    return out


def group(rows):
    x = np.array([features(r[5]) for r in rows], dtype=float)
    flags = {k: np.array([r[6][k] for r in rows]) for k in
             ('pool', 'first', 'sent', 'passed', 'screen', 'cleared', 'keep')}
    stages = {k: dict(n=int(z.sum()), mean=rnd(x[z].mean(axis=0))) for k, z in flags.items() if z.any()}
    out = dict(stages=stages)
    for key, base, target in [('primary','pool','first'), ('review','sent','passed'), ('final','pool','keep')]:
        take = flags[base]
        cohort = [r for r, ok in zip(rows, take) if ok]
        out[key] = comparison(cohort, x[take], flags[target][take])
    # Restrict to unique normalized wording and separately to short, plain messages.
    freq = defaultdict(int)
    for r in rows:
        freq[text_key(r[5])] += 1
    for mode, take in [
        ('unique', np.array([freq[text_key(r[5])]==1 for r in rows])),
        ('strict', np.array([len(r[5])<=120 and not re.search(r"[:：'‘’《》<>\[\]{}|]",r[5]) for r in rows]))]:
        out[mode] = comparison([r for r, ok in zip(rows, take) if ok], x[take], flags['keep'][take], False)
    # Suppress small cells. No thread identifiers or dates.
    out['slices'] = {}
    for mode in ('quarter','length'):
        vals = np.array([r[4] if mode=='quarter' else bisect_left(BINS,len(r[5])) for r in rows])
        cells = []
        for val in sorted(set(vals)):
            z = vals==val
            y = flags['keep'][z]
            if min(y.sum(), (~y).sum()) < 20:
                continue
            a = x[z]
            cells.append(dict(**({} if mode=='quarter' else {'bin': int(val)}),
                              n=len(y), selected_n=int(y.sum()),
                              gap=rnd(a[y].mean(axis=0)-a[~y].mean(axis=0))))
        if mode=='length':
            out['slices'][mode] = cells
        else:
            out['slices'][mode] = dict(n=len(cells), positive=np.sum(
                [np.array(c['gap'])>0 for c in cells],axis=0).tolist() if cells else [])
    return out
