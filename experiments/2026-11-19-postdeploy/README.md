# 2026-11-19 post-deploy

**Status:** running
**Protocol:** v3 · **Harness commit (minimum valid):** `66cbaa5` · **Gateway:** router 0.13.9 (pre-deploy comparison: 0.10.8)

## Question

Did the fleet deploy of 2026-11-19 (router 0.10.8 → 0.13.9, 22 → 26 backends, the fixes
filed from phase 0) raise accuracy with GeneFoundry, and does it hold on heldout items
(C2)? Second question (router #320): which pinned-tool mode is best, default, minimal or
none?

## Design (written before the runs)

- **Boundary:** pre-deploy = tool-arm samples completed before 2026-11-19 16:02 UTC;
  post-deploy = started after 2026-11-19 18:56 UTC. Samples in between ran against new
  backends behind the old router and are not reported.
- **Suites and items:** as phase 0 core (MARRVEL 005–025, GeneHop 51–100) and the
  expansion (GeneTuring 350, rare 50). Ensembl-dependent items stay excluded.
- **Arms:** `genefoundry` post-deploy against the same model's pre-deploy `genefoundry`
  and `closed_book`. Pinned modes: `genefoundry` with `GFBENCH_PINNED_MODE` unset,
  `minimal`, `none` (header `X-GF-Pinned-Mode`; 31 / 8 / 2 listed tools).
- **Models:** cluster: gpt-oss 120B, Gemma 4 31B/26B/12B (complete pre-deploy core
  baselines; gpt-oss 120B also for both expansion suites, Gemma 31B for GeneTuring), then
  Qwen 3.5 122B, Nemotron 3 Super 120B, gpt-oss 20B, Gemma 31B Q8 (post-deploy only).
  Local RTX 5090: Gemma 4 31B and gpt-oss 20B, all three pinned modes. Hosted and
  frontier models: once, after the open models look sane.
- **Epochs and limits:** as phase 0 (3 epochs; GeneTuring 1), 40 messages, 300 s.
- **Primary analysis:** paired per-item difference post minus pre for the `genefoundry`
  arm, bootstrap 95% CI and exact McNemar, reported for all items and separately for
  dev and heldout (`gfbench.analysis --split`). The heldout difference is the claim; dev
  is where the fixes came from. Heldout traces stay unread.
- **Secondary:** message-cap rate, blank rate, tool errors, tokens and seconds per
  sample; for pinned modes also `search_tools` calls per sample.
- **Known limits:** closed-book logs are reused from the pre-deploy run (no tools). The
  upstream databases also moved between runs (data releases), so the difference is
  "the deploy", not the router alone. MARRVEL has no heldout half.

## How to run

- Cluster: held queue released by the cluster agent into `logs/cluster/postdeploy-*`.
- Local: `scripts/run_local_postdeploy.sh MODEL` into
  `logs/2026-11-19-postdeploy-local5090/MODEL`.

## Runs

| Model | Where | Log dir | State |
|---|---|---|---|
| Gemma 4 31B | local 5090 | `logs/2026-11-19-postdeploy-local5090/gemma4-31b-ctx64k` | queued |
| gpt-oss 20B | local 5090 | `logs/2026-11-19-postdeploy-local5090/gpt-oss-20b-ctx64k` | queued |
| eight models | cluster | `logs/cluster/postdeploy-*` | released 18:56 UTC |

## Results

None yet.

## Deviations and superseded runs

- 2026-11-19: the first post-deploy samples (cluster Gemma models, local Gemma 4 31B) ran
  against router 0.13.6 to 0.13.9, which listed OpenAI-strict tool schemas to all clients
  and made open models' tool calls fail validation. They are set aside in
  `logs/superseded-strict-schema/`. The boundary moved to the go-live of router 0.13.10
  (2026-11-19 19:25 UTC).
- 2026-11-19: owner decision: no heldout items until one final evaluation of a frozen
  system. All post-deploy runs from the 0.13.10 boundary use dev items only (GeneHop 27
  dev items within 51–100, MARRVEL all 21, GeneTuring and rare `split=dev`), and results
  are reported with `--split dev`. The heldout before/after in the design is deferred.

## What we learned

Nothing yet.
