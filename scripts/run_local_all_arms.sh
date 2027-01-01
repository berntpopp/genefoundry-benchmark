#!/usr/bin/env bash
# All phase-0 arms on both core suites with one local Ollama model, one sample at a time.
# Usage: scripts/run_local_all_arms.sh MODEL  
set -uo pipefail
model=$1; d=logs/2026-11-19-phase0-local5090/$model
set -a; . ./.env; set +a
c=(-T protocol=v3 --model "ollama/$model" --epochs 3 --max-samples 1 --max-connections 1 --max-tasks 1
  --retry-on-error=3 --max-retries 5 --no-fail-on-error --display none --log-dir "$d")
mids=$(printf 'marrvel-%03d,' $(seq 5 25) | sed 's/,$//'); # dev items only: heldout is reserved for the one final evaluation of a frozen system
gids=$(uv run --no-sync python -c "from gfbench.datasets import load_genehop_samples as l; print(','.join(str(s.id) for s in l('dev') if int(s.id) > 50))")
run() { # arm suffix
  uv run --no-sync inspect eval "src/gfbench/tasks/marrvel.py@marrvel_$1" --sample-id "$mids" "${c[@]}" >/dev/null 2>&1
  uv run --no-sync inspect eval "src/gfbench/tasks/genehop.py@genehop_$1" --sample-id "$gids" "${c[@]}" >/dev/null 2>&1
}
run closed_book
M=$HOME/.cache/gfbench-competitors/MARRVEL_MCP
GFBENCH_COMPETITOR_NAME=marrvel_mcp GFBENCH_COMPETITOR_COMMAND="$M/.venv/bin/python $M/marrvel_mcp/server.py" run competitor
GFBENCH_COMPETITOR_NAME=tooluniverse GFBENCH_COMPETITOR_COMMAND="uvx --from tooluniverse tooluniverse-smcp-stdio --compact-mode" run competitor
# GeneFoundry arms last; GF_ARMS="" skips them (e.g. while the fleet is mid-deploy)
for arm in ${GF_ARMS-genefoundry genefoundry_search_only}; do run "$arm"; done
uv run --no-sync python -m gfbench.analysis "$d" \
  --out "experiments/2026-11-19-phase0-core/results/local5090_$model" | cut -c1-220
echo LOCAL-ALL-ARMS-DONE
