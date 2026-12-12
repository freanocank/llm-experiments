#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
torch_py="${TORCH_PY:-../../../term-sense-interp/.venv/bin/python}"
prepare_replica() {
  python3 -B inputs/replica.py freeze
  "$torch_py" -B inputs/replica.py preflight
}
collect_replica() {
  "$torch_py" -B inputs/replica.py "$1"
  python3 -B inputs/replica_check.py "$1"
}
case "${1:-verify}" in
preflight) prepare_replica ;;
1.5B|7B) prepare_replica; collect_replica "$1" ;;
run) prepare_replica; collect_replica 1.5B; collect_replica 7B; python3 -B inputs/replica_check.py create ;;
create|verify) python3 -B inputs/replica_check.py "$1" ;;
full) "$torch_py" -B inputs/replica_check.py full ;;
*) exit 2 ;;
esac
