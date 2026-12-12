#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
mode="${1:-verify}"
case "$mode" in
run)
    python3 -B inputs/memory_end.py freeze
    "$NLE_PY" -B inputs/memory_end.py trace
    "$MLX_PY" -B inputs/memory_end.py run
    "$NLE_PY" -B inputs/memory_end.py steps
    python3 -B inputs/memory_end.py create
    python3 -B inputs/memory_end_report.py create
    mode=full ;;
verify|full) ;;
*) exit 2;;
esac
python3 -B inputs/memory_end.py verify
python3 -B inputs/memory_end_report.py verify
if [[ "$mode" == full ]]; then
    "$NLE_PY" -B inputs/memory_end.py native
    "$MLX_PY" -B inputs/memory_end.py tokenizer
fi
