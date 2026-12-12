#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
mode="${1:-verify}"
case "$mode" in
run)
    python3 -B inputs/tradeoff.py freeze
    "$MLX_PY" -B inputs/tradeoff.py run
    "$NLE_PY" -B inputs/tradeoff.py create
    python3 -B inputs/tradeoff_stats.py create
    mode=full ;;
verify|full) ;;
*) exit 2;;
esac
python3 -B inputs/tradeoff_stats.py verify
if [[ "$mode" == full ]]; then
    "$NLE_PY" -B inputs/tradeoff.py native
    "$MLX_PY" -B inputs/tradeoff.py tokenizer
fi
