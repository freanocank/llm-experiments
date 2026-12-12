#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export NLE_PY="${NLE_PY:-$HOME/.codex/skills/nethack_agent_player/.venv/bin/python}"
MLX_PY="${MLX_PY:-$HOME/venvs/mlx-vlm/bin/python}"
TORCH_PY="${TORCH_PY:-../../../term-sense-interp/.venv/bin/python}"
mode="${1:-verify}"
case "$mode" in
verify|full) ;;
new)
    [[ "${2:-}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_nle_detour_[a-zA-Z0-9_-]+$ ]] || exit 2
    dest="../$2"
    mkdir "$dest"
    mkdir "$dest/outputs" "$dest/logs"
    cp -R inputs "$dest/"
    python3 -B inputs/initialize.py init "$dest"
    cd "$dest"
    exec > >(tee logs/run.log) 2>&1
    python3 -B inputs/maps.py
    "$MLX_PY" -B inputs/collect.py dev
    for group in replica localize core; do python3 -B inputs/lock.py "$group" freeze; done
    "$MLX_PY" -B inputs/localize.py dev
    python3 -B inputs/lock.py select freeze
    python3 -B inputs/lock.py repair freeze
    python3 -B inputs/lock.py long freeze
    python3 -B inputs/lock.py replay freeze
    "$MLX_PY" -B inputs/collect.py test
    "$MLX_PY" -B inputs/localize.py test
    python3 -B inputs/path_effect.py freeze
    "$MLX_PY" -B inputs/path_effect.py run
    "$MLX_PY" -B inputs/repair.py run
    python3 -B inputs/gates.py freeze
    "$MLX_PY" -B inputs/gates.py run
    python3 -B inputs/gates.py summary
    for model in 1.5B 7B; do "$TORCH_PY" -B inputs/replicate.py "$model"; done
    for model in 4B 1.5B 7B; do python3 -B inputs/verify_replicate.py "$model" --create; done
    python3 -B inputs/orders.py make
    "$NLE_PY" -B inputs/replay.py generate
    python3 -B inputs/memory_null.py create
    "$MLX_PY" -B inputs/long.py run
    python3 -B inputs/route_probe.py freeze
    "$MLX_PY" -B inputs/route_probe.py run
    python3 -B inputs/first_only.py freeze
    "$MLX_PY" -B inputs/first_only.py run
    python3 -B inputs/interaction.py create
    python3 -B inputs/mixed.py create
    python3 -B inputs/stats.py create
    python3 -B inputs/review.py create
    mode=full ;;
*) echo 'Use verify, full or new YYYY-MM-DD_nle_detour_ID';exit 2;;
esac
for g in core select replica long repair replay; do python3 -B inputs/lock.py "$g"; done
for split in dev test; do python3 -B inputs/verify_localize.py "$split"; done
python3 -B inputs/path_effect.py verify
for model in 4B 1.5B 7B; do python3 -B inputs/verify_replicate.py "$model"; done
python3 -B inputs/repair.py verify
python3 -B inputs/gates.py verify
python3 -B inputs/orders.py verify
python3 -B inputs/verify_replay.py
python3 -B inputs/long.py verify
python3 -B inputs/memory_null.py verify
python3 -B inputs/route_probe.py verify
python3 -B inputs/first_only.py verify
python3 -B inputs/interaction.py verify
python3 -B inputs/mixed.py verify
python3 -B inputs/stats.py verify
python3 -B inputs/review.py verify
if [[ "$mode" == full ]]; then
    "$NLE_PY" -B inputs/engine_checks.py
    "$NLE_PY" -B inputs/replay.py verify
    python3 -B inputs/long.py native
    python3 -B inputs/first_only.py native
    "$MLX_PY" -B inputs/stats.py tokenizer
    for model in 1.5B 7B; do "$TORCH_PY" -B inputs/verify_replicate.py "$model" --tokenizer; done
    python3 -B inputs/check_review.py
fi
echo "PASS $mode"
