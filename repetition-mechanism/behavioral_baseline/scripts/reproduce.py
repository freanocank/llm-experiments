"""Copy the frozen inputs and exact decoder to a NEW folder, then optionally run."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('destination',type=Path)
    ap.add_argument('--run',action='store_true',help='Actually load local models and generate all 24 outputs.')
    args=ap.parse_args()
    dest=args.destination.resolve()
    if dest.exists():
        raise RuntimeError('Use a new destination; existing evidence must not be overwritten.')
    source=ROOT/'experiment'
    dest.mkdir(parents=True)
    for name in ['plan.json','prepare.py','run.py','analyze.py']:
        shutil.copy2(source/name,dest/name)
    shutil.copytree(source/'frozen',dest/'frozen')
    print(json.dumps({'prepared':str(dest),'inference_requested':args.run,'command':[sys.executable,str(dest/'run.py')]},ensure_ascii=False))
    if args.run:
        subprocess.run([sys.executable,str(dest/'run.py')],check=True)
        subprocess.run([sys.executable,str(dest/'analyze.py')],check=True)


if __name__=='__main__':
    main()
