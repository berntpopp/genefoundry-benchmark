#!/usr/bin/env bash
# Phase 0, Ensembl-independent core: MARRVEL 005-025 and GeneHop disease-gene-location,
# both arms, protocol v2, 3 epochs, hosted models via OpenRouter, 2 models at a time (shared per-IP gateway rate limit).
#   [EPOCHS=3] scripts/run_phase0_hosted.sh LOG_DIR MODEL [MODEL ...]   (needs .env exported)
# ponytail: VEP-backed items (MARRVEL 000-004, GeneHop SNP function) are left out while
# Ensembl REST is down; rerun them with the same flags once it is back.
set -euo pipefail
log_dir=$1; shift
marrvel_ids=$(printf 'marrvel-%03d,' $(seq 5 25)); genehop_ids=$(seq -s, 51 100)
run_model() {
  local m=$1 dir="$log_dir/${1//\//_}"
  local common=(-T protocol=v3 --model "openrouter/$m" -M strict_tools=false --epochs "${EPOCHS:-3}" --max-samples 1
    --max-connections 1 --max-tasks 1 --adaptive-connections false --retry-on-error=3 --max-retries 5
    --no-fail-on-error --display none --log-dir "$dir")
  uv run --no-sync inspect eval src/gfbench/tasks/marrvel.py@marrvel_closed_book src/gfbench/tasks/marrvel.py@marrvel_genefoundry \
    --sample-id "${marrvel_ids%,}" "${common[@]}" || echo "FAILED marrvel $m"
  uv run --no-sync inspect eval src/gfbench/tasks/genehop.py@genehop_closed_book src/gfbench/tasks/genehop.py@genehop_genefoundry \
    --sample-id "$genehop_ids" "${common[@]}" || echo "FAILED genehop $m"
  echo "DONE $m"
}
export -f run_model; export log_dir marrvel_ids genehop_ids EPOCHS
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'run_model "$1"' _ {}
# --max-retries: Inspect's default is unlimited with a 30-minute backoff; one request a
# provider always rejects (gpt-oss 20B, 502) stalled a run for an hour on 2026-11-19.
echo "analyse each model dir into experiments/<id>/results/hosted_<model> (see the experiment card)"
