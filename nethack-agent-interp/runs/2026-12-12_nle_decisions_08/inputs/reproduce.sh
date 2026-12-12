#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
export MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
export TORCH_PY="${TORCH_PY:-../../../term-sense-interp/.venv/bin/python}"
analyze() { python3 -B "inputs/$1.py" "${@:2}"; }
mlxrun() { "$MLX_PY" -B "inputs/$1.py" "${@:2}"; }
native() { "$NLE_PY" -B "inputs/$1.py" "${@:2}"; }
torchrun_local() { "$TORCH_PY" -B "inputs/$1.py" "${@:2}"; }
mode="${1:-verify}"
case "$mode" in
new)
  [[ $# -eq 2 && $2 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_decisions_[a-zA-Z0-9_]+$ ]] || exit 2
  dest="../$2"
  mkdir "$dest"
  mkdir "$dest/outputs" "$dest/logs"
  cp -R inputs "$dest/"
  analyze initialize init "$dest"
  cd "$dest"
  exec > >(tee logs/reproduction.log) 2>&1
  analyze initialize running
  trap 'rc=$?; if [[ "$rc" -ne 0 ]];then analyze initialize failed;fi' EXIT
  analyze reeval create
  analyze wild_design freeze
  native wild_engine create
  mlxrun study freeze
  analyze mech freeze
  mlxrun mech run
  analyze mech_design freeze
  mlxrun mech_extra extra
  analyze mech_audit extra create
  mlxrun study run
  analyze score create
  mlxrun mech_extra new
  analyze mech_audit new create
  native contrast_engine freeze
  native contrast_engine create
  mlxrun contrast freeze
  mlxrun contrast run
  analyze contrast create
  bash inputs/replica.sh run
  analyze matched create
  analyze calibration freeze
  mlxrun calibration collect 4B
  torchrun_local calibration collect 1.5B
  torchrun_local calibration collect 7B
  analyze calibration create
  mlxrun neutral freeze
  mlxrun neutral run
  analyze neutral create
  analyze generalize freeze
  torchrun_local generalize 1.5B
  torchrun_local generalize 7B
  analyze generalize create
  analyze controls freeze
  torchrun_local controls 1.5B
  torchrun_local controls 7B
  analyze controls create
  native follow_engine freeze
  native follow_engine create
  mlxrun follow freeze
  mlxrun follow run
  analyze follow_score create
  analyze transfer freeze
  mlxrun transfer run
  analyze transfer create
  analyze overview create
  mode=full ;;
verify|full) ;;
*) exit 2 ;;
esac
for script in wild_design reeval study score contrast matched calibration neutral follow_score generalize controls transfer overview; do
  analyze "$script" verify
done
analyze mech_design verify
analyze mech_audit extra verify
analyze mech_audit new verify
bash inputs/replica.sh verify
analyze independent
if [[ "$mode" == full ]];then
  ( native wild_engine verify && native contrast_engine verify && native follow_engine verify ) &
  enginepid=$!
  trap 'wait "$enginepid" || true' ERR
  mlxrun study full
  mlxrun contrast full
  mlxrun neutral full
  mlxrun follow full
  torchrun_local generalize full
  torchrun_local controls full
  mlxrun calibration full 4B
  torchrun_local calibration full 1.5B 7B
  bash inputs/replica.sh full
  wait "$enginepid"
  trap - ERR
fi
if [[ "${1:-verify}" == new ]];then
  analyze initialize complete
  trap - EXIT
fi
echo "PASS $mode"
