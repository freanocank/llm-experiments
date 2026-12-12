#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
mlx="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
case "${1:-verify}" in
run)
    python3 -B inputs/cuepatch.py lock
    "$mlx" -B inputs/cuepatch.py run
    python3 -B inputs/cuepatch_check.py create
    "$mlx" -B inputs/cuepatch_check.py full ;;
verify) python3 -B inputs/cuepatch_check.py verify ;;
full) "$mlx" -B inputs/cuepatch_check.py full ;;
*) exit 2 ;;
esac
