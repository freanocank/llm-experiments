#!/usr/bin/env python3
"""Snapshot the continuous 1.0-to-1.5 epoch trajectory, with inherited history."""
import argparse
import json
from pathlib import Path
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sft_support import sha, utc, write_json


def complete_lines(path):
    raw = path.read_bytes()
    return raw[:raw.rfind(b'\n') + 1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run = args.run.resolve()
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    config = json.loads((run / 'inputs/config.json').read_text())
    root = Path(__file__).resolve().parents[1]
    parent = root / config['parent_run']
    previous_training = complete_lines(parent / 'logs/train_steps.jsonl')
    new_training = complete_lines(run / 'logs/train_steps.jsonl')
    training = previous_training + new_training
    (output / 'inherited_train_steps.jsonl').write_bytes(previous_training)
    (output / 'new_train_steps.jsonl').write_bytes(new_training)
    events = complete_lines(run / 'logs/events.jsonl')
    rows = [json.loads(line) for line in training.splitlines()]
    if not rows or [r['step'] for r in rows] != list(range(1, len(rows) + 1)):
        raise ValueError('Training rows must be complete and contiguous')
    for r in rows:
        if r['supervised_tokens'] <= 0 or not all(np.isfinite(r[k]) for k in
                ['loss', 'seconds', 'gradient_norm_before_clip', 'peak_metal_gb', 'active_metal_gb']):
            raise ValueError('Invalid training observation')
    observed = [json.loads(line) for line in events.splitlines()]
    available = {int(p.stem.rsplit('_',1)[1]):p for folder in [parent/'outputs', run/'outputs'] for p in folder.glob('valid_step_*.json')}
    steps = sorted(step for step in available if step <= len(rows))
    validations = []
    expected_ids = None
    for step in steps:
        file = available[step]
        raw = file.read_bytes()
        value = json.loads(raw)
        ids = [r['segment_id'] for r in value['rows']]
        if len(ids) != 200 or len(set(ids)) != 200 or (expected_ids is not None and ids != expected_ids):
            raise ValueError('Validation coverage changed')
        expected_ids = ids
        denominator = sum(r['target_tokens'] for r in value['rows'])
        recomputed = sum(r['loss'] * r['target_tokens'] for r in value['rows']) / denominator
        if abs(recomputed - value['loss']) > 1e-10:
            raise ValueError('Validation token weighting differs')
        (output / file.name).write_bytes(raw)
        validations.append({'step': step, 'loss': value['loss'], 'records': 200,
                            'target_tokens': denominator})
    (output / 'train_steps_snapshot.jsonl').write_bytes(training)
    (output / 'events_snapshot.jsonl').write_bytes(events)
    shutil.copyfile(run / 'inputs/config.json', output / 'run_config.json')
    config = json.loads((output / 'run_config.json').read_text())
    run_status = json.loads((run / 'run-manifest.json').read_text())['status']
    target_steps = config['initial_step'] + config['additional_steps']
    complete = run_status == 'complete' and len(rows) == target_steps
    windows = []
    for start in range(0, len(rows), 100):
        part = rows[start:start + 100]
        tokens = sum(r['supervised_tokens'] for r in part)
        windows.append({'first_step': part[0]['step'], 'last_step': part[-1]['step'],
                        'steps': len(part), 'supervised_tokens': tokens,
                        'loss': sum(r['loss'] * r['supervised_tokens'] for r in part) / tokens})
    write_json(output / 'plot_data.json', {'windows': windows, 'validation': validations})
    blue, gold = '#246A9C', '#CA8A2D'
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(3, 2, figsize=(13, 10))
    panels = axes.ravel()
    x = np.arange(1, len(rows) + 1)
    panels[0].plot([w['last_step'] for w in windows], [w['loss'] for w in windows], color=blue)
    panels[0].set(title='Training loss (100-step token-weighted windows)', ylabel='Cross-entropy', ylim=(0, None))
    panels[1].plot([v['step'] for v in validations], [v['loss'] for v in validations], color=blue, marker='o')
    panels[1].set(title='Validation loss (all 200 records; focused y-axis)', ylabel='Token-weighted cross-entropy')
    latest = validations[-1]
    panels[1].annotate(f"{latest['loss']:.5f}", (latest['step'], latest['loss']),
                       xytext=(-8, 10), textcoords='offset points', ha='right')
    panels[2].plot(x, [r['gradient_norm_before_clip'] for r in rows], color=blue, linewidth=.7, alpha=.6)
    panels[2].axhline(1, color='#535D66', linestyle='--', label='Clip threshold = 1')
    panels[2].set(title='Gradient before clipping', ylabel='L2 norm', ylim=(0, None))
    panels[2].legend(frameon=False, fontsize=8)
    seconds = np.array([r['seconds'] for r in rows])
    panels[3].plot(x, seconds, color=blue, linewidth=.7, alpha=.25, label='Per update')
    smooth = [seconds[max(0, i - 99):i + 1].mean() for i in range(len(rows))]
    panels[3].plot(x, smooth, color=blue, label='Trailing 100-step mean')
    panels[3].set(title='Recorded update time (inherited prefix + resumed updates)', ylabel='Seconds', ylim=(0, None))
    panels[3].legend(frameon=False, fontsize=8)
    panels[4].plot(x, [r['active_metal_gb'] for r in rows], color=blue, label='Active allocation')
    panels[4].plot(x, [r['peak_metal_gb'] for r in rows], color=gold, linestyle='--', label='Process peak')
    panels[4].set(title='SFT process memory', ylabel='GB (decimal)', ylim=(0, None))
    panels[4].legend(frameon=False, fontsize=8)
    tokens = np.cumsum([r['supervised_tokens'] for r in rows])
    panels[5].plot(x, tokens, color=blue)
    panels[5].set(title='Cumulative supervised target tokens', ylabel='Tokens', ylim=(0, None))
    for ax in panels:
        ax.axvline(6928, color='#737373', linestyle=':', linewidth=.8)
        ax.set_xlabel('Optimizer step')
        ax.set_xlim(0, len(rows) * 1.025)
        ax.grid(axis='y', alpha=.18)
    fig.suptitle(f"v2 rank16 SFT: 1.0 to 1.5 epochs — {len(rows)}/{target_steps} steps", fontsize=16, y=.98)
    stamp = utc()
    scope_note = ('Complete training snapshot; translation quality is reported separately. Loss alone does not establish superiority to DeepSeek.'
                  if complete else
                  'Partial training snapshot; no translation-quality scores for this arm yet. Loss does not establish superiority to DeepSeek.')
    fig.text(.06, .015, scope_note + '\n'
             f'{stamp} | Learning rate {config["learning_rate"]:g}; batch 1. Dotted line: step6928 continuation; earlier observations inherited.\nProcess memory resets at continuation; excludes other processes. Final window can be partial.',
             fontsize=9, color='#535D66')
    fig.tight_layout(rect=(.02, .06, .99, .955), h_pad=2, w_pad=3)
    fig.savefig(output / 'training-progress.png', dpi=170)
    fig.savefig(output / 'training-progress.svg')
    plt.close(fig)
    shutil.copyfile(__file__, output / Path(__file__).name)
    write_json(output / 'manifest.json', {'utc': stamp,
        'scope': ('COMPLETE_TRAINING_SNAPSHOT_NOT_TRANSLATION_QUALITY' if complete else
                  'PARTIAL_TRAINING_SNAPSHOT_NOT_COMPLETION_OR_TRANSLATION_QUALITY'),
        'run': str(run), 'parent_run':str(parent), 'parent_manifest_sha256':sha(parent/'run-manifest.json'),
        'steps': len(rows), 'new_steps': len(new_training.splitlines()), 'supervised_tokens': int(tokens[-1]),
        'last_validation': latest, 'files': [{'path': f.name, 'sha256': sha(f)}
        for f in sorted(output.iterdir()) if f.is_file()]})
    print(json.dumps({'output': str(output), 'steps': len(rows), 'last_validation': latest}))


if __name__ == '__main__':
    main()
