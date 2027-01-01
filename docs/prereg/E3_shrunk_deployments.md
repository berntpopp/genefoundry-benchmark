# E3 protocol: small private deployments

**Status:** registered, not started, not frozen. **Written:** 2026-11-26; revised the same day
after the adversarial review (findings B2, B3, B7, B12, M2, M11 and minors), before any run.
**Tracks:** bench issue #77, plan 06 section 4 (E3). The outbound-host count is measured once in
the egress audit (W5-B7), not here.
**Shared rules:** `docs/prereg/README.md` (models and provider pinning, passes and the flip
rate, estimand, convergence endpoint, decision rule, hashing, sealing, prompts). This page states
only what is specific to E3.
**Runs only after the W2 case-report corpus is sealed** (its sealed file hashed and committed).
Until then nothing of E3's primary runs.

Amendments after the freeze are dated, listed at the end, and never made because of a result.

## 1. Hypothesis

A deployment that keeps only the backends a clinic needs keeps the accuracy of the full
catalogue on that clinic's task. A deployment without outside access loses accuracy only in the
task families that need live sources, as predicted in advance (section 5).

## 2. Endpoints

**Primary.** Accuracy retained: phenotype core (Rcore) minus full registry (R30) on the sealed
W2 case-report corpus, mean case score, paired by case, per cluster model.

**Secondary.**
- Convergence: as registered for E3 in the per-stream table of `docs/prereg/README.md`
  (endpoint and model set). Computed here: the spread under Rcore minus under R30, and under
  Rcore minus under the best comparator server.
- Ratio core / full; tools indexed; listing tokens before the first question; calls per case.
- Offline registry (Roffline) on held-out GeneTuring. One pooled, pre-specified contrast per
  model (section 7):
  - mean(Roffline minus R30) over the items of the five families predicted "retained",
  - minus the same over the two families predicted "falls".
  - Per-family results are descriptive only.
- Haiku 5.5 on the primary set (paid).
- **Descriptive only:** the 25 held-out patient gene detection cases, Rcore against R30, cluster
  models. No test and no claim.
- Kidney and NDD registries (after E1).

## 3. Unit of analysis, n and power

- Unit: the case (GeneTuring: the item). Its score is the mean over passes; pairing is by case.
- Primary n: the W2 sealed set, n as registered by W2 (planned 200), cluster models, 3 passes.
- Power, assuming a per-case SD of the paired difference of about 0.35:
  - n = 200 gives a standard error of about 0.025.
  - Per model, non-inferiority at margin 0.10 with the 90% interval (one-sided alpha 0.05)
    has power of about 0.99 if the true difference is 0, and about 0.88 if it is -0.03. The
    decision rule and any multiplicity adjustment are in the README table.
  - If W2 seals fewer cases, the power is recomputed and stated in the announcement, before the
    run.
- GeneTuring offline: 175 held-out items, 25 per family.
  - The pooled contrast compares 125 items (predicted retained) with 50 (predicted falls). With
    a per-item SD of the difference of about 0.4, its 95% interval is about +/-0.13.
  - A per-family interval is about +/-0.2, which is why the families are descriptive only.

## 4. Arms and controls

All registry arms run on the second router instance shared with E1 and E2, one pinned version,
one registry file and one condition label per arm (`GFBENCH_ARM_TAG`). A withheld backend's
tools are absent from the listing and from search results, because they are not in the
registry. A test on the instance checks this before the run. Prompts are identical in every arm
except the tool surface (README prompt rule).

| Arm | Backends |
|---|---|
| R30 (full) | the production registry, 30 backends |
| Rcore (phenotype core) | HGNC, HPO, Mondo, Orphanet, ClinGen, GenCC, PanelApp |
| Roffline (offline only) | the 10 backends marked offline in `experiments/2026-12-w3/offline_backends.tsv`: ClinVar, GenCC, HGNC, HPO, MGI, MITOMAP, MOAlmanac, Mondo, Orphanet, STRchive |
| Closed book | none |
| Comparators | MARRVEL-MCP `81a3eba`, ToolUniverse 1.5.10 compact, BioMCP 0.9.3 (for the convergence contrast) |
| Rkidney, Rndd | Rcore plus Kidney-Genetics-DB or SysNDD. **Blocked with #71**; run on E1's sealed sets with ClinGen, GenCC, PanelApp and Orphanet withheld, as in E1 |

**Source records dropped (B7).**
- The source publication of every W2 case never appears in the prompt: not its PMID, PMCID, DOI
  or title.
- In every arm, the client drops from any tool result **every record that matches the source
  paper**: a whole article, abstract, passage, annotation or citation entry. Blanking only the
  identifier strings would leave the abstract and the gene readable.
- A record matches if any of these holds:
  - it carries the same PMID, PMCID or DOI (DOI compared in lower case);
  - its normalized title is similar to the source title. Normalized = lower case, letters and
    digits only, single spaces. Similar = word-set Jaccard similarity of **0.8 or more**.
- The matcher is `experiments/2026-12-w3/e3_source_filter.py`, with known-answer tests in
  `tests/test_w3_analysis.py`.
- Pre-run code, with a test: the client applies it per sample to records in tool results, with
  the case's source metadata. Dropped records are counted per sample and reported.

**Comparators (B12).** They run on the same sealed cases with the same cluster models and
passes. W2 runs these arms; E3 reuses them only if model, digest, passes and harness commit
match. Otherwise E3 runs them here at $0.

