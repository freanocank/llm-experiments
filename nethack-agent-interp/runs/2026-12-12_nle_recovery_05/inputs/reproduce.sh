#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
export MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
analyze() { python3 -B "inputs/$1.py" "${@:2}"; }
native() { "$NLE_PY" -B "inputs/$1.py" "${@:2}"; }
mlxrun() { "$MLX_PY" -B "inputs/$1.py" "${@:2}"; }
mode="${1:-verify}"
case "$mode" in
new)
  [[ $# -eq 2 && $2 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_recovery_[a-zA-Z0-9_]+$ ]] || exit 2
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
  native wild_engine create
  analyze arena freeze
  mlxrun arena run
  analyze intervention freeze
  mlxrun intervention run
  mlxrun intervention routes
  analyze evaluate create
  for script in detect_reproduce detect_bridge ceiling_reproduce;do bash "inputs/$script.sh" run;done
  analyze detect_margin create
  analyze calibrate create
  analyze advice freeze
  mlxrun advice collect
  mlxrun advice branch
  analyze advice create
  analyze repeat freeze
  mlxrun repeat run
  analyze repeat create
  bash inputs/cuepatch_reproduce.sh run
  analyze handoff freeze
  mlxrun handoff run
  analyze cases create
  analyze enum_analysis create
  analyze probe create
  analyze downstream create
  mode=full ;;
verify|full) ;;
*) exit 2 ;;
esac
for task in wild_design evaluate advice repeat handoff cases enum_analysis probe detect_margin calibrate downstream;do
  echo "checking $task"
  analyze "$task" verify
done
for script in detect_reproduce detect_bridge ceiling_reproduce cuepatch_reproduce;do bash "inputs/$script.sh" "$mode";done
if [[ "$mode" == full ]];then
  native wild_engine verify &
  enginepid=$!
  trap 'wait "$enginepid" || true' ERR
  for task in evaluate advice repeat handoff;do mlxrun "$task" tokenizer;done
  for task in advice repeat handoff;do analyze "$task" native;done
  wait "$enginepid"
  trap - ERR
fi
if [[ "${1:-verify}" == new ]];then
  analyze initialize complete
  trap - EXIT
fi
echo "PASS $mode"
