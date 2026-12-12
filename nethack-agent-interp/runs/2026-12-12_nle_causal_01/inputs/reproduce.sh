#!/usr/bin/env bash
# Run from this batch directory. Default mode is model-free, on the archived files.
set -euo pipefail
cd "$(dirname "$0")/.."
HERE="$(pwd)"
MLX_PYTHON="${MLX_PYTHON:-$HOME/venvs/mlx-vlm/bin/python}"
TORCH_PYTHON="${TORCH_PYTHON:-$HERE/../../../term-sense-interp/.venv/bin/python}"
export NLE_PYTHON="${NLE_PYTHON:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
case "${1:-verify}" in
  new)
    [[ "${2:-}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_causal_[a-zA-Z0-9_-]+$ ]] || exit 2
    dest="../$2"
    mkdir "$dest"
    mkdir "$dest/outputs" "$dest/logs"
    cp -R inputs "$dest/"
    python3 -B - "$dest" <<'PY'
from datetime import datetime,timezone
from pathlib import Path
import sys,json,subprocess
p=Path(sys.argv[1])
m=json.loads(Path('run-manifest.json').read_text())
m.update(run_id=p.name,created_utc=datetime.now(timezone.utc).isoformat(),
    status='planned',validation_status='not_run',inputs=[],outputs=[],
    baseline_run_id=m['run_id'],notes=['New reproduction. Re-check software versions and seal separately.'],
    code=dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),dirty=True))
for k in ['completed_utc','started_utc','ended_utc','commands']:m.pop(k,None)
m.update(environment={},model={},generation={},command='bash inputs/reproduce.sh new '+p.name)
(p/'README.md').write_text('# '+p.name+'\n\n[English](README.md) | [中文](README_ZH.md)\n\nReproduction in progress. See run-manifest.json.\n')
(p/'README_ZH.md').write_text('# '+p.name+'\n\n[English](README.md) | [中文](README_ZH.md)\n\n复现实验，进度见 run-manifest.json。\n')
(p/'run-manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2))
PY
    cd "$dest"
    "$NLE_PYTHON" -B inputs/nle_lab.py generate
    "$MLX_PYTHON" -B inputs/policy.py smoke
    "$MLX_PYTHON" -B inputs/policy.py dev
    python3 -B inputs/lock.py
    "$MLX_PYTHON" -B inputs/policy.py policy | tee logs/policy.log
    "$MLX_PYTHON" -B inputs/patch.py | tee logs/patch.log
    "$TORCH_PYTHON" -B inputs/replica.py | tee logs/replica.log
    "$MLX_PYTHON" -B inputs/policy.py free | tee logs/free.log
    "$MLX_PYTHON" -B inputs/routes.py | tee logs/routes.log
    python3 -B inputs/adjacent.py freeze
    "$NLE_PYTHON" -B inputs/adjacent.py generate
    "$MLX_PYTHON" -B inputs/adjacent.py run | tee logs/adjacent.log
    python3 -B inputs/analyze.py --write
    python3 -B inputs/sensitivity.py --write
    mode=full ;;
  verify|full) mode="${1:-verify}" ;;
  *) exit 2 ;;
esac
python3 -B inputs/lock.py
python3 -B inputs/verify_patch.py
python3 -B inputs/verify_replica.py
python3 -B inputs/adjacent.py verify
python3 -B inputs/analyze.py
python3 -B inputs/sensitivity.py
python3 -B inputs/audit.py
if [[ "$mode" == full ]]; then
    "$NLE_PYTHON" -B inputs/nle_lab.py verify
    "$NLE_PYTHON" -B inputs/adjacent.py recheck
    "$MLX_PYTHON" -B inputs/audit.py --tokenizer
    "$MLX_PYTHON" -B inputs/verify_routes.py --tokenizer
    "$TORCH_PYTHON" -B inputs/verify_replica.py --tokenizer
fi
