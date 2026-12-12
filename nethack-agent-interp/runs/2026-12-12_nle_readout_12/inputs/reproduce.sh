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
  [[ $# -eq 2 && $2 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_readout_[a-zA-Z0-9_]+$ ]] || exit 2
  dest="../$2"
  mkdir "$dest"
  mkdir "$dest/outputs" "$dest/logs"
  cp -R inputs "$dest/"
  analyze initialize init "$dest"
  cd "$dest"
  exec > >(tee logs/reproduction.log) 2>&1
  analyze initialize running
  trap 'rc=$?; if [[ "$rc" -ne 0 ]];then analyze initialize failed;fi' EXIT

  native wild_design freeze
  native contrast_engine freeze
  native contrast_engine create
  mlxrun probe freeze
  mlxrun probe run
  analyze readout create
  analyze archived create
  native enact freeze
  native enact create
  mlxrun coords freeze
  mlxrun coords run
  native enact enact
  analyze coord_check create
  mode=full ;;
verify|full) ;;
*) exit 2 ;;
esac
analyze probe verify
analyze readout verify
analyze archived verify
analyze coords verify
analyze coord_check verify
if [[ "$mode" == full ]];then
  native contrast_engine verify
  native enact verify
  native enact verify_enact
  mlxrun probe full
  mlxrun coords full
fi
if [[ "${1:-verify}" == new ]];then
  analyze initialize complete
  trap - EXIT
fi
echo "PASS $mode"
