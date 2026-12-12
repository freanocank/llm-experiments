#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
engine="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
mode="${1:-verify}"
case "$mode" in
  run) python3 -B inputs/ceiling.py freeze
       "$engine" -B inputs/ceiling.py create ;;
  verify|full) ;;
  *) echo 'Expected run, verify or full' >&2; exit 2 ;;
esac
python3 -B inputs/ceiling.py verify
if [[ "$mode" == full || "$mode" == run ]]; then
    "$engine" -B inputs/ceiling.py native
fi
