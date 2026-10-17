#!/usr/bin/env python3
"""Bounded, read-only macOS sampling while two experiment jobs overlap."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import plistlib
import re
import subprocess
import time


def command(args):
    return subprocess.run(args, capture_output=True, check=True).stdout


def snapshot(root):
    gpu = plistlib.loads(command(['ioreg', '-a', '-r', '-c', 'IOAccelerator']))
    pressure = command(['memory_pressure', '-Q']).decode()
    swap = command(['sysctl', 'vm.swapusage']).decode().strip()
    steps = {}
    for arm in ('rank16', 'lr5e6'):
        run = root/'runs'/f'2026-09-22_sft_{arm}_01'
        lines = (run/'logs/train_steps.jsonl').read_text().splitlines()
        last = json.loads(lines[-1])
        steps[arm] = {k: last[k] for k in ('step', 'peak_metal_gb', 'active_metal_gb')}
    return {'utc': datetime.now(timezone.utc).isoformat(), 'monotonic_seconds': time.monotonic(),
            'system_available_percent': int(re.search(r'free percentage: (\d+)%', pressure).group(1)),
            'swap': swap, 'swap_used_mib': float(re.search(r'used = ([\d.]+)M', swap).group(1)),
            'gpu': [{k: d.get('PerformanceStatistics', {}).get(k) for k in
                     ('Device Utilization %', 'Renderer Utilization %', 'Tiler Utilization %',
                      'Alloc system memory', 'In use system memory')} for d in gpu],
            'training': steps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    rows = []
    for i in range(12):
        rows.append(snapshot(root))
        if i != 11:
            time.sleep(5)
    summary = {'samples': rows, 'scope': 'Global device counters include all applications; no per-process attribution or energy measurement',
               'mean_gpu_utilization_percent': sum(r['gpu'][0]['Device Utilization %'] for r in rows)/len(rows),
               'min_system_available_percent': min(r['system_available_percent'] for r in rows),
               'swap_growth_mib': rows[-1]['swap_used_mib']-rows[0]['swap_used_mib']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'samples'}))


if __name__ == '__main__':
    main()
