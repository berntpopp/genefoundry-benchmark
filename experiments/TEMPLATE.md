# <date> <name>

**Status:** planned | running | final | superseded by <link>
**Protocol:** v3 · **Harness commit (minimum valid):** <sha> · **Gateway:** router <version>

## Question

One sentence. Which claim in the design spec does it test (C1–C6)?

## Design (written before the runs)

- Suites and items, with exclusions and the reason for each.
- Arms.
- Models and where each runs.
- Epochs, limits, primary metric, statistics.
- Split: dev, heldout or all.

## How to run

Exact commands, or the script and its arguments.

## Runs

| Model | Where | Log dir | Harness commit | State |
|---|---|---|---|---|

## Results

Regenerate with: `uv run python -m gfbench.analysis <log dir> --out <results dir>`

| Model | Suite | Arm A | Arm B | Difference (95% CI) | McNemar p |
|---|---|---|---|---|---|

## Deviations and superseded runs

What changed after the design was written, when, and why.

## What we learned

Findings, including negative ones, and what to do next.
