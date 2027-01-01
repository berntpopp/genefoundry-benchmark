# Running the benchmark

[benchmark.toml](../benchmark.toml) defines the suites, models, arms and limits.

```bash
uv run python scripts/benchmark.py run --model haiku --suite "gene facts"            # print only
uv run python scripts/benchmark.py run --model haiku --suite "gene facts" --execute  # run, costs money
uv run python scripts/benchmark.py report                                            # README.md and figures
```

`--model`, `--suite` and `--arm` match part of a name. Runs use the development half unless you add
`--split heldout`. The rest of this page covers credentials, single tasks and reading logs.
Use protocol v3 for new runs; the v1 commands below are kept for the July 2026 snapshot.

## Updating the published results

1. Put the new `summary.json` under the folder named in `[report]` of `benchmark.toml`, or edit the config.
2. Change wording in `docs/README.template.md`, never in `README.md`.
3. Push to `main`: the Results workflow rebuilds `README.md` and the figures.
4. Raise the version in `pyproject.toml` and `CITATION.cff`, then push the tag `v<version>` for a release.

## Setup

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). Install the locked runtime
and development dependencies:

```bash
uv sync --group dev
```

If using the ignored local `.env` file, export its assignments before running
Inspect (plain `source .env` does not export them to child processes):

```bash
set -a; . .env; set +a
```

Set the evaluated-model identifier before any evaluation. Set the independent
grader model as well; both suites use it for factual scoring:

```bash
export GFBENCH_EVAL_MODEL="<provider/model>"
export GFBENCH_GRADER_MODEL="<provider/model>"
```

`GFBENCH_EVAL_MODEL` selects the model evaluated in every task. The
independent `GFBENCH_GRADER_MODEL` is required for both suites and should be
kept fixed when comparing conditions. Configure the selected model provider's
credentials locally according to Inspect AI and provider requirements; do not
commit them. For OpenRouter, use Inspect's native `openrouter` provider:

```bash
export OPENROUTER_API_KEY="<local OpenRouter API key>"
export GFBENCH_EVAL_MODEL="openrouter/anthropic/claude-sonnet-5"
export GFBENCH_GRADER_MODEL="openrouter/anthropic/claude-sonnet-5"
```

Choose a model that advertises both tool calling and structured-output support.
Both suites require a strict JSON-object answer contract with an `answers`
array; this prevents an otherwise-valid reasoning trace from becoming a blank
final answer. The evaluator and grader must be explicit and recorded
independently.

Every evaluator call has a fixed 4,096-token output budget (including provider
reasoning tokens where the provider charges or reports them), ten agent turns,
twenty messages, and a 120-second sample limit. The budget is deliberately
fixed across providers and conditions: it was smoke-calibrated to allow current
reasoning models to emit a final answer, while the turn and time limits bound
tool-loop cost. Record any command-line override as a distinct protocol.

For unattended, repeatable live evaluations, set the dedicated GeneFoundry
service-account credentials in an ignored local environment file:

```bash
export GENEFOUNDRY_M2M_CLIENT_ID="gfbench"
export GENEFOUNDRY_M2M_CLIENT_SECRET="<service-account secret>"
```

The benchmark exchanges those credentials for a short-lived bearer token only
in memory at each sample's direct MCP tool-discovery boundary. This prevents a
long evaluation from crossing a token-expiry boundary. It never writes,
prints, serializes, or records that token. A pre-minted
`GENEFOUNDRY_BENCH_TOKEN` remains a one-off fallback only when the service
account variables are absent; never put either credential or token in a
repository file, command argument, metadata, or log.

The default MCP endpoint is `https://genefoundry.org/mcp`. Override it only
when needed:

```bash
export GENEFOUNDRY_MCP_URL="https://genefoundry.org/mcp"
```

When neither a static token nor both service-account variables are available,
the live smoke test and full four-task run remain pending; closed-book work can
still run. Never print a credential or token to verify it—check only whether
the environment variables are present.

## Offline checks

