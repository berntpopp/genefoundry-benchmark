# Experiments

One folder per experiment. This file is the registry: it says what exists, what is
current, and what has been superseded. Start here.

## Registry

| Experiment | Question | Protocol | Status | Card |
|---|---|---|---|---|
| 2026-07-26 MVP snapshot | Does the harness run end to end on a few models? | v1 | historical, do not cite | [snapshot](../docs/2026-07-26-live-benchmark-snapshot.md) |
| 2026-11-18 smoke panel | Which models and context sizes work at all? | v2 | superseded by phase 0 | [card](2026-11-18-smoke-panel/README.md) |
| 2026-11-19 phase 0 core | Does GeneFoundry improve accuracy over no tools, per model? How does web search compare? | v3 | closed; pre-fix fleet (router ≤ 0.13.11). Cite only as the before state | [card](2026-11-19-phase0-core/README.md) |
| 2026-11-19 expansion | Does the effect hold on larger, deterministic suites? | v3 | closed; pre-fix fleet, 4,096-token budget. Superseded by the final panel | [card](2026-11-19-expansion/README.md) |
| 2026-11-19 post-deploy | Did the fleet deploy raise accuracy, also on heldout items? Which pinned-tool mode is best? | v3 | closed; fleet before the identifier fixes. Mode comparison stands, accuracies superseded by the final panel | [card](2026-11-19-postdeploy/README.md) |
| 2026-11-20 final panel | On the fixed fleet: GeneFoundry vs no tools and vs two other servers, dev then held-out once | v3, 16k output budget | **current, cite this.** Hosted models and held-out done (2026-11-20); open models on cluster and local GPU still running, dev only | [card](2026-11-20-final/README.md) |
| 2026-11-20 identifier and discovery fixes | Why were tool arms near chance on the rare-disease suite, and do identifier/listing fixes change it? | v3 | final; diagnosis and local test. Production confirmation is in the final panel | [card](2026-11-20-identifier-fixes/README.md) |
| 2026-12 W4 minimum suite | Does GeneFoundry help across the workflow (sequence, names and builds, currency, sign-out) and not on a no-lookup control? | v3 | running; protocols registered, material withheld until it ends | [protocols](../docs/prereg/README.md) |
| 2026-11-19 search and reranker profile | Why does tool search return nothing for a quarter of queries? | router v0.12.5 search, not a benchmark protocol | final | [card](2026-11-19-search-rerank-profile/README.md) |
| 2026-11-19 reranker bake-off | Can a local or other hosted model replace Jev in tool search? | router search, not a benchmark protocol | running | [card](2026-11-19-reranker-bakeoff/README.md) |

Planned, not started: oracle-tool arm, independent-gold suite. Competitor arms
(ToolUniverse, MARRVEL-MCP) are part of phase 0 core.

## Rules

1. **One card per experiment.** `experiments/<date>-<slug>/README.md`, copied from
   [TEMPLATE.md](TEMPLATE.md). The card states the question and design *before* the
   runs, and lists every deviation afterwards.
2. **Results are regenerated, never edited.** `results/<where>_<model>/` holds
   `samples.csv`, `summary.json` and `manifest.json`, all written by
   `python -m gfbench.analysis`. The card gives the exact command.
3. **Nothing is deleted.** A run that turns out to be invalid moves to
   `logs/superseded-<reason>/` (raw) or `results/superseded/` (derived), and the card
   and the private logbook say why.
4. **Never pool across protocols or across the validity boundaries** listed in
   [protocols](../docs/protocols.md).
5. **Held-out traces stay unread** until tools and prompts are frozen. Only aggregates
   of the held-out half are reported.
6. **Raw logs are not in git** (`logs/`, about 130 MB and growing). The manifest
   records each log's SHA-256, harness commit and package versions so a result can be
   tied to its raw log.

How the system works and why: [reproducibility](../docs/reproducibility.md).
