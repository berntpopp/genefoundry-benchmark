#!/usr/bin/env bash
#SBATCH --job-name=gfb-setup
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=02:00:00
# One-time setup on a compute node: uv + locked Python 3.12 env + Ollama binary
# (OLLAMA_VERSION, default in env.sh; versions install side by side).
# Optional: MODELS="gemma4:31b qwen3.5:35b" pre-pulls models here (CPU node) so GPU
# jobs do not spend GPU time downloading. Safe to re-run.
set -euo pipefail
. "${GFBENCH_DIR:-$HOME/work/genefoundry-benchmark}/scripts/cluster/env.sh"
cd "$GFBENCH_DIR"
mkdir -p "$CLUSTER_DIR/bin" "$OLLAMA_MODELS"

if ! command -v uv >/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh |
    env UV_INSTALL_DIR="$CLUSTER_DIR/bin" UV_NO_MODIFY_PATH=1 sh
fi
uv --version
uv sync --python 3.12

if [[ ! -x "$OLLAMA_DIR/bin/ollama" ]]; then
  rel="https://github.com/ollama/ollama/releases/download/$OLLAMA_VERSION"
  tarball="$CLUSTER_DIR/ollama-linux-amd64.tar.zst"
  curl -fsSL --retry 3 -o "$tarball" "$rel/ollama-linux-amd64.tar.zst"
  # Verify against the release checksum file before unpacking.
  (cd "$CLUSTER_DIR" && curl -fsSL "$rel/sha256sum.txt" | grep ' \.\?/\?ollama-linux-amd64.tar.zst$' | sha256sum -c -)
  rm -rf "$OLLAMA_DIR.partial" && mkdir -p "$OLLAMA_DIR.partial"
  # No zstd binary on the nodes: decompress with the zstandard wheel via uv.
  uv run --no-project --with zstandard python -c \
    'import sys, zstandard; zstandard.ZstdDecompressor().copy_stream(sys.stdin.buffer, sys.stdout.buffer)' \
    <"$tarball" | tar -x -C "$OLLAMA_DIR.partial"
  mv "$OLLAMA_DIR.partial" "$OLLAMA_DIR"
  rm -f "$tarball"
fi
ollama --version
uv run inspect list tasks src/gfbench/tasks

if [[ -n "${MODELS:-}" ]]; then
  start_ollama "$CLUSTER_DIR/ollama-setup-serve-${SLURM_JOB_ID:-0}.log" # per job: concurrent setups must not share a log
  # Progress output is terminal noise in a batch log; details are in the serve log.
  for m in $MODELS; do
    ollama pull "$m" >/dev/null 2>&1 || { echo "pull failed: $m" >&2; exit 1; }
    echo "== $m"; ollama show "$m" | sed -n '/^  Model/,/^  Capabilities/p;/^  Capabilities/,/^$/p' # must list "tools"
  done
  ollama list
fi
echo "setup OK"
