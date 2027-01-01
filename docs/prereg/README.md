# W4 minimum suite: registered protocols

First written 2026-11-26; revised the same day after the adversarial review (findings B1 to
B12, M1 to M12 and the minor points; the revision log is at the end). No item of these families
has been run through a model. Not frozen until the coordinator says so. One protocol per
stream; this page holds the rules they share. A protocol line overrides this page.

| Stream | Protocol | Issue | Primary endpoint (per model) | Sealed n |
|---|---|---|---|---|
| W4-1 | [BLAT and in-silico PCR](W4-1_blat_pcr.md) | #81 | item score, GeneFoundry minus closed book | 100 |
| W4-2 | [HGVS and liftover](W4-2_hgvs_liftover.md) | #82 | item score, GeneFoundry minus closed book | 100 |
| W4-3 | [ClinVar currency](W4-3_clinvar_currency.md) | #83 | current class on changed variants, GeneFoundry minus closed book | 160 (80 changed) |
| W4-4 | [Report review](W4-4_report_review.md) | #84 | lookup-only recall and false positives per report, GeneFoundry minus closed book | 18 reports (+10 sensitivity) |
| W4-5 | [Risk arithmetic](W4-5_risk_arithmetic.md) | #85 | equivalence of GeneFoundry and closed book (margin 0.10) | 200 |
| W2 | [Case reports](W2_case_reports.md) | #72–#75 | genome-wide top-1 of the reported gene, GeneFoundry + Phentrieve minus closed book | sealed corpus after the owner's check (registered accrual, build 2026-12-05) |

Builders and the build plan: [experiments/2026-12-w4/](../../experiments/2026-12-w4/README.md).
Analysis code: `src/gfbench/prereg_stats.py` (tests in `tests/test_prereg_stats.py`).

## Models

| Model | Size and format | Where | Digest or id | Streams |
|---|---|---|---|---|
| Gemma 4 31B | 30.7B dense, Q4_K_M | BIH cluster, one L40, context 65,536 | `gemma4:31b` `17ba34c06c80` | all |
| gpt-oss 120B | 117B total / 5.1B active (MoE), MXFP4 | BIH cluster, one H200, context 131,072 | `gpt-oss:120b` `714d86958b6e` | all |
| gpt-oss 20B | 21B total / 3.6B active (MoE), MXFP4 | BIH cluster, `tesla:1`, context 131,072 | `gpt-oss:20b` `f38aa0c53da5` | all |
| Qwen3 8B | about 8B dense, Q4_K_M | BIH cluster, one L40, context 65,536 (as in smoke job 32131117) | `qwen3:8b` `500a1f067a9f` | all |
| Claude Haiku 5.5 | not published | OpenRouter, provider Anthropic | `anthropic/claude-haiku-5.5` | all |
| GPT-6 Luna | not published | OpenRouter, provider OpenAI | `openai/gpt-6-luna` | W4-3 |
| Claude Opus 5.5 (flagship) | not published | OpenRouter, provider Anthropic | `anthropic/claude-opus-5.5` | W4-1 sealed (100); W4-3 sealed changed (80); W4-2 only under the registered conditional |

- Two small models: gpt-oss 20B (sparse; reported as 21B total / 3.6B active, MXFP4; never
  "4 to 9B") and Qwen3 8B (dense, about 8B, Q4_K_M; passed its registered tool-call smoke
  test, logbook 2026-11-26, commit 3409b23). The gpt-oss 20B digest is read from the Ollama
  registry manifest today. Every digest is checked at job start; the job stops if it differs.
- The **cluster panel** is these four models. It is the model set of every convergence
  endpoint and of every comparator arm.
- Terms used in every W2 to W4 document: Haiku 5.5 is the "hosted mid-tier model"; Opus 5.5
  is the "flagship"; gpt-oss 20B and Qwen3 8B are the "small models". Haiku is never called
  "frontier".
- Context: Gemma 4 31B and Qwen3 8B 65,536 in every W4 stream and arm; gpt-oss
  120B and 20B 131,072, as in the held-out local panel.
- OpenRouter arms pin the provider: `provider = {"order": [<vendor>], "allow_fallbacks":
  false}`. The served model id is read from each response and logged.
- Comparator servers (MARRVEL-MCP `81a3eba`, ToolUniverse 1.5.10 compact mode, BioMCP 0.9.3)
  run on the cluster with **all four cluster models**, on the primary sealed sets, wherever
  the coverage map (`experiments/2026-12-w3/coverage_map.tsv`, coded twice, W4-0) marks the
  family 1 or partial for either coder. A cell marked 0 by both coders runs on development
  items with gpt-oss 120B only and is reported as "no capability". Cost $0.

## Cutoffs and release dates (for W4-3)

