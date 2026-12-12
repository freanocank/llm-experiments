#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false TRANSFORMERS_OFFLINE=1
NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
mode="${1:-verify}"
case "$mode" in
run)
    [[ ! -e outputs/search_frames.jsonl ]] || { echo "Use a new run directory";exit 2; }
    "$NLE_PY" -B inputs/search_world.py frames
    python3 -B inputs/search_agent.py freeze
    "$MLX_PY" -B inputs/search_agent.py run
    "$NLE_PY" -B inputs/search_world.py execute
    python3 -B inputs/search_secret.py freeze
    "$NLE_PY" -B inputs/search_secret.py generate
    python3 -B inputs/search_verify.py create
    python3 -B inputs/search_secret.py summary
    python3 -B inputs/search_report.py create
    mode=full ;;
verify|full) ;;
*) exit 2;;
esac
python3 -B inputs/search_verify.py verify
python3 -B inputs/search_secret.py verify
python3 -B inputs/search_report.py verify
if [[ "$mode" == full ]]; then
    "$NLE_PY" -B inputs/search_world.py verify
    "$NLE_PY" -B inputs/search_secret.py native
    "$MLX_PY" -B inputs/search_verify.py tokenizer
fi