**Cut** (as in #77): a router instance per speciality beyond these files; a second hosted model;
the wrong-speciality negative control.

### Models and PAID vs CLUSTER

Models: the README panel.
- Cluster: Gemma 4 31B `17ba34c06c80`, gpt-oss 120B `714d86958b6e`, gpt-oss 20B `f38aa0c53da5`
  (21B total, 3.6B active, MXFP4) and Qwen3 8B `500a1f067a9f` (about 8B dense, Q4_K_M).
- Hosted: Claude Haiku 5.5, a small hosted model.
- Which models enter the decision rule and the convergence model set is fixed in the README's
  per-stream table, not here.

No arm sends a prompt-cache instruction; any provider-side caching is logged.

- Rcore, R30, closed book and comparators on the W2 sealed set, four cluster models: CLUSTER, $0.
- Roffline, R30 and closed book on held-out GeneTuring, four cluster models: CLUSTER, $0.
- Rcore and R30 on the 25-case descriptive set, four cluster models: CLUSTER, $0.
- Rcore and R30 on the W2 sealed set, Haiku 5.5, 1 pass, provider pinned: PAID.
  - Reason: it shows whether a hosted model loses more or less than the cluster models when the
    catalogue shrinks.
  - Cost: 2 x 200 samples x $0.02 = about $8 at the planning rate, about $3.60 at the logged
    $0.009.
  - Batches alternate the two arms in blocks of 25 cases, so a stop at the cap leaves paired
    data.
- Haiku flip rate on E3-like items: R30, 20 W2 development cases, 2 passes: 40 samples, about
  $0.80. Multi-turn case reports vary more than E1's curation lookups, so E1's flip rate is not
  borrowed.
- Roffline for Haiku: not run (cost). The offline reading rests on the cluster models.
- **E3 paid total: about $8.80 planned (about $4 at the logged rate), hard cap $9 (approved by the coordinator, 2026-11-26).** No flagship
  arm in E3.

## 5. Offline list and predicted family dependence (M11, committed now)

- `experiments/2026-12-w3/offline_backends.tsv`: for each of the 30 backends, read at its
  deployed release tag (from the router's fleet baseline), whether any data tool calls out at
  query time, with the hosts and the file and line as evidence.
  - Result: 10 offline, 20 not, 0 unclear.
  - Caveats in the file: STRchive downloads its pinned snapshot at start-up, and GenCC's
    background refresh is off in its container. HGNC and MGI each have a live fallback that is
    off by default.
  - An agent that did not write it checks it before the first E3 sample.
- `experiments/2026-12-w3/geneturing_family_backends.tsv`: the gold backends of each
  GeneTuring family and the prediction for Roffline, fixed before any run.
  - Retained: gene alias, gene name conversion, protein-coding genes, gene location (band),
    gene-disease association.
  - Falls: gene SNP association and SNP location, which need live dbSNP-backed tools; the
    ClinVar snapshot covers only rsIDs with a ClinVar record.
  - The prediction is tested only by the pooled contrast in section 7. No family is called
    "retained" or "falls" from its own interval.

## 6. Ground truth and circularity

- W2 cases: the published causal gene (W2's key, independent of GeneFoundry).
- GeneTuring: the existing key (NCBI-based).
- No item is built from GeneFoundry output or scored against it. Registry choice uses backend
  names only.

## 7. Tests and decision rule

- Primary, per cluster model: paired bootstrap over cases (10,000 draws, seed 20261126).
  - The one-sided non-inferiority p is the share of draws with Rcore minus R30 <= -0.10.
    Equivalently, the 90% interval's lower bound lies above -0.10.
  - **Decision rule, multiplicity and convergence model set: the E3 row of the per-stream
    table in `docs/prereg/README.md`.** That table wins over anything on this page.
- Offline, pooled contrast per model:
  - d = Roffline minus R30 per item;
  - contrast = mean d over the predicted-retained families minus mean d over the
    predicted-falls families;
  - bootstrap resamples items within each group, 10,000 draws, seed 20261126.
  - The prediction is supported if the 95% interval lies above 0. Per-family intervals are
    descriptive.
- Convergence: the README table's endpoint, with intervals.
- Analysis code: `experiments/2026-12-w3/e3_analysis.py` (`core`, `offline`), tested with known
  answers in `tests/test_w3_analysis.py`. It prints intervals, unadjusted p and, as a
  convenience, Holm-adjusted p; the README rule decides.

## 8. Exclusions (fixed now)

README exclusions, plus:
- Harness errors are retried with `--retry-on-error=3`.
- A case still failing in any arm of a model is dropped from all arms of that model and
  counted; above 10% the model's result is flagged.
- In Roffline, an upstream outage cannot affect offline backends; a failure there is scored, not
  excluded.

## 9. Fixed settings

README decoding and limits (protocol v3, temperature 0, `GFBENCH_MAX_TOKENS=16384`). Router
version and the registry files R30, Rcore and Roffline go in the run card.

**Sealed components (README M5).** Hashed by `seal_components.py` before the first sealed
sample: `experiments/2026-12-w3/w3_stats.py`, `e3_analysis.py`, `e3_source_filter.py`,
`offline_backends.tsv`, `geneturing_family_backends.tsv`, the registry files R30, Rcore and
Roffline, and the client code that applies the source filter.

## 10. Splits and hashing

- The W2 sealed set is hashed by W2 under the README rule; E3 cites that hash in its
  announcement.
- Held-out GeneTuring and the 25 held-out patient cases are hashed under the same rule.
- Development cases and items are used for set-up and the filter and blanking tests only. Each
  sealed set runs once, is announced first, and reports totals only.

## 11. Negative result

- Not retained: the decision rule fails. The paper reports the loss with its interval and does
  not call the small deployment equivalent.
- Offline: a family that departs from its prediction is reported as found, not explained away.
- The 25-case set never supports a claim either way.
