#!/usr/bin/env bash
# A3 (bench issue #67): patient gene detection, three arms on one router.
# Usage: SPLIT=dev|heldout scripts/run_rank_ablation.sh MODEL EPOCHS LOGDIR [ARMS...]
# ARMS: full without transplant (default: all three)
set -uo pipefail
m=$1; e=$2; L=$3; shift 3; arms=${*:-full without transplant}; split=${SPLIT:-dev}
set -a; . ./.env; set +a; export GFBENCH_MAX_TOKENS=16384
mkdir -p "$L"
c=(-T protocol=v3 -T split="$split" --model "openrouter/$m" -M strict_tools=false --max-samples "${MAX_SAMPLES:-4}"
  --max-connections "${MAX_SAMPLES:-4}" --max-retries 5 --retry-on-error=3 --no-fail-on-error --display none
  --log-dir "$L" --epochs "$e")
M=$HOME/.cache/gfbench-competitors/MARRVEL_MCP
for arm in $arms; do
  case $arm in
    full) GFBENCH_SKILLS_MODE=off uv run --no-sync inspect eval src/gfbench/tasks/rare.py@rare_genefoundry "${c[@]}" ;;
    without) GFBENCH_SKILLS_MODE=off GFBENCH_BLOCKED_TOOL_PREFIXES=hpo_score_genes_for_phenotypes \
      uv run --no-sync inspect eval src/gfbench/tasks/rare.py@rare_genefoundry "${c[@]}" ;;
    transplant) GFBENCH_COMPETITOR_NAME=marrvel_mcp GFBENCH_COMPETITOR_COMMAND="$M/.venv/bin/python $M/marrvel_mcp/server.py" \
      GFBENCH_COMPETITOR_PLUS_GF_TOOLS=hpo_score_genes_for_phenotypes,hpo_search_terms \
      uv run --no-sync inspect eval src/gfbench/tasks/rare.py@rare_competitor "${c[@]}" ;;
  esac >/dev/null 2>&1
done
echo "RANK-ABLATION-DONE $split $m"
