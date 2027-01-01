# 2026-11-20 identifier and discovery fixes (rare-disease suite)

Status: **interim**. Fixed stack tested locally on released builds; production numbers
follow the fleet deploy. Dev items only.

## Question

On the rare-disease suite (patient HPO terms + candidate genes as Ensembl ids → causal
gene), tool arms sat near chance. Why, and do fixes to identifier handling and tool
listing change it?

## Design (written before the runs)

Deviation: this card was written after the first runs. The diagnosis came first (trace
analysis of 75 dev samples), then fixes, then tests; nothing here was pre-registered
except the scorer evaluation (see hpo-link PR 131, whose settings and ship rule were
written into the harness before any result).

- Items: the 25 dev items of `rare_core` (`-T split=dev`). Held-out items were not run
  after the dev-only rule (2026-11-19) and not read at any time.
- Arms: closed book; GeneFoundry on production (router 0.13.11); two competitor servers;
  GeneFoundry "fixed" = local stack of released hpo-link 0.11.0 and hgnc-link 2.5.0 behind
  router PR 342 (pins `hpo_score_genes_for_phenotypes` and `hgnc_resolve_symbols_batch`).
- Models: gpt-oss 120B, Claude Haiku 5.5. Protocol v3, 40-message cap, 3 passes unless
  stated.
- Statistics: per-item means, paired bootstrap 95% CI (`paired_stats`).

## How to run

`scratchpad` scripts were used for the local stack; the equivalent is: start hpo-link
v0.11.0 and hgnc-link v2.5.0 locally, start the router from PR 342 with
`GF_HPO_URL`/`GF_HGNC_URL`, `GF_AUTH_MODE=none`, `GF_DRIFT_MODE=off`, then
`GENEFOUNDRY_MCP_URL=http://127.0.0.1:8341/mcp GENEFOUNDRY_BENCH_TOKEN=x inspect eval
src/gfbench/tasks/rare.py@rare_genefoundry -T protocol=v3 -T split=dev`.
Production and competitor arms: `SUITES=rare scripts/run_hosted_postdeploy.sh` and the
cluster `rare_competitor` jobs.

## Runs

| Logs | Content |
|---|---|
| `logs/2026-11-20-integration-release/` | fixed stack, released builds, both models, 3 passes |
| `logs/2026-11-20-integration-local/`, `-batchptr/` | fix branches; batch-pointer experiment |
| `logs/2026-11-19-postdeploy-hosted/anthropic_claude-haiku-5.5/*rare*` | Haiku, production and competitors, 1 pass |
| `logs/2026-11-20-cluster-rare-gpt-oss-120b/` | gpt-oss 120B, production and competitors, 3 passes (copied from the cluster) |
| `logs/superseded-integration-drift/` | invalid: router listed 3 tools (drift quarantine) |

## Results

Accuracy on 25 dev items; no unscored samples in any arm.

| Arm | gpt-oss 120B | at the cap | Haiku 5.5 | at the cap |
|---|---|---|---|---|
| Closed book | .07 | 0% | .32 | 0% |
| ToolUniverse | .09 | 44% | .56 | 12% |
| MARRVEL-MCP | .11 | 75% | .48 | 0% |
| GeneFoundry, production | .20 | 52% | .48 | 8% |
| GeneFoundry, fixed (local) | **.81** | 0% | **.81** | 0% |

Paired differences, fixed minus:

| Contrast | gpt-oss 120B | Haiku 5.5 |
|---|---|---|
| production GeneFoundry | +.61 (+.45 to +.77) | +.33 (+.16 to +.52) |
| MARRVEL-MCP | +.71 (+.53 to +.87) | +.33 (+.16 to +.52) |
| ToolUniverse | +.72 (+.56 to +.85) | +.25 (+.09 to +.43) |

Haiku's production and competitor arms are 1 pass; all gpt-oss arms and both fixed arms
are 3 passes. Closed book for gpt-oss is from the pre-deploy expansion run (reported by the
cluster analysis, not re-paired here).

Tool calls per sample, fixed arm: gpt-oss 2.5, Haiku 2.9 (production: 15.5 and 16.5).
Total tokens per sample including cached input: gpt-oss 243k → 30k, Haiku 131k → 31k. The
fixed stack lists 9 tools against 33 in production, which accounts for part of the drop.

Batch-pointer experiment (gpt-oss 120B, 75 samples per arm, fix branches):

| Arm | Accuracy | At the cap | Calls per sample | Batch calls |
|---|---|---|---|---|
| Three fixes | .72 | 19 | 14.4 | 7 |
| + pointer sentence in `resolve_symbol` | .72 | 14 | 13.8 | 8 |
| + batch tool pinned | .80 | 0 | 2.1 | 75 |

Close-call flag (hpo-link 0.11.0), fixed arm, by the last scorer call of each sample:

| | gpt-oss 120B correct | Haiku 5.5 correct |
|---|---|---|
| Flag off | 57 of 57 | 48 of 48 |
| Flag on | 4 of 18 | 11 of 24 |

## Deviations and superseded runs

- First integration run used router drift mode `warn`; with 24 backends missing the router
  quarantined every changed pin and listed 3 tools. Superseded.
- The fixed arm is a two-backend local stack, not production: shorter tool listing, no
  second evidence source (ClinGen, GenCC, Orphanet) for tie-breaking. Production numbers
  replace it after the deploy.
- Token figures I reported during the night that excluded cached input (14k, 17k, 20k,
  38k per sample) are superseded by the totals above.
- An agent probe (the frontier model I run on, connected to production, 10 dev items,
  outside the harness) solved 10 of 10 using the scorer; behavioural evidence only.

## What we learned

1. The failure was reachability, not ranking: the scorer ranks the causal gene first for
   20-21 of 25 dev items, but weaker models never searched for it (0 of 75 calls) and
   looped over pinned single-item tools; identifiers arrived in a form no tool accepted.
2. Listing beats pointing: a description sentence did not change behaviour; pinning the
   batch tool did.
3. Identifier defects were fleet-wide (silent empty successes, wrong answers, looping
   hints); they are now covered by a conformance probe (router #343, PR 344).
4. A calibrated uncertainty signal from the tool separated right from wrong on these
   items; whether models use other evidence to resolve flagged cases is untested.
5. Both competitors are at chance for gpt-oss 120B on this task and level with production
   GeneFoundry for Haiku.
