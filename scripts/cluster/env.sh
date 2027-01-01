# Shared by the cluster batch scripts (sourced, not executed). Everything that is
# not the repo itself lives under .cluster/ in the work dir (never in $HOME).
GFBENCH_DIR="${GFBENCH_DIR:-$HOME/work/genefoundry-benchmark}"
CLUSTER_DIR="$GFBENCH_DIR/.cluster"
# Ollama releases are installed side by side; a run picks one with OLLAMA_VERSION.
# v0.40.13 matches the local workstation. conda-forge only has up to 0.32.15, so the
# official release tarball is used. With v0.40.x use -T protocol=v2 (docs/cluster.md).
OLLAMA_VERSION="${OLLAMA_VERSION:-v0.40.13}"
OLLAMA_DIR="$CLUSTER_DIR/ollama-$OLLAMA_VERSION"
export PATH="$CLUSTER_DIR/bin:$OLLAMA_DIR/bin:$PATH"
# Big, re-creatable data goes to scratch: work space is often under quota.
# Scratch is purged periodically; run jobs re-pull a missing model automatically.
SCRATCH_DIR="${GFBENCH_SCRATCH:-$HOME/scratch/genefoundry-benchmark}"
export UV_CACHE_DIR="$SCRATCH_DIR/uv-cache"
export UV_PYTHON_INSTALL_DIR="$CLUSTER_DIR/uv-python"
export UV_FROZEN=1 # always run exactly uv.lock
# Inspect retries a failed model call forever by default (backoff up to 30 min). Ollama
# answers a malformed gpt-oss (harmony) generation with HTTP 500 every time at temperature 0,
# which stalled a job for over an hour. Cap it: the sample then errors and the run goes on.
export INSPECT_EVAL_MAX_RETRIES="${INSPECT_EVAL_MAX_RETRIES:-3}"
export OLLAMA_MODELS="${OLLAMA_MODELS:-$SCRATCH_DIR/ollama-models}"

# start_ollama <server-log>: serve on a free localhost port, wait until ready.
# Call this BEFORE loading .env so the server process never holds the secrets.
start_ollama() {
  local port
  port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
  export OLLAMA_HOST="127.0.0.1:$port"
  export OLLAMA_BASE_URL="http://$OLLAMA_HOST/v1" # read by Inspect's ollama provider
  ollama serve >"$1" 2>&1 &
  OLLAMA_PID=$!
  trap stop_ollama EXIT
  for _ in $(seq 60); do
    curl -fsS "http://$OLLAMA_HOST/api/version" >/dev/null 2>&1 && return 0
    kill -0 "$OLLAMA_PID" 2>/dev/null || break
    sleep 2
  done
  echo "ollama serve did not become ready; see $1" >&2
  return 1
}

stop_ollama() {
  [[ -n "${OLLAMA_PID:-}" ]] || return 0
  # || true: wait returns the killed server's status; under set -e inside the EXIT
  # trap that would replace a successful run's exit code and mark the job FAILED
  kill "$OLLAMA_PID" 2>/dev/null && wait "$OLLAMA_PID" 2>/dev/null || true
  OLLAMA_PID=
  return 0
}

# Some cluster resolvers take 5 s per lookup, which equals the HTTP client's connect timeout, so every
# call through the proxy (grader, GeneFoundry) timed out on 2026-11-22. Resolve the proxy host once per job.
_ph=$(sed -E 's#^[a-z]+://##; s#[:/].*##' <<<"${https_proxy:-}")
if [[ "$_ph" =~ [a-zA-Z] ]] && _pip=$(getent hosts "$_ph" | awk '{print $1; exit}') && [ -n "$_pip" ]; then
  for _v in http_proxy https_proxy HTTP_PROXY HTTPS_PROXY; do
    [ -n "${!_v:-}" ] && export "$_v=${!_v/$_ph/$_pip}"
  done
fi

# Three jobs died with a bus error (exit code 135) on 2026-11-22 without a trace; print the Python stack next time.
export PYTHONFAULTHANDLER=1

# Cause of the bus errors: Inspect keeps its sample buffer (SQLite, memory-mapped) under ~/.local/share,
# which is NFS and shared by every running job. Keep it on node-local disk, one folder per job.
[ -n "${SLURM_JOB_ID:-}" ] && export XDG_DATA_HOME="${TMPDIR:-/tmp}/gfb-data-$SLURM_JOB_ID" && mkdir -p "$XDG_DATA_HOME"
