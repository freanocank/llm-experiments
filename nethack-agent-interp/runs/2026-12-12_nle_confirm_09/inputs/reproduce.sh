#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
export MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
analyze() { python3 -B "inputs/$1.py" "${@:2}"; }
mlxrun() { "$MLX_PY" -B "inputs/$1.py" "${@:2}"; }
native() { "$NLE_PY" -B "inputs/$1.py" "${@:2}"; }
mode="${1:-verify}"
case "$mode" in
new)
  [[ $# -eq 2 && $2 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_confirm_[a-zA-Z0-9_]+$ ]] || exit 2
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
  native contrast_engine freeze
  native contrast_engine create
  mlxrun confirm freeze
  mlxrun confirm run
  analyze score create
  analyze diagnostic create
  mlxrun swap freeze
  mlxrun swap run
  analyze swap_review create
  mode=full ;;
verify|full) ;;
*) exit 2 ;;
esac
analyze wild_design verify
analyze score verify
analyze diagnostic verify
analyze audit
analyze compare
analyze swap verify
analyze swap_review verify
if [[ "$mode" == full ]];then
  native contrast_engine verify
  mlxrun confirm full
  mlxrun swap full
fi
if [[ "${1:-verify}" == new ]];then
  analyze initialize complete
  trap - EXIT
fi
echo "PASS $mode"
