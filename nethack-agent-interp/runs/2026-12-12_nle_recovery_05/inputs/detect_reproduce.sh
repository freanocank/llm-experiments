#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
mlx="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
nle="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
mode="${1:-verify}"
case "$mode" in
run)
    python3 -B inputs/detect.py freeze
    "$nle" -B inputs/detect.py create
    "$mlx" -B inputs/detect.py run
    mode=full ;;
verify|full) ;;
*) exit 2;;
esac
python3 -B inputs/detect.py verify
if [[ "$mode" == full ]]; then
    "$nle" -B inputs/detect.py native
    "$mlx" -B inputs/detect.py tokenizer
fi
