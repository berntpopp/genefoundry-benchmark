# W4-5 protocol: risk arithmetic (control family, no lookup needed)

Registered 2026-11-26, revised after review the same day. No item has been run through a
model. Issue #85. Shared rules: [README](README.md).

## Hypothesis (expected null)

The questions need reasoning and no database: carrier risk after a negative test, couple risk
under Hardy-Weinberg, X-linked risk after unaffected sons, recurrence risk with reduced
penetrance, two-point LOD scores. Every number needed is in the question, and the disorders are
neutral labels ("disorder A"), so no lookup (for example a gnomAD carrier frequency) can
replace a given number. **Expected null:** GeneFoundry does not change accuracy. This bounds
the suite's other claims.

## Endpoints

- **Primary:** mean item score, GeneFoundry minus closed book, per model, equivalence with
  margin **0.10**: two one-sided tests at alpha 0.05, i.e. the 90% bootstrap interval inside
  [-0.10, +0.10].
- Secondary: the 95% interval of the same difference; between-model SD and range per arm
  (expected: the model matters, the server does not); tool calls and tokens in the GeneFoundry
  arm; accuracy per template; flip rate.

## Scoring (locked now)

- Format: `{"answers": ["<one plain decimal>"]}`, four significant figures, no percent sign,
  fraction or words (stated in the prompt).
- Parser: `gfbench.scorers.riskcalc_value` (tests in `tests/test_prereg_stats.py`): exactly one
  answer string matching a plain decimal; anything else scores 0.
- Probabilities: relative error at most 1%. **LOD scores: absolute error at most 0.05 LOD
  units** (a relative error is not valid near zero).

## Unit, n and power

Unit: the item. Sealed n = 200 (40 per template), development n = 40, fixed now. With the item
score averaged over 3 passes for cluster models, discordance is at most that of one pass.
Honest power for equivalence at a true difference of 0: with 20% of items discordant the 90%
half-width is 1.645 x sqrt(0.2 / 200) = 0.052, so equivalence passes with probability about
0.87; with 10% discordant, about 0.99. At a true difference of 0.05 and 20% discordance the
power falls to about 0.5. Haiku runs one sealed pass, so its power is the one-pass figure.

## Arms

| Arm | Models | Items | PAID vs CLUSTER |
|---|---|---|---|
| Closed book, GeneFoundry | Gemma 4 31B, gpt-oss 120B, gpt-oss 20B, Qwen3 8B | dev + sealed, 3 passes | CLUSTER, $0 |
| Closed book, GeneFoundry | Claude Haiku 5.5 | dev 2 passes, sealed 1 | PAID, est. $1.0, cap $3 |

No comparator arm (no server has a tool for this by design; coverage map "n/a"). No flagship.

## Truth, circularity and leakage

Truth by construction: the builder computes each answer twice, in closed form and by
enumerating genotypes or meioses with exact fractions; the build stops if they differ. The
parameter space is split by hash, so no development item shares its arithmetic with a sealed
item. Nothing comes from any tool.

## Sealed file

- The first sealed file (sha256 `997c2b9e63dc21dc776e2b6fee51f66eb5739d8f7d37da3f3ed467bd420d65be`,
  seed published in the first draft) was never opened. It was removed from the repository.
- Rebuilt 2026-11-26 with neutral names, the locked format and a **new private seed**, stored in
  `~/work/w4-ref/seeds/w4-5_heldout.seed` (outside the repository; seed-file sha256
  `e716ba7a5a266c55f7c4e332baaa116a922c8d0384f896fd84eb0cd8403c730e`). The seed is published
  after the run. The sealed file is outside the repository
  (`~/work/w4-ref/sealed/riskcalc/heldout.jsonl`, file sha256
  `31d7b11eb8fcd3c1368dc675161b05e6833c0ca39edb9ec79bf36d33511da96d`), not opened; its id, item
  and file hashes are in `heldout_hashes.tsv`.
- Development: `data/w4/riskcalc/dev.jsonl`, 40 items, seed 20261126.

## Exclusions

Shared rules. An arm that calls tools and runs out of time scores 0 on that item.

## Decision rule and negative result

"Tools do not change accuracy where no lookup is needed" requires equivalence for every model.
Otherwise the measured difference and its interval are reported, with the direction: negative
means the agent loop costs accuracy; positive means the tools help even here, which weakens the
attribution of gains elsewhere to content. No extension.