| Model | Training cutoff (vendor) | Public release | Source |
|---|---|---|---|
| gpt-oss 120B / 20B | June 2024 | 2025-08-05 | OpenAI gpt-oss model card; OpenRouter model list (`knowledge_cutoff` 2024-06-30, `created`) |
| Qwen3 8B | not published by the vendor; rule: release minus 12 months = 2024-04-28 (third-party listings say March 2025) | 2025-04-28 | Qwen3 release (Hugging Face model card, arXiv 2505.09388); OpenRouter `qwen/qwen3-8b-04-28` |
| Gemma 4 31B | January 2025 | 2026-04-02 | Gemma 4 model card (gemma.ai/models/gemma-4/model-card); OpenRouter `created` |
| GPT-6 Luna | 2026-05-18 | 2026-09-22 | developers.openai.com/api/docs/models/gpt-6-luna; OpenRouter `created` |
| Claude Opus 5.5 | June 2026 | 2026-09-22 | support.claude.com article 8114494; platform.claude.com/docs/en/models/opus-5-5 |
| Claude Haiku 5.5 | June 2026 | 2026-10-07 | support.claude.com article 8114494; OpenRouter `created` |

Read 2026-11-26. Release dates are the OpenRouter `created` timestamps where no vendor date was
found.

## Decoding, passes, caching

- Protocol v3 as in the final panel: temperature 0, output budget 16,384 tokens
  (`GFBENCH_MAX_TOKENS=16384`), 40 messages and 300 s working time per sample. No provider seed
  (protocol v3 sets none).
- **Passes:** cluster arms 3 passes on development and sealed items. Paid arms 2 passes on
  development items (to measure the flip rate) and 1 pass on sealed items. The flagship runs
  1 pass on sealed items only; its flip rate is not measured.
- **Flip rate:** the share of development items whose 0/1 outcome differs between two passes,
  per arm and model, reported beside every contrast.
- **Caching:** no arm requests prompt caching (no `cache_control`). Provider-side automatic
  caching is not switched off; it changes cost, not answers, and cached tokens are counted in
  the token totals.
- Seeds: 20261126 for development builders and every bootstrap. Sealed builders read a private
  seed from `~/work/w4-ref/seeds/` (outside the repository); its sha256 is committed and the
  seed is published after the run.

## Prompts

The system message of each family is fixed in its task module before the development run. The
only difference between arms is protocol v3's: the closed-book arm replaces "Use only the tools
made available in this run." with "No tools or external data are available in this run: answer
directly from your own knowledge." and answers by one plain generation; tool arms keep the
first sentence, get their tool surface and answer through the submit tool. Nothing else
differs.

## Estimand and tests

- **One estimand:** the paired difference in mean item score, where an item's score is its
  mean over passes. Interval: percentile bootstrap, 10,000 draws, seed 20261126
  (`gfbench.prereg_stats.bootstrap_diff`). Resampling unit: genes in W4-3, reports in W4-4,
  cases in E3, tasks in E2 Part A, items elsewhere. No McNemar test.
- **Equivalence and non-inferiority:** one-sided tests at alpha 0.05, i.e. the 90% bootstrap
  interval inside the margin (equivalence, `tost`) or its bound beyond the margin
  (non-inferiority).
- **Fixed n:** every n is fixed now. There is no adaptive extension.

## Decision rules and convergence model sets (one table for W2 to W4; this table wins)

Two kinds of claim. **Intersection-union (IU):** the claim is made only if it holds for every
model, so each model's test runs at its own alpha and no multiplicity correction is applied;
Holm would only make it stricter and is not used. **Per-series family (PS):** E2 Part A states its result series by series (two decoy series, no model), so Holm is applied across the
two series. Every model-level primary in W2 to W4 is IU. Holm
(`gfbench.analysis.holm`) is also used within every family of secondary comparator contrasts
(GeneFoundry minus each comparator, per model). Where a stream protocol says otherwise, this
table wins.

