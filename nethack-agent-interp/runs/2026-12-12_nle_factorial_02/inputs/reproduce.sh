#!/usr/bin/env bash
# verify: local scores and vectors. full: also replay the engine and tokenize.
# new: run fresh inference in an empty sibling, never in the archived directory.
set -euo pipefail
cd "$(dirname "$0")/.."
MLX_PYTHON="${MLX_PYTHON:-$HOME/venvs/mlx-vlm/bin/python}"
NLE_PYTHON="${NLE_PYTHON:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
mode="${1:-verify}"
case "$mode" in
verify|full) ;;
new)
    [[ "${2:-}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_factorial_[a-zA-Z0-9_-]+$ ]] || { echo "Specify a new dated study ID"; exit 2; }
    dest="../$2"
    mkdir "$dest"
    mkdir "$dest/logs" "$dest/outputs"
    cp -R inputs "$dest/"
    python3 -B inputs/replay_metadata.py init "$dest"
    cd "$dest"
    "$NLE_PYTHON" -B inputs/sample.py generate
    "$NLE_PYTHON" -B inputs/sample.py verify
    "$MLX_PYTHON" -B inputs/study.py preflight
    "$MLX_PYTHON" -B inputs/study.py dev | tee logs/dev.log
    python3 -B inputs/lock.py freeze
    for stage in execute transfer probe; do python3 -B inputs/lock.py "$stage" freeze; done
    for stage in neutral steps binding factorial compact free; do
      "$MLX_PYTHON" -B inputs/study.py "$stage" | tee "logs/$stage.log"
    done
    "$NLE_PYTHON" -B inputs/execute.py generate
    "$MLX_PYTHON" -B inputs/transfer.py | tee logs/transfer.log
    python3 -B inputs/probe.py --create
    python3 -B inputs/replay_metadata.py supplements
    python3 -B inputs/lock_extra.py freeze
    python3 -B inputs/binding_probe.py --freeze
    "$MLX_PYTHON" -B inputs/subspace.py | tee logs/subspace.log
    "$MLX_PYTHON" -B inputs/binding_probe.py --create | tee logs/binding_probe.log
    "$MLX_PYTHON" -B inputs/camera.py preflight
    python3 -B inputs/camera.py freeze
    "$MLX_PYTHON" -B inputs/camera.py run --tokenizer | tee logs/camera.log
    python3 -B inputs/camera_probe.py --create
    python3 -B inputs/stats.py --create
    python3 -B inputs/robustness.py --create
    python3 -B inputs/decompose.py --create
    python3 -B inputs/layout_check.py --create
    python3 -B inputs/figures.py --create
    python3 -B inputs/review.py --create
    mode=full ;;
*) echo "Use verify, full, or new plus a dated ID"; exit 2 ;;
esac
python3 -B inputs/lock_extra.py
python3 -B inputs/verify_transfer.py
python3 -B inputs/probe.py
python3 -B inputs/binding_probe.py
python3 -B inputs/verify_subspace.py
python3 -B inputs/robustness.py
python3 -B inputs/decompose.py
python3 -B inputs/layout_check.py
python3 -B inputs/camera_probe.py
python3 -B inputs/stats.py
python3 -B inputs/audit.py
python3 -B inputs/figures.py
python3 -B inputs/review.py
python3 -B inputs/test_contracts.py
if [[ "$mode" == full ]]; then
   "$NLE_PYTHON" -B inputs/sample.py verify
   "$NLE_PYTHON" -B inputs/execute.py verify
   "$MLX_PYTHON" -B inputs/study.py preflight
   "$MLX_PYTHON" -B inputs/audit.py --tokenizer
   "$MLX_PYTHON" -B inputs/camera.py verify --tokenizer
fi
