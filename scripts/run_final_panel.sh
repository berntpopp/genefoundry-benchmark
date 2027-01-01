#!/usr/bin/env bash
# Final panel on the fixed fleet: one model (PROVIDER=openrouter default, or ollama with MAX_SAMPLES=1), all suites, 16k output budget for every arm.
# INSPECT_EXTRA='--message-limit 120 --working-limit 900' overrides the protocol limits (A4, issue #68).
# TAG=name writes logs and results to a separate directory (e.g. TAG=fleetb after a fleet change).
# Usage: SPLIT=dev|heldout scripts/run_final_panel.sh MODEL EPOCHS [ARMS...]
# ARMS default: closed_book genefoundry marrvel_mcp tooluniverse. Competitor and closed-book arms do
# not depend on the fleet, so they can run before the router deploy; genefoundry must run after it.
# heldout: run once, on the frozen fleet, announced first; MARRVEL has no heldout half.
set -uo pipefail
m=$1; epochs=$2; shift 2; arms=${*:-closed_book genefoundry marrvel_mcp tooluniverse}; split=${SPLIT:-dev}
L=logs/2026-11-20-final-$split${TAG:+-$TAG}/${m//\//_}; mkdir -p "$L"
set -a; . ./.env; set +a; export GFBENCH_MAX_TOKENS=16384
gids=$(uv run --no-sync python -c "from gfbench.datasets import load_genehop_samples as l; print(','.join(str(s.id) for s in l('$split') if int(s.id) > 50))")
p=${PROVIDER:-openrouter}; strict=(); [ "$p" = openrouter ] && strict=(-M strict_tools=false)
c=(-T protocol=v3 --model "$p/$m" "${strict[@]}" --max-samples "${MAX_SAMPLES:-4}" --max-connections "${MAX_SAMPLES:-4}"
  --max-retries 5 --retry-on-error=3 --no-fail-on-error --display none --log-dir "$L" ${INSPECT_EXTRA:-})
M=$HOME/.cache/gfbench-competitors/MARRVEL_MCP
for arm in $arms; do
  task=$arm
  case $arm in
    marrvel_mcp) task=competitor; export GFBENCH_COMPETITOR_NAME=marrvel_mcp GFBENCH_COMPETITOR_COMMAND="$M/.venv/bin/python $M/marrvel_mcp/server.py" ;;
    tooluniverse) task=competitor; export GFBENCH_COMPETITOR_NAME=tooluniverse GFBENCH_COMPETITOR_COMMAND="uvx --from tooluniverse tooluniverse-smcp-stdio --compact-mode" ;;
    biomcp) task=competitor; export GFBENCH_COMPETITOR_NAME=biomcp GFBENCH_COMPETITOR_COMMAND="uvx -q --from biomcp-cli==0.9.3 biomcp serve" ;;  # keyless, default sources
  esac
  for suite in ${SUITES:-marrvel genehop rare geneturing}; do
    e=$epochs
    case $suite in
      marrvel) [ "$split" = dev ] || continue; sel=(--sample-id "$(printf 'marrvel-%03d,' $(seq 5 25) | sed 's/,$//')") ;;
      genehop) sel=(--sample-id "$gids") ;;
      geneturing) e=1; sel=(-T split="$split") ;;  # deterministic suite, 1 pass
      *) sel=(-T split="$split") ;;
    esac
    uv run --no-sync inspect eval "src/gfbench/tasks/$suite.py@${suite}_$task" "${sel[@]}" --epochs "$e" "${c[@]}" >/dev/null 2>&1
  done
done
uv run --no-sync python -m gfbench.analysis "$L" --split "$split" \
  --out "experiments/2026-11-20-final/results/${split}${TAG:+-$TAG}_${m//\//_}" | cut -c1-220
echo "FINAL-PANEL-DONE $split $m $arms"