| Stream | Primary | Kind | Test per model (or series) | Claim made if | Convergence model set |
|---|---|---|---|---|---|
| W4-1 | GF minus closed book, item score (BLAT + PCR) | IU | 95% interval | interval above 0 for every model | four cluster models, vs best comparator, BLAT items only |
| W4-2 | GF minus closed book, item score (HGVS + liftover) | IU | 95% interval | interval above 0 for every model | four cluster models, vs best comparator, liftover items only (HGVS comparator cells are key-reading) |
| W4-3 | GF minus closed book, changed variants (gene clusters) | IU | 95% interval | interval above 0 for every model | four cluster models, vs best comparator |
| W4-4 | GF minus closed book, lookup-only micro-recall (report clusters) | IU | 95% interval | interval above 0 for every model | four cluster models, vs best comparator |
| W4-5 | GF minus closed book, item score | IU | TOST, 90% interval, margin 0.10 | equivalent for every model | none (no comparator) |
| W2 | C minus A, top-1, sealed cases from 2026-07-01 | IU | 95% interval | interval above 0 for every cluster model | H2 in W2_case_reports.md section 3; W2 joins the pooled headline test |
| E1 | R33 minus R30 plug-in gain, item score | IU | 95% interval, per model (Gemma 4 31B, gpt-oss 120B, gpt-oss 20B, Qwen3 8B, Haiku 5.5); no Holm | interval above 0 for every one of the five models; per-model gains reported either way | four cluster models (Haiku 5.5 in a secondary version) |
| E2 Part A | hit@5 change, two series (D1, D2) | PS | one-sided NI at -0.05, Holm over the two series | stated per series where Holm p < 0.05 | none (no model) |
| E2 Part B | S60 minus S30, item score | IU | TOST, 90% interval, margin 0.05; no Holm | equivalent for every model | four cluster models (Haiku 5.5 in a secondary version) |
| E3 | Rcore minus R30, case score | IU | one-sided NI, 90% lower bound above -0.10; no Holm | non-inferior for every cluster model | four cluster models (Haiku 5.5 in a secondary version) |

**Convergence rules (all streams).**
- Per arm: between-model SD and range of model mean accuracy. Every contrast against a
  comparator server uses exactly the four cluster models (Gemma 4 31B, gpt-oss 120B, gpt-oss
  20B, Qwen3 8B), the only models with comparator arms. A contrast between two GeneFoundry
  configurations (or GeneFoundry and closed book) uses the same four models as its primary
  convergence set; a secondary version adds the paid models that ran both arms. No stream
  needs Haiku 5.5 in its primary convergence set.
- **Best comparator:** among comparators above the floor, the one with the highest mean
  accuracy over the model set; it is **re-selected inside every bootstrap draw** on that draw's
  items (`convergence` with a list of comparators), and on the full data for the point estimate.
- **Floor rule, the same for every arm:** an arm (closed book or comparator) whose mean is at
  most 0.10 for every model is not used as a convergence reference; if no comparator is above
  the floor, the stream's convergence-vs-comparator contrast is "not estimable" and the stream
  leaves the headline test.
- **Logit scale:** Haldane-Anscombe, logit((k + 0.5) / (n + 1)), finite at 0 and 1.
- **Headline test (pre-specified, one test):** the mean over W4-1 to W4-4 of (SD under
  GeneFoundry minus SD under the best comparator), stratified item bootstrap with per-draw
  re-selection (`pooled_convergence`). "Models converge with GeneFoundry" is stated if its 95%
  interval lies below zero. W4-5 is not in it (no comparator by design).


## Splits and sealing

- Development and sealed splits are separated by gene (W4-1 to W4-3), by report set (W4-4) or by
  parameter (W4-5), by a fixed hash rule in each builder.
- Development items may be read, audited and run on the cluster as often as needed. An agent
  that did not build the family audits development items before any model run.
- Gateway-independent sealed files (all of W4-1, W4-2, W4-5; W4-3 from release files) are built
  as soon as their keys exist, before the gateway version is recorded. They are written outside
  the repository (`~/work/w4-ref/sealed/`) and never opened.
- `docs/prereg/hash_heldout.py` records, per set, the sha256 of the sorted ids, of the canonical
  items (sorted JSON lines `[id, input, target]`) and of the whole source file(s), in
  `docs/prereg/heldout_hashes.tsv`. A run whose items or files hash differently is not the
  registered run.
- **Sealed components (M5):** before the first sealed sample, `experiments/2026-12-w4/
  seal_components.py` writes the sha256 of every prompt-bearing task module, loader, parser and
  grader (`src/gfbench/tasks/*.py`, `datasets.py`, `scorers.py`, `prereg_stats.py`), the
  builders, the coverage map, the W4-4 tag file and the W4-4 adjudication script with its
  instruction and the adjudicator digests, plus the router and backend versions read from the
  gateway, into the logbook announcement commit. All graders are rule-based; the only model
  judgement in W4 is the blinded adjudication of unplanted W4-4 findings (W4-4 protocol).
- The sealed run happens once per frozen system; results are totals only; nothing changes
  because of a sealed number.

## Exclusions (fixed now, symmetric across arms)

1. An item whose required upstream was down at run time (health log) is rerun once for that
   arm, not scored wrong; if it is still down after a day, it is excluded **from every arm**
   and counted.
2. Builders never silently drop items: disagreeing truth keys put the item in a disputed set,
   scored as a sensitivity analysis.
