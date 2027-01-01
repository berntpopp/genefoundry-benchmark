# W4-3 protocol: ClinVar currency (variants reclassified after every model's release)

Registered 2026-11-26, revised after review the same day. No item has been built or run.
Issue #83. Shared rules: [README](README.md).

## What this tests, and what it does not

A **currency and access** test with a time split: does a model that answers from memory give
the class it learned, now out of date, and does a lookup give the current class? It is **not**
a test of classification skill. The key is the class in a frozen ClinVar release.

## Releases (pinned now)

| Role | Rule | File | Date | sha256 |
|---|---|---|---|---|
| `R_early` | last monthly release on or before the earliest model date: Qwen3 8B has no vendor cutoff, so release minus 12 months, 2024-04-28 (earlier than gpt-oss, June 2024) | `variant_summary_2024-04.txt.gz` | 2024-04-04 | `2b14a45e6f50bf9cfbd51e7fb6a2de32d24b72bf1a831874ba6cd3591874dbda` |
| `R_late` | **first** ClinVar release on or after the latest public release of any tested model (Haiku 5.5, 2026-10-07; Opus 5.5 and GPT-6 Luna 2026-09-22): the weekly GRCh38 VCF of 2026-10-11 (monthly archives jump from 2026-10-01 to 2026-11-05) | `vcf_GRCh38/weekly/clinvar_20261011.vcf.gz` | 2026-10-11 (file 2026-10-12) | `05d9481dd7217cc4df15803362d4a4c9eae5875b27b1750867d6bfd2643b3d10` (NCBI md5 `0f3a1a5e84252386033d5fcab1bf1f6a` matched) |
| `R_cur` | the truth, frozen | `variant_summary.txt.gz` (weekly) | 2026-11-23 | `1d910abfb5b576d92abcf042e118dd7ae1c6cf9e91382931093ae5555816206a` |

Cutoffs and release dates with sources: [README](README.md). For each model the vendor cutoff
is used where published (five of six models); otherwise the release date minus 12 months
(Qwen3 8B). The files are in `~/work/w4-ref/clinvar/` with their sha256 in
`~/work/w4-ref/SHA256SUMS`. In the VCF the VariationID is the `ID` column, the class is
`CLNSIG` and the review status `CLNREVSTAT`; germline origin is taken from `R_cur`.

## Eligibility (fixed now)

- GRCh38, germline (in `R_cur`), one gene, one of the five tiers in every release used (no
  "conflicting", no combined "Pathogenic/Likely pathogenic", no "drug response" or other).
- Review status in **both** `R_late` and `R_cur`: at least one star with criteria provided and
  no conflict, i.e. "criteria provided, single submitter", "criteria provided, multiple
  submitters, no conflicts", "reviewed by expert panel" or "practice guideline". The one-star
  status **"criteria provided, conflicting classifications" is excluded explicitly**, in both
  releases.
- Changed: same class in `R_early` and `R_late`, another tier in `R_cur`. Unchanged: one class
  in all three releases.
- At most two variants per gene; genes split by hash (25% development).

## Feasibility (count-only check, 2026-11-26)

`experiments/2026-12-w4/clinvar_feasibility.py`, counts only, no variant listed.

| Review status | `R_early` | `R_late` | changed | at most 2 per gene | genes |
|---|---|---|---|---|---|
| at least 2 stars | 2024-06 | 2026-10-01 | 56 | 29 | 17 |
| at least 2 stars | 2024-06 | 2026-07-02 | 88 | 51 | 33 |
| at least 1 star | 2024-06 | 2026-10-01 | 413 | 206 | 162 |
| at least 1 star | 2024-06 | 2026-07-02 | 910 | 484 | 377 |
| at least 2 stars | 2024-04 | 2026-10-01 | 52 | 28 | 16 |
| at least 1 star | 2024-04 | 2026-10-01 | 385 | 197 | 154 |
| at least 2 stars | 2024-04 | **2026-10-11** | 36 | 19 | 12 |
| **at least 1 star (registered)** | **2024-04** | **2026-10-11** | **319** | **155** | **120** |

**Rule (approved by the owner, 2026-11-26):** at least one star as defined above, `R_early` =
2024-04, `R_late` = the 2026-10-11 weekly release. 155 eligible changed variants at most two
per gene, above the 100 needed (80 sealed + 20 development). The two-star subset is reported
descriptively. Transitions (uncapped): uncertain significance to likely benign 196 of 319,
uncertain significance to likely pathogenic 29, likely pathogenic to pathogenic 20, others
fewer. The changed sets are drawn stratified by transition so that no one transition is more
than half of either set (at most 40 of 80 sealed, 10 of 20 development). If the gene cap and the
transition cap together leave fewer than 100, n is what fits, split 20 / 80, and the smaller n is
reported as a limit.

## Hypotheses

