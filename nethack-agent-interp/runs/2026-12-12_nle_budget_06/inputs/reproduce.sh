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
native() { "$NLE_PY" -B inputs/wild_engine.py "$@"; }
mode="${1:-verify}"
case "$mode" in
new)
  [[ $# -eq 2 && $2 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_budget_[a-zA-Z0-9_]+$ ]] || exit 2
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
  analyze decision freeze
  python3 -B -c "from pathlib import Path;Path('outputs/decisions.jsonl').touch(exist_ok=False)"
  analyze axes freeze
  mlxrun decision run
  analyze stats create
  analyze continuation freeze
  mlxrun continuation run
  analyze continuation create
  bash inputs/replica.sh run
  bash inputs/holdout.sh run
  analyze swap freeze
  mlxrun swap collect
  mlxrun swap run
  analyze swap create
  analyze probe06 create
  mlxrun axes collect
  analyze axes create
  analyze orthogonal freeze
  mlxrun orthogonal collect
  mlxrun orthogonal swap
  analyze orthogonal create
  analyze bridge freeze
  mlxrun bridge collect
  analyze bridge create
  analyze explorer create
  mode=full ;;
verify|full) ;;
*) exit 2 ;;
esac
for script in wild_design decision stats continuation axes swap probe06 orthogonal bridge explorer;do
  analyze "$script" verify
done
analyze paired05 ../2026-12-12_nle_recovery_05 outputs
bash inputs/replica.sh "$mode"
bash inputs/holdout.sh "$mode"
if [[ "$mode" == full ]];then
  native verify &
  enginepid=$!
  trap 'wait "$enginepid" || true' ERR
  mlxrun tokenize_check
  analyze continuation native
  analyze bridge native
  analyze explorer full
  wait "$enginepid"
  trap - ERR
fi
if [[ "${1:-verify}" == new ]];then
  analyze initialize complete
  trap - EXIT
fi
echo "PASS $mode"
