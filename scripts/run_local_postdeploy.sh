#!/usr/bin/env bash
# Post-deploy GeneFoundry arms with one local Ollama model: default pins, then the router's
# minimal and none pinned modes (X-GF-Pinned-Mode). Closed-book logs are linked from the
# pre-deploy run (no tools, so the deploy cannot change them).
# Usage: scripts/run_local_postdeploy.sh MODEL
set -uo pipefail
model=$1; pre=logs/2026-11-19-phase0-local5090/$model; d=logs/2026-11-19-postdeploy-local5090/$model
set -a; . ./.env; set +a
mkdir -p "$d"; for f in "$pre"/*closed-book*.eval; do ln -sf "$(realpath "$f")" "$d/"; done
c=(-T protocol=v3 --model "ollama/$model" --epochs 3 --max-samples 1 --max-connections 1 --max-tasks 1
  --retry-on-error=3 --max-retries 5 --no-fail-on-error --display none --log-dir "$d")
mids=$(printf 'marrvel-%03d,' $(seq 5 25) | sed 's/,$//'); # dev items only: heldout is reserved for the one final evaluation of a frozen system
gids=$(uv run --no-sync python -c "from gfbench.datasets import load_genehop_samples as l; print(','.join(str(s.id) for s in l('dev') if int(s.id) > 50))")
# MARRVEL in all three modes first (the quick read), then GeneHop
for suite in "marrvel $mids" "genehop $gids"; do
  set -- $suite
  for mode in "" none minimal; do
    export GFBENCH_PINNED_MODE=$mode
    uv run --no-sync inspect eval "src/gfbench/tasks/$1.py@$1_genefoundry" --sample-id "$2" "${c[@]}" >/dev/null 2>&1
  done
done
uv run --no-sync python -m gfbench.analysis "$d" \
  --out "experiments/2026-11-19-postdeploy/results/local5090_$model" | cut -c1-220
echo LOCAL-POSTDEPLOY-DONE
