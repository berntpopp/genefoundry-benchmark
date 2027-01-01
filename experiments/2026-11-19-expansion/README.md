# 2026-11-19 expansion

**Status:** running on the cluster; no results yet.
**Protocol:** v3 · **Minimum valid harness commit:** `d5a330b` (scorer fix), `cd129c4`
(closed-book prompt) · **Gateway:** production router 0.10.8

## Question

Does the phase 0 effect hold on larger suites with deterministic scoring and no grader
model (claims C1, C2)?

## Design

- **Suites:** `geneturing_core` (350 questions, 7 tasks of 50) and `rare_core` (50
  Biomni-Eval1 patient gene detection cases). Provenance and exclusions:
  [benchmark expansion](../../docs/2026-11-18-benchmark-expansion.md), `data/PROVENANCE.md`.
- **Arms:** `closed_book`, `genefoundry`.
- **Epochs and limits:** as phase 0 core.
- **Primary metric:** `geneturing_match` and `rare_gene_match`, with outcome
  correct / incorrect / not_attempted.
- **Split:** all items run; 175/175 and 25/25 dev/heldout. Only dev traces may be read.

## How to run

`docs/cluster.md`, expansion section. Results go to
`experiments/2026-11-19-expansion/results/cluster_<model>/`.

## Runs

| Model | Where | State |
|---|---|---|
| gpt-oss 120B | cluster H200 | running; started before the scorer fix, so its logs must be rescored (`inspect score`, no model calls) before analysis |
| Gemma 4 12B, 26B, 31B, 31B Q8; gpt-oss 20B; Qwen 3.5 122B; Nemotron 3 Super 120B | cluster | queued behind each model's phase 0 job |

## Results

None yet.

## Deviations and superseded runs

- 2026-11-19: the first gpt-oss 120B expansion job was cancelled mid closed-book arm and
  resubmitted with the corrected closed-book prompt.

## What we learned

Nothing yet.