3. A parse failure, an empty answer or a sample stopped at a limit scores 0; it is not excluded.
4. Any arm (closed book, GeneFoundry or comparator) with more than 20% of its samples at a limit
   is marked not quotable, and so is every contrast that uses it.

## Negative results

A primary interval that includes zero or lies below zero is reported as "not shown" in the same
table and keys as a positive one, with the interval. It is not rerun, re-scored or dropped. A
failed equivalence test is reported as the measured difference.

## Circularity (all streams)

No item is built from GeneFoundry output and then scored against GeneFoundry output. Truth comes
from local files (reference FASTA, chain files, MANE, ClinVar release files) or from tools the
gateway does not use. Ensembl is never a truth source. Comparator arms whose tools are the same
software as a truth key (ToolUniverse and BioMCP reaching VariantValidator or Mutalyzer for
HGVS) are reported as key-reading arms. `omim-link` and `variant-linker` are never used.

## Paid budget (estimates; hard caps; no paid call before the owner's yes per batch)

Prices from the OpenRouter model list (2026-11-26): Haiku 5.5 and GPT-6 Luna $0.10 / $0.50 per
million input / output tokens; Opus 5.5 $4 / $20. Token assumptions per sample: short tool arm
60k in / 3k out; W4-3 tool arm 40k / 2k; report review tool arm 150k / 5k; W4-5 tool arm
15k / 2k; closed book 1.5k / 1.5k (reports 6k / 3k).

| Stream | Arm | Items x passes x arms | Estimate | Cap |
|---|---|---|---|---|
| W4-1 | Haiku 5.5 | 100 x 1 x 2 sealed + 40 x 2 x 2 dev | $1.5 | $3 |
| W4-2 | Haiku 5.5 | as W4-1 | $1.5 | $3 |
| W4-3 | Haiku 5.5, GPT-6 Luna | 160 x 1 x 2 sealed + 40 x 2 x 2 dev, per model | $2.8 | $6 |
| W4-4 | Haiku 5.5 | 28 reports x 1 x 2 sealed + 20 x 2 x 2 dev | $1.3 | $4 |
| W4-5 | Haiku 5.5 | 200 x 1 x 2 sealed + 40 x 2 x 2 dev | $1.0 | $3 |
| **W4 without flagship** | | | **$8** | **$19** |
| W4-1 | Opus 5.5 (approved) | all 100 sealed items x 1 x 2: 100 x ($0.30 tool + $0.036 closed) | $34 | $42 |
| W4-3 | Opus 5.5 (approved) | the 80 sealed changed variants x 1 x 2: 80 x ($0.20 + $0.036) | $19 | $24 |
| W4-3 | Opus 5.5 closed book (H2 control) | the 80 matched unchanged variants x 1: 80 x $0.036 | $3 | $4 |
| **W4 planned (with the approved flagship arms)** | | | **$64** | **$89** |
| W4-2 | Opus 5.5 (conditional, below) | 100 x 1 x 2, as W4-1 | $34 | $42 |

**Owner's decision (2026-11-26):** Opus 5.5 runs on W4-1 (all 100 sealed items) and on W4-3
changed variants only (80 items). The whole programme plans about $168 across W2 to W4, with a
hard stop at $200 by the account's usage counter.

**W4-2 flagship conditional (fixed now, before any W2 result exists).** The Opus 5.5 arm on
W4-2 runs only if both hold when W2's paid runs have finished: (a) W2's spend by the usage
counter is at or below W2's planned amount, and (b) the spend so far plus every remaining
planned W2 to W4 amount plus the W4-2 Opus cap ($42) is at most $200. The test uses spend only,
never a W2 accuracy or any other result. If it fails, W4-2 has no flagship arm and says so.

**Opus stopping rule (paired blocks).** Sealed items are put in a fixed random order (seeded by
the stream's private sealed seed) and run in blocks of 10 items. Within a block both arms
(closed book, then GeneFoundry) run on the same 10 items before the next block starts. Before
each block, the spend so far plus 1.5 times the block's estimate must stay under the arm's cap;
otherwise the arm stops there. Only items with both arms done are analysed, so a stop leaves
paired data on a random subset; the achieved n is reported and the planned n is not claimed.

## Revision log (2026-11-26, after the review)

B1 convergence endpoint and headline test added; B2 gpt-oss 20B in every stream, Opus 5.5
option, Haiku not "frontier"; B3 `prereg_stats.py` with known-answer tests; B8 to B11 per
stream; B12 comparators on all cluster models, key-reading arms labelled; M1 to M12 and the
minor points as above and in the stream protocols. The first W4-5 sealed file (sha256
`997c2b9e63dc21dc776e2b6fee51f66eb5739d8f7d37da3f3ed467bd420d65be`) was never opened; it was
removed and rebuilt with a new private seed and neutral names.
