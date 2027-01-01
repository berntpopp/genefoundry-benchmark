#!/usr/bin/env bash
# Copy the repo to the cluster work dir. Never copies .env, .git, .venv or logs,
# and never deletes anything remote (.cluster/, logs/ and .env stay untouched).
set -euo pipefail
cd "$(dirname "$0")/../.."
rsync -az --info=stats1 \
  --exclude=.git --exclude=.venv --exclude=.worktrees --exclude=logs --exclude='.env' \
  --exclude='__pycache__' --exclude='.*_cache' --exclude=.benchmarks --exclude=.inspect_ai \
  ./ "${GFBENCH_REMOTE:?set GFBENCH_REMOTE, e.g. user@cluster:path/to/genefoundry-benchmark}/"
