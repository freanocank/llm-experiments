#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
torch_py="${TORCH_PY:-../../../term-sense-interp/.venv/bin/python}"
case "${1:-verify}" in
freeze|check|verify) python3 -B inputs/holdout.py "${1:-verify}" ;;
run)
  python3 -B inputs/holdout.py freeze
  "$torch_py" -B inputs/holdout.py run
  python3 -B inputs/holdout.py create ;;
full) "$torch_py" -B inputs/holdout.py full ;;
*) exit 2 ;;
esac
