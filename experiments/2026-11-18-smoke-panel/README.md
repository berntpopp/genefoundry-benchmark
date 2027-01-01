# 2026-11-18 smoke panel

**Status:** superseded by [phase 0 core](../2026-11-19-phase0-core/README.md). Do not cite.
**Protocol:** v2 · **Gateway:** router 0.10.8

## Question

Which local models, quantisations and context sizes can run the tool arm at all, before
spending cluster time?

## Design

14 hand-picked items (`scripts/smoke_panel.sh`), one epoch, local RTX 5090: Gemma 4 12B
and 31B, gpt-oss 20B, at several context sizes.

## Results

`results/local-5090/` (no manifest; produced before manifests existed).

## Why superseded

- Protocol v2 gave the closed-book arm a submit tool; local models invented data tools
  and hit the limits, which depressed the baseline.
- Every item was read by hand, so all 14 are dev items.

## What we learned

- Gemma 4 31B fits the 5090 at 64k context (28.3 GB); Gemma 4 12B and gpt-oss 20B run at
  128k.
- The hand-traced failures became `docs/2026-11-18-failure-attribution.md` and eight
  upstream issues.
