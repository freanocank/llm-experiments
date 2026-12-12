#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
torch_py="${TORCH_PY:-../../../term-sense-interp/.venv/bin/python}"
case "${1:-verify}" in
run)
  python3 -B inputs/replica06.py freeze
  "$torch_py" -B inputs/replica06.py 1.5B
  "$torch_py" -B inputs/replica06.py 7B
  python3 -B inputs/replica_check.py create ;;
verify) python3 -B inputs/replica_check.py verify ;;
full) "$torch_py" -B inputs/replica_check.py full ;;
*) exit 2 ;;
esac
