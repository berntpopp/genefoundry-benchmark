#!/usr/bin/env bash
# Phase 0: protocol v2, MARRVEL core, both arms, 3 epochs, frontier comparators via OpenRouter.
#   scripts/run_phase0_frontier.sh [LOG_DIR]
# Waits (up to 12 h) for Ensembl REST first: VEP-backed items otherwise score an outage as failure.
# Needs .env exported: set -a; . .env; set +a
set -euo pipefail
log_dir=${1:-logs/$(date +%F)-phase0-frontier}
models=(anthropic/claude-opus-5.5 openai/gpt-6.2-sol google/gemini-4-carbon)
for _ in $(seq 72); do
  curl -sf -m 20 -o /dev/null -H 'Content-Type: application/json' https://rest.ensembl.org/info/ping && break
  sleep 600
done
curl -sf -m 20 -o /dev/null -H 'Content-Type: application/json' https://rest.ensembl.org/info/ping \
  || { echo "Ensembl REST still down; not starting" >&2; exit 1; }
date -Is > "$log_dir.started" 2>/dev/null || { mkdir -p "$(dirname "$log_dir")"; date -Is > "$log_dir.started"; }
for m in "${models[@]}"; do
  # strict_tools=false: MCP schemas have optional parameters, which OpenAI strict mode rejects
  uv run inspect eval \
    src/gfbench/tasks/marrvel.py@marrvel_closed_book src/gfbench/tasks/marrvel.py@marrvel_genefoundry \
    -T protocol=v3 --model "openrouter/$m" -M strict_tools=false --epochs 3 \
    --max-samples 1 --max-connections 1 --max-tasks 1 --adaptive-connections false --retry-on-error=2 \
    --display none --log-dir "$log_dir/$(basename "$m")" &
done
wait
uv run python -m gfbench.analysis "$log_dir" --out "experiments/2026-11-19-phase0-core/results/frontier_$(basename "$log_dir")"
