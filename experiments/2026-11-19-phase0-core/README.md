# 2026-11-19 phase 0 core

**Status:** running. Rows marked final will not change; the rest are pending.
**Protocol:** v3 · **Gateway:** production router 0.10.8 (`gateway-version-baseline.json`)
**Minimum valid harness commit:** tool arm `9f91cca`, closed-book arm `cd129c4`,
deterministic scorers `d5a330b` (see [protocols](../../docs/protocols.md)).

## Question

Does live GeneFoundry access improve a model's accuracy on genetics questions compared
with the same model without tools (claim C1), across model families and sizes (C2)? A
web-search arm was added on 2026-11-19 to ask whether the gain is specific to GeneFoundry
(C3).

## Design

- **Suites:** the Ensembl-independent core. MARRVEL items 005–025 (21) and GeneHop items
  51–100, "Disease gene location" (50). Items that need the VEP backend (MARRVEL 000–004,
  GeneHop 1–50) are excluded while Ensembl REST is down; rerun them with the same flags
  when it returns.
- **Splits:** runs cover all 50 GeneHop items: 27 dev and 23 heldout. The tables give all
  50; per-split numbers come from `gfbench.analysis --split dev|heldout`. Heldout traces
  were not read (checked against the session's trace-reading commands); all results are
  on the same production router, so heldout here is the pre-deploy baseline. MARRVEL has
  no heldout half: every trace was read during tool debugging.
- **Arms:** `closed_book` (no tools, prompt says so), `genefoundry` (canonical MCP
  catalogue, submit tool), `web_search` (OpenRouter web plugin, no MCP; hosted models
  only).
- **Epochs and limits:** 3 epochs (frontier models 1); 40 messages, 300 s working time,
  4,096 output tokens, temperature 0.
- **Primary metric:** model-graded fact score, grader fixed by `GFBENCH_GRADER_MODEL`.
  Per-item mean over epochs, paired difference, percentile bootstrap 95% CI (10,000
  draws), exact McNemar.
- **Split:** all items are run. MARRVEL is entirely dev (all hand-inspected). GeneHop is
  52 dev and 48 heldout by question hash; heldout traces are not read.

## How to run

```bash
set -a; . .env; set +a
# hosted, two models at a time
scripts/run_phase0_hosted.sh logs/2026-11-19-phase0-hosted <provider/model> ...
EPOCHS=1 scripts/run_phase0_hosted.sh logs/2026-11-19-phase0-frontier <provider/model> ...
# web-search arm, into the same model directory
uv run inspect eval src/gfbench/tasks/marrvel.py@marrvel_web_search -T protocol=v3 \
  --model openrouter/<provider/model> -M strict_tools=false --epochs 3 \
  --sample-id "$(printf 'marrvel-%03d,' $(seq 5 25) | sed 's/,$//')" \
  --log-dir logs/2026-11-19-phase0-hosted/<provider_model>
# cluster: docs/cluster.md
```

## Runs

| Model | Where | Log dir | State |
|---|---|---|---|
| Claude Haiku 5.5 | OpenRouter | `logs/2026-11-19-phase0-hosted/anthropic_claude-haiku-5.5` | final, including web arm |
| GPT-6 Luna | OpenRouter | `…/openai_gpt-6-luna` | final, including web arm |
| DeepSeek V4.1 Flash | OpenRouter | `…/deepseek_deepseek-v4.1-flash-1017` | final |
| GLM 5.3 Flash, Gemma 4 31B, gpt-oss 20B, gpt-oss 120B | OpenRouter | `…/<model>` | running or queued |
| Claude Opus 5.5, GPT-6.2 Sol, Gemini 4 Carbon | OpenRouter, 1 epoch | `logs/2026-11-19-phase0-frontier/` | queued |
| Gemma 4 31B, 64k context | local RTX 5090 | `logs/2026-11-19-phase0-local5090/gemma4-31b-ctx64k` | final |
| gpt-oss 120B, 131k context | cluster H200 | `logs/cluster/phase0v3-gpt-oss-120b-h200x1-ctx131072` | final |
| Gemma 4 12B, 26B, 31B, 31B Q8; gpt-oss 20B; Qwen 3.5 122B; Nemotron 3 Super 120B | cluster | `logs/cluster/phase0v3-…` | running or queued |

## Results

The full, regenerated table for every finished run is [RESULTS.md](RESULTS.md)
(`uv run python scripts/summarise_experiment.py experiments/2026-11-19-phase0-core`).
The rows below are the 2026-11-19 morning snapshot.

Regenerate one directory with
`uv run python -m gfbench.analysis <log dir> --out experiments/2026-11-19-phase0-core/results/<where>_<model>`.

| Model | Suite | No tools | GeneFoundry | Difference (95% CI) | McNemar p |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | MARRVEL | 0.476 | 0.714 | +0.238 (+0.048, +0.444) | 0.22 |
| Claude Haiku 5.5 | GeneHop | 0.473 | 0.657 | +0.183 (+0.073, +0.300) | 0.013 |
| GPT-6 Luna | MARRVEL | 0.540 | 0.810 | +0.270 (+0.111, +0.460) | 0.031 |
| GPT-6 Luna | GeneHop | 0.623 | 0.767 | +0.143 (+0.020, +0.270) | 0.15 |
| DeepSeek V4.1 Flash | MARRVEL | 0.556 | 0.794 | +0.238 (+0.048, +0.429) | 0.12 |
| DeepSeek V4.1 Flash | GeneHop | 0.593 | 0.747 | +0.153 (+0.010, +0.293) | 0.45 |
| gpt-oss 120B (cluster) | MARRVEL | 0.508 | 0.778 | +0.270 (+0.079, +0.476) | 0.031 |
| gpt-oss 120B (cluster) | GeneHop | 0.407 | 0.680 | +0.273 (+0.137, +0.410) | 0.007 |
| Gemma 4 31B (local) | MARRVEL | 0.524 | 0.778 | +0.254 (−0.032, +0.524) | 0.23 |
| Gemma 4 31B (local) | GeneHop | 0.083 | 0.643 | +0.560 (+0.443, +0.673) | 1e-9 |

Web-search arm (3 epochs; no errors, blanks or limits):

| Model | Suite | No tools | Web search | GeneFoundry | GeneFoundry − web (95% CI) | McNemar p |
|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | MARRVEL | 0.476 | 0.603 | 0.714 | +0.111 (−0.143, +0.349) | 0.73 |
| Claude Haiku 5.5 | GeneHop | 0.473 | 0.820 | 0.657 | −0.163 (−0.277, −0.053) | 0.021 |
| GPT-6 Luna | MARRVEL | 0.540 | 0.889 | 0.810 | −0.079 (−0.254, +0.063) | 0.62 |
| GPT-6 Luna | GeneHop | 0.623 | 0.947 | 0.767 | −0.180 (−0.267, −0.103) | 0.004 |

**The web arm is contaminated by benchmark leakage and is not a fair competitor on these
suites.** GPT-6 Luna cites the benchmark's own answer file,
`huggingface.co/datasets/hjeong84/marrvel-mcp-benchmark-data`, in 6 of 63 MARRVEL samples
(items 005 and 016, all epochs) and repeats the gold wording. Most answers cite nothing,
so the true share is unknown and 6 is a lower bound. GeneHop's answers are a public file
in the GeneGPT repository. Treat the web numbers as an upper bound inflated by retrieval
of the answers.

Web search with benchmark-file hosts excluded (`web_search_blocked`: Exa engine, 11 code
and dataset hosts excluded, every cited source logged; 3 epochs):

| Model | Suite | No tools | Open web | Blocked web | GeneFoundry | GeneFoundry − blocked web (95% CI) |
|---|---|---|---|---|---|---|
| GPT-6 Luna | MARRVEL | 0.540 | 0.889 | 0.508 | 0.810 | +0.302 (+0.079, +0.524) |
| Claude Haiku 5.5 | MARRVEL | 0.476 | 0.603 | 0.460 | 0.714 | +0.254 (+0.048, +0.460) |
| GPT-6 Luna | GeneHop | 0.623 | 0.947 | 0.843 | 0.767 | −0.077 (−0.193, +0.033) |
| Claude Haiku 5.5 | GeneHop | 0.473 | 0.820 | 0.863 | 0.657 | −0.207 (−0.337, −0.080) |

No sample of the blocked arm cites a code or dataset host. On GeneHop 264 of 300 samples
cite omim.org. The open and blocked arms use different search engines (provider-native
against Exa), so their difference is block plus engine.

## Deviations and superseded runs

| When | What | Where the old runs are |
|---|---|---|
| 2026-11-19 02:00 | Tool list was re-fetched every agent turn, tripping the gateway rate limit; 85 s backoff charged to working time. Fixed in `b3a44bb` | `logs/superseded-pre-cache/` |
| 2026-11-19 02:30 | Rate-limited tool calls errored whole samples (20 of 63 for Haiku). Fixed in `9f91cca` | `logs/superseded-pre-retry/` |
| 2026-11-19 06:40 | Closed-book prompt said "use only the tools made available"; Gemma 4 31B returned 51 of 63 blank answers. Fixed in `cd129c4`; all closed-book arms rerun | `logs/superseded-closed-prompt/`, `results/superseded/` |
| 2026-11-19 07:45 | Deterministic scorers rejected fenced JSON. Fixed in `d5a330b`. The model-graded primary metric here is unaffected; the secondary exact-set and F1 columns of logs scored before that commit are not recomputed | — |
| 2026-11-19 | Cluster logs have no harness commit in their manifest: the cluster copy is rsynced without `.git`. The commit per job is in `run-metadata*/` inside each run dir | — |
| 2026-11-19 | Cluster Gemma jobs ran MARRVEL on `b3a44bb` and GeneHop on `9f91cca`; identical behaviour because the gateway rejected no call there | — |

## What we learned so far

- Every model gains from GeneFoundry on both suites. On MARRVEL all models reach
  0.71–0.81 with tools regardless of size.
- Gemma 4 31B knows almost no cytobands without tools (0.08) and reaches 0.64 with them;
  30 of 150 tool-arm samples hit the 40-message cap.
- **Web search scores above GeneFoundry on GeneHop for both models, but the web arm
  retrieves the benchmark's own answer file** (cited explicitly by GPT-6 Luna on
  MARRVEL). Public benchmarks cannot compare a tool against open web search. The
  comparison needs questions with fresh, independently derived gold (the planned GFQA
  suite) or a search arm that excludes the benchmark hosts.
- **With the answer files blocked, web search adds nothing on MARRVEL** (0.51 and 0.46,
  at or below no tools) and GeneFoundry is ahead by 0.25–0.30: the open-web MARRVEL
  score was the leak. **On GeneHop web search stays ahead or level** (0.84–0.86 against
  0.66–0.77) and it gets there through OMIM, which is where the gold comes from and
  which the fleet does not serve.
- The GeneFoundry failures traced against the web arm are real regardless: models do
  not reach the HGNC band, disease resolvers miss, and tool search returns nothing for a
  quarter of queries (router #303).
- The same dev items fail for every model (MARRVEL 009, 012–015, 020); each has a
  released, not yet deployed upstream fix. See
  [failure attribution](../../docs/2026-11-18-failure-attribution.md).
