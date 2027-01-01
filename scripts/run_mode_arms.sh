#!/usr/bin/env bash
# GeneFoundry listing modes (router 0.13.11+) on dev items for one model.
# Usage: scripts/run_mode_arms.sh INSPECT_MODEL LOG_DIR EPOCHS MAX_SAMPLES "pins:schema ..."
#   e.g. scripts/run_mode_arms.sh ollama/gemma4-31b-ctx64k logs/x 3 1 "minimal:slim default:slim"
# pins: default|minimal|none or empty; schema: standard|slim or empty (empty = no header)
set -uo pipefail
model=$1; d=$2; epochs=$3; n=$4; modes=$5
set -a; . ./.env; set +a
mkdir -p "$d"
extra=(); [[ $model == openrouter/* ]] && extra=(-M strict_tools=false)
c=(-T protocol=v3 --model "$model" "${extra[@]}" --epochs "$epochs" --max-samples "$n" --max-connections "$n" --max-tasks 1
  --retry-on-error=3 --max-retries 5 --no-fail-on-error --display none --log-dir "$d")
mids=$(printf 'marrvel-%03d,' $(seq 5 25) | sed 's/,$//')
gids=$(uv run --no-sync python -c "from gfbench.datasets import load_genehop_samples as l; print(','.join(str(s.id) for s in l('dev') if int(s.id) > 50))")
for suite in "marrvel $mids" "genehop $gids"; do
  set -- $suite
  for mode in $modes; do
    export GFBENCH_PINNED_MODE=${mode%%:*} GFBENCH_SCHEMA_MODE=${mode##*:}
    uv run --no-sync inspect eval "src/gfbench/tasks/$1.py@$1_genefoundry" --sample-id "$2" "${c[@]}" >/dev/null 2>&1
  done
done
echo "MODE-ARMS-DONE $model"
