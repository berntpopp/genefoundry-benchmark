#!/usr/bin/env bash
#SBATCH --job-name=gfb-local
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
# One self-contained job: serve MODEL with Ollama on this GPU node, run Inspect
# against it, record run metadata, stop the server. Submit with scripts/cluster/submit.sh
# (the GPU request itself must be on the sbatch command line: --gres=gpu:$GPU_TYPE:$GPU_COUNT).
#   MODEL                  Ollama tag, e.g. gemma4:31b                     (required)
#   INSPECT_ARGS           task specs and flags for `inspect eval`         (default: 4-task full run)
#   INSPECT_ARGS_2         optional second `inspect eval` in the same job (model loads once)
#   LOG_DIR                Inspect log dir, relative to the work dir       (default: logs/cluster/<model>-<jobid>)
#   OLLAMA_CONTEXT_LENGTH  context window in tokens                        (default: 65536)
#   OLLAMA_VERSION         installed Ollama release to serve with          (default: see env.sh)
#   GFBENCH_COMPETITOR_NAME / GFBENCH_COMPETITOR_COMMAND  passed through for the *_competitor tasks
#   RUN_TAG                suffix for job log and run-metadata when adding evals to an existing LOG_DIR
#   COMPETITOR_PIP_PACKAGE  install this package on node-local disk; GFBENCH_COMPETITOR_COMMAND is then
#                           '<binary> <args>' relative to that venv's bin/ (exit 6 if start > COMPETITOR_MAX_START_MS)
#   REQUIRE_NO_LIMITS=1    smoke gate, exit 7 if any sample hit a limit
#   REQUIRE_TOOL_CALLS=N   exit 5 unless N live samples made a tool call beyond submit (smoke gate)
#   REQUIRE_ENSEMBL=1      exit 0 with "skipped: Ensembl down" unless rest.ensembl.org answers
#   GPU_TYPE, GPU_COUNT    recorded as metadata; GPU_COUNT is checked against the allocation
set -euo pipefail
set +x # never trace: this script loads credentials
umask 077 # logs are private to the user
: "${MODEL:?set MODEL, e.g. gemma4:31b}"
. "${GFBENCH_DIR:-$HOME/work/genefoundry-benchmark}/scripts/cluster/env.sh"
cd "$GFBENCH_DIR"

# Optional pre-flight: five MARRVEL items need Ensembl VEP; skip the whole run if it is down.
if [[ "${REQUIRE_ENSEMBL:-0}" == 1 ]] &&
  ! curl -fsS -m 20 -H 'Accept: application/json' https://rest.ensembl.org/info/ping | grep -q '"ping": *1'; then
  echo "skipped: Ensembl down (https://rest.ensembl.org/info/ping did not answer ping=1); nothing was loaded or run"
  exit 0
fi

INSPECT_ARGS="${INSPECT_ARGS:-src/gfbench/tasks/marrvel.py@marrvel_closed_book src/gfbench/tasks/marrvel.py@marrvel_genefoundry src/gfbench/tasks/genehop.py@genehop_closed_book src/gfbench/tasks/genehop.py@genehop_genefoundry -T protocol=v2 --epochs 1 --max-samples 1 --max-connections 1 --adaptive-connections false --retry-on-error=2}"
LOG_DIR="${LOG_DIR:-logs/cluster/${MODEL//[^A-Za-z0-9.]/-}-$SLURM_JOB_ID}"
# RUN_TAG keeps a second job's log and metadata apart when it adds evals to an existing run dir.
tag="${RUN_TAG:+-$RUN_TAG}"
META="$LOG_DIR/run-metadata$tag"
mkdir -p "$META"
touch "$META/.start" # the leak check below only dumps evals written after this
echo "job $SLURM_JOB_ID logging to $GFBENCH_DIR/$LOG_DIR/job$tag.log"
exec >"$LOG_DIR/job$tag.log" 2>&1

# One Ollama slot per Inspect connection; each slot gets the full context window,
# so GPU memory for context scales with OLLAMA_NUM_PARALLEL.
parallel=$(sed -n 's/.*--max-connections[ =]\([0-9][0-9]*\).*/\1/p' <<<"$INSPECT_ARGS")
export OLLAMA_NUM_PARALLEL="${parallel:-1}"
export OLLAMA_CONTEXT_LENGTH="${OLLAMA_CONTEXT_LENGTH:-65536}"
export OLLAMA_KEEP_ALIVE=-1 OLLAMA_MAX_LOADED_MODELS=1

gpus=$(nvidia-smi --query-gpu=index --format=csv,noheader | wc -l)
[[ "$gpus" == "${GPU_COUNT:-$gpus}" ]] || { echo "allocated $gpus GPU(s), GPU_COUNT=$GPU_COUNT" >&2; exit 2; }
nvidia-smi >"$META/nvidia-smi.txt"
nvidia-smi --query-gpu=timestamp,index,name,memory.used,memory.total,utilization.gpu \
  --format=csv -l 10 >"$META/gpu-usage.csv" &
