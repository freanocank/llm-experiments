#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
mlx="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
nle="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
mode="${1:-verify}"
case "$mode" in
run)
    python3 -B inputs/loop_shift.py freeze
    "$nle" -B inputs/loop_shift.py create
    "$mlx" -B inputs/loop_shift.py run
    mode=full ;;
verify|full) ;;
*) exit 2;;
esac
python3 -B inputs/loop_shift.py verify
if [[ "$mode" == full ]]; then
    "$nle" -B inputs/loop_shift.py native
    "$mlx" -B inputs/loop_shift.py tokenizer
fi
