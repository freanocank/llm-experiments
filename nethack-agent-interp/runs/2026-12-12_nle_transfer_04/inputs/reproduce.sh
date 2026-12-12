#!/usr/bin/env bash
# Run from the batch folder. The evidence and native checks never launch a language model.
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
export MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
export TORCH_PY="${TORCH_PY:-$(cd ../../.. && pwd)/term-sense-interp/.venv/bin/python}"
mode="${1:-verify}"
analyze() { python3 -B "inputs/$1.py" "${@:2}"; }
native() { "$NLE_PY" -B "inputs/$1.py" "${@:2}"; }
mlxrun() { "$MLX_PY" -B "inputs/$1.py" "${@:2}"; }
torrun() { "$TORCH_PY" -B "inputs/$1.py" "${@:2}"; }
case "$mode" in
new)
    [[ $# -eq 2 && $2 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_transfer_[a-zA-Z0-9_]+$ ]] || exit 2
    dest="../$2"
    mkdir "$dest"
    mkdir "$dest/logs" "$dest/outputs"
    cp -R inputs "$dest/"
    analyze initialize init "$dest"
    cd "$dest"
    exec > >(tee logs/reproduction.log) 2>&1
    analyze initialize running
    trap 'rc=$?; if [[ "$rc" -ne 0 ]]; then analyze initialize failed; fi' EXIT
    analyze layouts create
    analyze transfer freeze
    analyze free04 freeze
    mlxrun transfer run
    # Generate the archived draft only for provenance. statistics_v2 is authoritative.
    analyze archived_metrics_v1 create
    analyze metrics04 create
    analyze retest04 freeze
    mlxrun retest04 run
    analyze radius04 create
    analyze checker04 maps
    analyze checker04 freeze
    mlxrun checker04 run
    native checker_native create
    native native04 create
    mlxrun free04 4B
    for tag in 1.5B 7B; do
        torrun replica04 "$tag"
        torrun free04 "$tag"
    done
    analyze verify_replica04 create
    analyze free04 create
    analyze order04 freeze
    mlxrun order_audit 4B
    for tag in 1.5B 7B; do torrun order_audit "$tag"; done
    analyze order_audit create
    for module in memory memory_end tradeoff search; do bash "inputs/${module}_reproduce.sh" run; done
    analyze search_budget create
    analyze wild_design freeze
    native wild_engine create
    mlxrun wild_run
    analyze wild_audit create
    native wild_arithmetic create
    analyze wild_display freeze
    mlxrun wild_display run
    analyze wild_reverse freeze
    native wild_reverse create
    mlxrun wild_reverse run
    analyze wild_report create
    bash inputs/loop_reproduce.sh run
    bash inputs/loop_shift.sh run
    analyze view04 create
    mode=full ;;
verify|full) ;;
*) exit 2 ;;
esac
for task in layouts metrics04 retest04 radius04 checker04 checker_native native04 verify_replica04 free04 order_audit search_budget view04 wild_design wild_audit wild_display wild_reverse wild_report; do
    echo "verify $task"
    analyze "$task" verify
done
for module in memory memory_end tradeoff search; do bash "inputs/${module}_reproduce.sh" "$mode"; done
bash inputs/loop_reproduce.sh "$mode"
bash inputs/loop_shift.sh "$mode"
if [[ "$mode" == full ]]; then
    analyze checker04 regenerate
    analyze check04
    mlxrun metrics04 tokenizer
    torrun verify_replica04 tokenizer
    for task in wild_audit wild_display wild_reverse; do mlxrun "$task" tokenizer; done
    native wild_engine verify
    native wild_arithmetic verify
    native wild_reverse native
    # Separate NLE instances, each with its own temporary working directory.
    native native04 native &
    one=$!
    native checker_native native &
    two=$!
    rc=0
    wait "$one" || rc=1
    wait "$two" || rc=1
    [[ $rc == 0 ]]
fi
if [[ "${1:-verify}" == new ]]; then
    analyze initialize complete
    trap - EXIT
fi
echo "PASS $mode"
