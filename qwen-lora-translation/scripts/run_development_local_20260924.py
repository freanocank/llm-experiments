#!/usr/bin/env python3
"""Reuse the native generation path with a strict development-only guard."""
import argparse
import json
from pathlib import Path
from final_eval_support import frozen, read_jsonl
from run_final_local import run_local

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--arm', choices=list('ABCDF'), required=True)
    args = parser.parse_args()
    run = args.run_dir.resolve()
    frozen(run)
    protocol = json.loads((run/'inputs/final_protocol.json').read_text())
    prompts = read_jsonl(run/'inputs/prompts.local.jsonl')
    assert protocol['splits'] == {'valid': 200} and len(prompts) == 400
    assert {p['split'] for p in prompts} == {'valid'}
    run_local(run, args.arm)
