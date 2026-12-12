#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false TRANSFORMERS_OFFLINE=1
NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
mode="${1:-verify}"
case "$mode" in
run)
    "$NLE_PY" -B inputs/memory_env.py cases
    python3 -B inputs/memory_lab.py freeze
    "$MLX_PY" -B inputs/memory_lab.py run
    "$NLE_PY" -B inputs/memory_env.py run
    python3 -B inputs/memory_stats.py create
    python3 -B inputs/memory_report.py create
    mode=full ;;
verify|full) ;;
*) exit 2;;
esac
python3 -B inputs/memory_stats.py verify
if [[ -s outputs/memory_report.md ]]; then python3 -B inputs/memory_report.py verify; fi
if [[ "$mode" == full ]]; then
    "$NLE_PY" -B inputs/memory_env.py verify
    "$MLX_PY" -B inputs/memory_lab.py tokenizer
fi