SMI_PID=$!

# Competitor MCP server: install once onto node-local disk and start it from there. Through uvx
# on a network file system one start took 65 s, and the server starts per sample inside sample working time.
if [[ -n "${COMPETITOR_GIT_URL:-}" ]]; then
  # Git-hosted competitor: clone at a pinned commit onto node-local disk, uv sync its core deps,
  # and expand {dir} in GFBENCH_COMPETITOR_COMMAND to the clone.
  COMPETITOR_DIR=$(mktemp -d /tmp/gfb-competitor.XXXXXX)
  git clone -q "$COMPETITOR_GIT_URL" "$COMPETITOR_DIR/src"
  git -C "$COMPETITOR_DIR/src" checkout -q "${COMPETITOR_GIT_COMMIT:?set COMPETITOR_GIT_COMMIT}"
  (cd "$COMPETITOR_DIR/src" && env -u UV_FROZEN uv sync -q --python 3.12)
  export GFBENCH_COMPETITOR_COMMAND="${GFBENCH_COMPETITOR_COMMAND//\{dir\}/$COMPETITOR_DIR/src}"
  # ponytail: start-up gate here times an import of the server module's deps, not an MCP handshake
  for _ in 1 2; do
    t0=$(date +%s%N); "${GFBENCH_COMPETITOR_COMMAND%% *}" -c "import mcp" >/dev/null 2>&1 || true
    start_ms=$((($(date +%s%N) - t0) / 1000000))
  done
  echo "COMPETITOR_WARM_START_MS=$start_ms" >"$META/competitor.env"
  if ((start_ms > ${COMPETITOR_MAX_START_MS:-10000})); then
    echo "held: competitor start takes ${start_ms} ms" >&2; rm -rf "$COMPETITOR_DIR"; exit 6
  fi
elif [[ -n "${COMPETITOR_PIP_PACKAGE:-}" ]]; then
  COMPETITOR_DIR=$(mktemp -d /tmp/gfb-competitor.XXXXXX)
  uv venv -q --python 3.12 "$COMPETITOR_DIR/venv"
  uv pip install -q --python "$COMPETITOR_DIR/venv/bin/python" "$COMPETITOR_PIP_PACKAGE"
  export GFBENCH_COMPETITOR_COMMAND="$COMPETITOR_DIR/venv/bin/$GFBENCH_COMPETITOR_COMMAND"
  # ponytail: start time is measured with `<binary> --help`; use a real MCP handshake if a server lacks --help
  for _ in 1 2; do
    t0=$(date +%s%N); "${GFBENCH_COMPETITOR_COMMAND%% *}" --help >/dev/null 2>&1
    start_ms=$((($(date +%s%N) - t0) / 1000000))
  done
  echo "COMPETITOR_WARM_START_MS=$start_ms" >"$META/competitor.env"
  if ((start_ms > ${COMPETITOR_MAX_START_MS:-10000})); then
    echo "held: competitor server warm start takes ${start_ms} ms (limit ${COMPETITOR_MAX_START_MS:-10000}); the arm would be distorted" >&2
    rm -rf "$COMPETITOR_DIR"; exit 6
  fi
fi

start_ollama "$META/ollama-serve.log"
trap 'kill "$SMI_PID" 2>/dev/null || true; stop_ollama; rm -rf "${COMPETITOR_DIR:-/nonexistent}"' EXIT
ollama show "$MODEL" >/dev/null 2>&1 || ollama pull "$MODEL" >/dev/null 2>&1 ||
  { echo "pull failed: $MODEL (see $META/ollama-serve.log)" >&2; exit 1; }
ollama --version >"$META/ollama-version.txt"
ollama show "$MODEL" >"$META/ollama-show.txt"
ollama list >"$META/ollama-list.txt"
cat >"$META/run.env" <<META_EOF
MODEL=$MODEL
MODEL_DIGEST=$(ollama list | awk -v m="$MODEL" '$1==m{print $2}')
GPU_TYPE=${GPU_TYPE:-unset}
GPU_COUNT=$gpus
OLLAMA_VERSION=$OLLAMA_VERSION
OLLAMA_CONTEXT_LENGTH=$OLLAMA_CONTEXT_LENGTH
OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL
INSPECT_ARGS=$INSPECT_ARGS
INSPECT_ARGS_2=${INSPECT_ARGS_2:-}
INSPECT_ARGS_3=${INSPECT_ARGS_3:-}
INSPECT_ARGS_4=${INSPECT_ARGS_4:-}
GFBENCH_COMPETITOR_NAME=${GFBENCH_COMPETITOR_NAME:-}
GFBENCH_COMPETITOR_COMMAND=${GFBENCH_COMPETITOR_COMMAND:-}
SLURM_JOB_ID=$SLURM_JOB_ID
NODE=$(hostname -s)
STARTED=$(date -Is)
META_EOF

