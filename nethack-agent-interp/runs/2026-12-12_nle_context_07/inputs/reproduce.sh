#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
export MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
analyze() { python3 -B "inputs/$1.py" "${@:2}"; }
mlxrun() { "$MLX_PY" -B "inputs/$1.py" "${@:2}"; }
native() { "$NLE_PY" -B inputs/wild_engine.py "$@"; }
mode="${1:-verify}"
case "$mode" in
new)
  [[ $# -eq 2 && $2 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_context_[a-zA-Z0-9_]+$ ]] || exit 2
  dest="../$2"
  mkdir "$dest"
  mkdir "$dest/outputs" "$dest/logs"
  cp -R inputs "$dest/"
  analyze initialize init "$dest"
  cd "$dest"
  exec > >(tee logs/reproduction.log) 2>&1
  analyze initialize running
  trap 'rc=$?; if [[ "$rc" -ne 0 ]];then analyze initialize failed;fi' EXIT
  analyze wild_design freeze
  native create
  mlxrun context freeze
  mlxrun context run
  analyze stats create
  analyze prior ../2026-12-12_nle_budget_06 outputs
  for script in patch placement meaning order; do
    mlxrun "$script" freeze
    mlxrun "$script" run
    analyze "$script" create
  done
  analyze ties create
  analyze explorer create
  mode=full ;;
verify|full) ;;
*) exit 2 ;;
esac
for script in wild_design context stats patch placement meaning order ties explorer; do
  analyze "$script" verify
done
analyze prior ../2026-12-12_nle_budget_06 outputs
analyze audit_pairs
if [[ "$mode" == full ]];then
  native verify &
  enginepid=$!
  trap 'wait "$enginepid" || true' ERR
  mlxrun context full
  mlxrun order tokens
  mlxrun explorer tokens
  analyze explorer full
  wait "$enginepid"
  trap - ERR
fi
if [[ "${1:-verify}" == new ]];then
  analyze initialize complete
  trap - EXIT
fi
echo "PASS $mode"