- H1: on changed variants, accuracy against the `R_cur` class is higher with GeneFoundry
  (clinvar: `get_variant`) than closed book, for every model.
- H2 (memory is dated): closed book answers the **old** class of a changed variant more often
  than it gives that same class for a variant that has always had the changed variant's new
  class.

## Endpoints

- **Primary:** on the 80 sealed changed variants, mean item score against the `R_cur` class
  (five tiers, exact), GeneFoundry minus closed book, per model; gene-cluster bootstrap.
- **H2 (secondary, closed book only):** each changed variant (class `C_old` in `R_early` and
  `R_late`, `C_new` in `R_cur`) is matched to one unchanged variant whose class is `C_new` in all
  three releases (same gene where possible, else same review status). Per pair:
  `I(answer on changed = C_old) - I(answer on unchanged = C_old)`, each averaged over passes.
  H2 = the mean over pairs (`gfbench.prereg_stats.dated_memory`), gene-cluster bootstrap.
  Known answers (tested): a dated-memory oracle (it answers `C_old` on changed and the true
  `C_new` on unchanged) scores **+1**; a current oracle scores 0; a fixed class prior scores 0.
  "Memory is dated" is stated if H2's 95% interval lies above zero for every model.
- Secondary to H2: the accuracy drop, `I(answer on unchanged = C_new) - I(answer on changed =
  C_new)` (dated oracle +1, current oracle 0, prior 0).
- **Convergence:** README table; closed book is not at the floor here, so both contrasts
  (against the best comparator and against closed book) are reported.
- Secondary: the stale-answer rate per arm; the primary contrast on unchanged variants
  (expected small); GeneFoundry minus each comparator (Holm within that family); flip rate;
  calls and tokens; per transition; two-star subset.

## Unit, n and precision

Unit: the variant, resampled by gene. Sealed n = 160 (80 changed + 80 matched unchanged),
development n = 40 (20 + 20), at most two variants per gene, split by gene hash, fixed now.
Assumed closed book 0.10 and GeneFoundry 0.90 on changed variants, 81% gained and 1% lost:
var(d) = 0.82 - 0.64 = 0.18, half-width 1.96 x sqrt(0.18 / 80) = 0.09, about 0.10 with the
gene clustering (at most two per gene).


## Arms

| Arm | Models | Items | PAID vs CLUSTER |
|---|---|---|---|
| Closed book, GeneFoundry | Gemma 4 31B, gpt-oss 120B, gpt-oss 20B, Qwen3 8B | dev + sealed, 3 passes | CLUSTER, $0 |
| Closed book, GeneFoundry | Claude Haiku 5.5, GPT-6 Luna | dev 2 passes, sealed 1 | PAID, est. $2.8, cap $6 |
| Closed book, GeneFoundry | Claude Opus 5.5 (flagship, approved) | the 80 sealed changed variants only, 1 pass, paired blocks of 10 | PAID, est. $19, cap $24 |
| Closed book only | Claude Opus 5.5 | the 80 sealed matched unchanged variants, 1 pass, each in the same block as its changed partner (H2 flagship control) | PAID, est. $3, cap $4 |
| MARRVEL-MCP, ToolUniverse, BioMCP (all coverage 1) | four cluster models | sealed, 3 passes | CLUSTER, $0 |

Why the paid arms: the claim is about memory, and the hosted models have the latest cutoffs
(May to June 2026); they are the hard case. Two vendors (Anthropic, OpenAI) make H2 a claim
about more than one training pipeline.

**Cached copies (M12):** a comparator that reads a cached or mirrored ClinVar (for example
through MyVariant) may return an older class. That is reported as a currency result for that
server, with the data date the server reports where visible, not as a model error.

## Truth, circularity and leakage

- Truth is `R_cur`; inclusion and the old class come from `R_early` and `R_late`. All three are
  local release files. No key comes from GeneFoundry or a comparator. The gateway and the
  comparators read ClinVar, the same source as the key: that is the point of a currency test.
- **Run-day check:** on each run day a newer ClinVar release file is read locally; a variant
  whose class differs from `R_cur` is excluded from every arm and counted.
- Leakage: the new class postdates every model's public release. The input names the variant by
  its ClinVar HGVS name and gene, never by its class.

## Exclusions

Shared rules plus the run-day check.

## Decoding, seeds, snapshots

Shared rules. Development seed 20261126; sealed seed private. Release files pinned above.

## Splits

Development 40, sealed 160 by gene hash, built from the release files before the gateway version
is recorded, outside the repository, hashed and committed before the run; run once; totals only.

## Decision rule and negative result

Shared rule (every model). If closed book is not stale (it says "uncertain" or abstains), H2 is
"not shown", with the abstention rate. If GeneFoundry does not beat closed book on changed
variants, that is reported as a currency failure with the calls made.