# Credentials are loaded only now, after the server started, and only into this shell.
set -a; . "${GFBENCH_ENV_FILE:-.env}"; set +a
echo "GFBENCH_GRADER_MODEL=${GFBENCH_GRADER_MODEL:-}" >>"$META/run.env"

# Load the model now and fail fast if it is not fully on the GPU (do not find out after hours).
t0=$(date +%s)
curl -fsS -m 1800 "http://$OLLAMA_HOST/api/generate" -d "{\"model\": \"$MODEL\"}" >/dev/null
echo "MODEL_LOAD_SECONDS=$(($(date +%s) - t0))" >>"$META/run.env"
ollama ps >"$META/ollama-ps.txt" 2>&1 || true # loaded size, CPU/GPU split, context
if ! grep -q '100% GPU' "$META/ollama-ps.txt"; then
  echo "model is not fully on the GPU (see $META/ollama-ps.txt): lower OLLAMA_CONTEXT_LENGTH or raise GPU_COUNT" >&2
  exit 4
fi

rc=0
# INSPECT_ARGS_2..4 (optional) are further evals in the same job, so the model loads once.
for args in "$INSPECT_ARGS" "${INSPECT_ARGS_2:-}" "${INSPECT_ARGS_3:-}" "${INSPECT_ARGS_4:-}"; do
  [[ -n "$args" ]] || continue
  # shellcheck disable=SC2086  # the args are a flag list by contract
  uv run inspect eval $args --model "ollama/$MODEL" --log-dir "$LOG_DIR" --display plain || rc=$?
done

# Optional smoke gates, from the aggregate table only.
if [[ -n "${REQUIRE_TOOL_CALLS:-}${REQUIRE_NO_LIMITS:-}" ]]; then
  uv run python -m gfbench.analysis "$LOG_DIR" --out "$LOG_DIR/analysis" >/dev/null 2>&1 || true
  col() { awk -F, -v want="$1" 'NR==1{for(i=1;i<=NF;i++){if($i=="condition")c=i;if($i=="tool_calls")t=i;if($i=="limit")l=i}} NR>1&&want=="tools"&&$c=="genefoundry"&&$t>=2{n++} NR>1&&want=="limits"&&$l!=""{n++} END{print n+0}' "$LOG_DIR/analysis/samples.csv" 2>/dev/null || echo 0; }
  if [[ -n "${REQUIRE_TOOL_CALLS:-}" ]] && (($(col tools) < REQUIRE_TOOL_CALLS)); then
    echo "no tool use on Ollama: only $(col tools) live sample(s) made a real tool call, need $REQUIRE_TOOL_CALLS" >&2
    [[ "$rc" == 0 ]] && rc=5
  fi
  if [[ -n "${REQUIRE_NO_LIMITS:-}" ]] && (($(col limits) > 0)); then
    echo "smoke gate: $(col limits) sample(s) hit a limit" >&2
    [[ "$rc" == 0 ]] && rc=7
  fi
fi

kill "$SMI_PID" 2>/dev/null || true
echo "FINISHED=$(date -Is)" >>"$META/run.env"
echo "PEAK_GPU_MEMORY_MIB=$(awk -F', ' 'NR>1{v=$4+0; if(v>m[$2])m[$2]=v} END{for(i in m)s=s" gpu"i":"m[i]; print s}' "$META/gpu-usage.csv")" >>"$META/run.env"

# Self-check: no credential value may appear in any file of this run. Inspect logs
# are compressed, so they are dumped to JSON for the check. Values travel via a pipe only.
# Only this job's evals are dumped: dumping every old eval of a shared folder held the GPU for hours.
# Only non-empty KEY/SECRET/TOKEN values count (an empty pattern would match everything).
secrets() { grep -E '^[A-Z0-9_]*(KEY|SECRET|TOKEN)[A-Z0-9_]*=.' "${GFBENCH_ENV_FILE:-.env}" | cut -d= -f2- | tr -d "\"'" | grep . || true; }
leaked=$(
  grep -rIlFf <(secrets) "$LOG_DIR" --include='*.log' --include='*.txt' --include='*.env' --include='*.csv'
  for f in "$LOG_DIR"/*.eval; do
    # no grep -q: an early exit would SIGPIPE the dump and pipefail would hide the hit
    [[ "$f" -nt "$META/.start" ]] && uv run inspect log dump "$f" 2>/dev/null | grep -cFf <(secrets) >/dev/null && echo "$f"
  done
) || true
if [[ -n "$leaked" ]]; then
  printf 'SECRET LEAK: a credential value from .env is stored in:\n%s\n' "$leaked" >&2
  [[ "$rc" == 0 ]] && rc=3
fi
echo "inspect exit code: $rc"
exit "$rc"
