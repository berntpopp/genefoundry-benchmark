#!/usr/bin/env bash
# Diverse 14-item smoke panel: both arms, protocol v2, items that do not need Ensembl.
#   scripts/smoke_panel.sh MODEL LOG_DIR [extra inspect args, e.g. -M strict_tools=false]
# MARRVEL: gnomAD 005, GTEx 007, HPO 009, UniProt 010, literature 013, STRING 015/016,
# gene-disease 017/018, HGNC 022/025. GeneHop disease-gene-location: 51, 53, 76.
# ponytail: two public suites only; add GeneTuring/Biomni-Eval1/RareBench items once loaders exist.
set -euo pipefail
model=$1 log_dir=$2; shift 2
common=(-T protocol=v3 --model "$model" --max-samples 1 --max-connections 1 --max-tasks 1
  --adaptive-connections false --retry-on-error=2 --display none "$@")
uv run inspect eval src/gfbench/tasks/marrvel.py@marrvel_closed_book src/gfbench/tasks/marrvel.py@marrvel_genefoundry \
  --sample-id marrvel-005,marrvel-007,marrvel-009,marrvel-010,marrvel-013,marrvel-015,marrvel-016,marrvel-017,marrvel-018,marrvel-022,marrvel-025 \
  "${common[@]}" --log-dir "$log_dir"
uv run inspect eval src/gfbench/tasks/genehop.py@genehop_closed_book src/gfbench/tasks/genehop.py@genehop_genefoundry \
  --sample-id 51,53,76 "${common[@]}" --log-dir "$log_dir"
