#!/usr/bin/env bash
# Submit ONE self-contained Slurm job for one locally served model.
# Usage: MODEL=gemma4:31b GPU_TYPE=l40 [GPU_COUNT=1] [INSPECT_ARGS='...'] [INSPECT_ARGS_2='...'] [LOG_DIR=logs/cluster/x]
#        [OLLAMA_CONTEXT_LENGTH=65536] [OLLAMA_VERSION=v0.40.13] [REQUIRE_ENSEMBL=1] [TIME=04:00:00] scripts/cluster/submit.sh
#        [SBATCH_ARGS='--dependency=afterany:123'] extra sbatch options
#        [GFBENCH_COMPETITOR_NAME=... GFBENCH_COMPETITOR_COMMAND='...'] for the *_competitor tasks
# Only hands the job to Slurm (ssh + sbatch); prints the job id.
set -euo pipefail
: "${MODEL:?set MODEL, e.g. gemma4:31b}" "${GPU_TYPE:?set GPU_TYPE: tesla|l40|a40|h200}"
GPU_COUNT="${GPU_COUNT:-1}"
vars=()
rdir="${GFBENCH_REMOTE_DIR:?set GFBENCH_REMOTE_DIR, the work dir on the cluster}"
for v in GFBENCH_DIR GFBENCH_SCRATCH GFBENCH_ENV_FILE GFBENCH_SKILL_FILE GFBENCH_SKILL_TAG GFBENCH_BLOCKED_TOOL_PREFIXES GFBENCH_W4_SEALED_DIR GFBENCH_PROVIDER_ORDER MODEL GPU_TYPE GPU_COUNT INSPECT_ARGS INSPECT_ARGS_2 INSPECT_ARGS_3 INSPECT_ARGS_4 LOG_DIR OLLAMA_CONTEXT_LENGTH OLLAMA_VERSION REQUIRE_ENSEMBL REQUIRE_TOOL_CALLS RUN_TAG \
  GFBENCH_COMPETITOR_NAME GFBENCH_COMPETITOR_COMMAND COMPETITOR_PIP_PACKAGE COMPETITOR_GIT_URL COMPETITOR_GIT_COMMIT COMPETITOR_MAX_START_MS \
  REQUIRE_NO_LIMITS GFBENCH_MAX_TOKENS GFBENCH_SKILLS_MODE GFBENCH_PUSH_FILE GFBENCH_PUSH_TOOLS GFBENCH_PUSH_TAG GFBENCH_LOCAL_SKILLS_DIR GFBENCH_LOCAL_SKILLS_STYLE GFBENCH_LOCAL_SKILLS_DESC GFBENCH_DESC_SUFFIX_TOOL GFBENCH_DESC_SUFFIX_FILE GFBENCH_ARM_TAG; do
  [[ -v $v ]] && vars+=("$v=${!v}")
done
# Variables travel in the job environment (sbatch exports it by default); %q keeps
# INSPECT_ARGS intact through the remote shell. No secret is passed here.
ssh "${GFBENCH_HOST:?set GFBENCH_HOST, the ssh host of the cluster}" "$(printf '%q ' env "${vars[@]}" sbatch --parsable \
  -D "$rdir" --gres="gpu:$GPU_TYPE:$GPU_COUNT" --time="${TIME:-04:00:00}" ${GFBENCH_SBATCH_DEFAULTS:-} ${SBATCH_ARGS:-} \
  --job-name="gfb-${MODEL//[^A-Za-z0-9.]/-}" "$rdir/scripts/cluster/run_local_model.sbatch")"
