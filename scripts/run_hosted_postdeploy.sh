#!/usr/bin/env bash
# Hosted post-deploy comparison on dev items: closed book, GeneFoundry and the two competitor
# servers, for one OpenRouter model. Usage: scripts/run_hosted_postdeploy.sh MODEL EPOCHS [ARMS...]
# ARMS default: closed_book genefoundry marrvel_mcp tooluniverse; SUITES env default: marrvel genehop (also: rare)
set -uo pipefail
m=$1; epochs=$2; shift 2; arms=${*:-closed_book genefoundry marrvel_mcp tooluniverse}
L=logs/2026-11-19-postdeploy-hosted/${m//\//_}; mkdir -p "$L"
set -a; . ./.env; set +a
mids=$(printf 'marrvel-%03d,' $(seq 5 25) | sed 's/,$//')
gids=$(uv run --no-sync python -c "from gfbench.datasets import load_genehop_samples as l; print(','.join(str(s.id) for s in l('dev') if int(s.id) > 50))")
c=(-T protocol=v3 --model "openrouter/$m" -M strict_tools=false --epochs "$epochs" --max-samples "${MAX_SAMPLES:-4}" --max-connections "${MAX_SAMPLES:-4}"
  --max-retries 5 --retry-on-error=3 --no-fail-on-error --display none --log-dir "$L")
M=$HOME/.cache/gfbench-competitors/MARRVEL_MCP
for arm in $arms; do
  task=$arm
  case $arm in
    marrvel_mcp) task=competitor; export GFBENCH_COMPETITOR_NAME=marrvel_mcp GFBENCH_COMPETITOR_COMMAND="$M/.venv/bin/python $M/marrvel_mcp/server.py" ;;
    tooluniverse) task=competitor; export GFBENCH_COMPETITOR_NAME=tooluniverse GFBENCH_COMPETITOR_COMMAND="uvx --from tooluniverse tooluniverse-smcp-stdio --compact-mode" ;;
  esac
  for suite in ${SUITES:-marrvel genehop}; do
    case $suite in marrvel) sel=(--sample-id "$mids") ;; genehop) sel=(--sample-id "$gids") ;; *) sel=(-T split=dev) ;; esac
    uv run --no-sync inspect eval "src/gfbench/tasks/$suite.py@${suite}_$task" "${sel[@]}" "${c[@]}" >/dev/null 2>&1
  done
done
uv run --no-sync python -m gfbench.analysis "$L" --split dev \
  --out "experiments/2026-11-19-postdeploy/results/hosted_${m//\//_}" | cut -c1-220
echo "HOSTED-DONE $m"
