#!/usr/bin/env bash
# Usage: scripts/cluster/fetch_logs.sh logs/cluster/<run-dir>
# Copies that cluster log dir to the same relative path in the local repo.
set -euo pipefail
cd "$(dirname "$0")/../.."
dir="${1:?usage: fetch_logs.sh logs/cluster/<run-dir>}"
dir="${dir%/}"
[[ "$dir" == logs/cluster/* && "$dir" != *..* ]] || { echo "log dir must be under logs/cluster/" >&2; exit 2; }
mkdir -p "$dir"
rsync -az --info=stats1 "${GFBENCH_REMOTE:?set GFBENCH_REMOTE, e.g. user@cluster:path/to/genefoundry-benchmark}/$dir/" "$dir/"