Run all of these before evaluating a model:

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run inspect list tasks src/gfbench/tasks
```

The pull-request CI workflow runs exactly these offline checks after a frozen
development-dependency sync. It does not load model, provider, GeneFoundry, log, or benchmark-data
credentials and does not run an evaluation. CodeQL and dependency review run
only while the repository is public or GitHub Advanced Security is enabled.

## Smoke tests

Run the two-sample closed-book GeneHop smoke test after model credentials are
configured:

```bash
uv run inspect eval \
  src/gfbench/tasks/genehop.py@genehop_closed_book \
  --model "$GFBENCH_EVAL_MODEL" --limit 2 --epochs 1 \
  --log-dir logs/smoke-closed
```

If a static token or the service-account credentials are present, run the
two-sample live GeneFoundry smoke test:

```bash
uv run inspect eval \
  src/gfbench/tasks/genehop.py@genehop_genefoundry \
  --model "$GFBENCH_EVAL_MODEL" --limit 2 --epochs 1 \
  --max-samples 1 --max-connections 1 --adaptive-connections false --retry-on-error=2 \
  --log-dir logs/smoke-live
```

For the live smoke, authentication must succeed, MCP tools must load, and both
samples must complete. An authentication or MCP-initialization error invalidates
that live run; it is not a model score. Do not run the full comparison until
both smoke tests have passed.

## Full matched evaluation

After both smokes pass and the live token is available, run all four tasks with
the same evaluated model:

```bash
uv run inspect eval \
  src/gfbench/tasks/marrvel.py@marrvel_closed_book \
  src/gfbench/tasks/marrvel.py@marrvel_genefoundry \
  src/gfbench/tasks/genehop.py@genehop_closed_book \
  src/gfbench/tasks/genehop.py@genehop_genefoundry \
  --model "$GFBENCH_EVAL_MODEL" --epochs 1 \
  --max-samples 1 --max-connections 1 --adaptive-connections false --retry-on-error=2 \
  --log-dir logs/full
```

Inspect all recorded runs with:

```bash
uv run inspect view --log-dir logs
```

## Reading results

Inspect logs under `logs/` are the source of truth. In the viewer, check each
run's exact evaluated-model and grader-model identifiers, configuration,
per-sample response, tool trace, errors, score, token use, elapsed time, and
reported cost.

For each suite, report the closed-book score, the GeneFoundry-enabled score,
and the enabled-minus-closed-book delta:

```text
delta = enabled score - closed-book score
```

Compare only matched conditions within a suite. MARRVEL uses an independent
model-graded factual score. GeneHop reports three complementary signals:
strict exact-set accuracy, deterministic normalized token-F1, and an
independent rubric grade (`C`, `P`, or `I`) that accepts semantic equivalents
but does not reward verbosity or tool narration. Treat the rubric score as the
primary GeneHop outcome, keep its model fixed across conditions, and report the
three signals separately. Report grader failures separately from scored
samples, and do not treat tool/backend errors, token use, latency, or cost as
hidden score improvements. Provider-reported cost can be absent for local
models; report that as unavailable rather than inventing a GPU cost.

## Protocol v2 and paired statistics

The commands above run protocol v1 (July 2026). Add `-T protocol=v2` to any task to
submit the answer through a tool instead of a provider-enforced JSON schema, with a
300-second working-time limit and 40 messages. v2 runs on providers that reject the v1
schema (Google) and, with `-M strict_tools=false`, on OpenAI.

Use `-T protocol=v3` for new runs. It keeps the v2 tool arm and gives the closed-book
arm no tools at all: under v2 the closed-book arm still carried the submit tool, and
local models invented data tools until they hit the limit, which depressed the
baseline. Never pool results across protocols.

Summarise any set of log directories into `samples.csv` and `summary.json` with the
paired enabled-minus-closed delta, a bootstrap 95% interval, an exact McNemar test,
and per-arm limit, blank-answer, tool-error, token and latency rates:

```bash
uv run python -m gfbench.analysis logs/<run> --out experiments/<id>/results/<where>_<model>
```

Each result directory also gets a `manifest.json` with the hash, harness commit and
package versions of every log it was built from.
