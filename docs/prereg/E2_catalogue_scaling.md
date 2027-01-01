# E2 protocol: tool search as the catalogue grows

**Status:** registered, not started, not frozen. **Written:** 2026-11-26; revised the same day
after the adversarial review (findings B2, B3, B5, B6, B12, M2, M10 and minors), before any
Part A or Part B run. **Tracks:** bench issue #76, plan 06 section 4 (E2).
**Shared rules:** `docs/prereg/README.md` (models and provider pinning, passes and the flip
rate, estimand, convergence endpoint, decision rule, hashing, sealing, prompts). This page states
only what is specific to E2.

Amendments after the freeze are dated, listed at the end, and never made because of a result.

## 1. Hypothesis

Tool search keeps selecting the right tool as the catalogue grows from 5 to 30 backends and on
to about 800 to 1,000 tools with realistic decoys, and task accuracy through search holds with it.

## 2. Endpoints

**Primary (Part A).** Change in hit@5 between the full catalogue (30 backends, 344 tools) and
the largest decoy catalogue of each series, on the **primary paraphrased task set (v2, section
5.1)**, equal-footing index
(section 5.4), paired over tasks: delta = hit@5(30 + decoys) - hit@5(30). Two primary
comparisons: series D1 (other domains, up to 999 tools) and D2 (overlapping genetics tools, up
to about 794 tools).

**Secondary.**
- Part A:
  - the same on the v1 paraphrase and on the original held-out task set;
  - the production index (expansions on);
  - hit@1, MRR, the spread over draws;
  - the false-confident rate on the negative tasks.
- Part B:
  - accuracy per arm, and S60 minus S30 (TOST);
  - the **first tool chosen**: share of items whose first data-tool call goes to a decoy, and
    share that goes to a gold backend of the GeneTuring family
    (`experiments/2026-12-w3/geneturing_family_backends.tsv`);
  - listing tokens before the first question, tokens and cost per item, and the share ending at
    a limit or overflowing the context.
- Convergence: as registered for E2 in the per-stream table of `docs/prereg/README.md`
  (endpoint and model set). Computed here: the spread under S60 minus under S30, and under S30
  minus under the best comparator server.

## 3. Unit of analysis, n and power

- Part A: the discovery task. 260 tasks (195 with a gold tool, 65 negatives), in three task sets
  of the same ids: original, paraphrase v2 (primary) and paraphrase v1. Per task, hit@5
  is averaged over the 20 draws of a size; the bootstrap resamples tasks.
- Part A power.
  - Assume a per-task SD of the change of about 0.3. Then 195 tasks give a standard error of
    about 0.021 and a 90% half-width of about 0.035.
  - Per series, at one-sided alpha 0.05 (the 90% interval), power to show non-inferiority at
    margin 0.05 is about 0.75 if the true change is 0, and about 0.4 if it is -0.02. Any
    multiplicity adjustment is set in the README table and lowers these figures.
  - This is said now: a small real fall will usually read "not shown", not "holds".
- Part B: held-out GeneTuring, 175 items. TOST at margin 0.05 with the 90% interval. Power at a
  true difference of 0 is about 0.8 at 5% discordant items and about 0.35 at 10%. Three cluster
  passes lower the item noise; one hosted pass does not. A failed TOST with an interval around
  zero is "not shown".
- Flat arms (cluster): a 70-item subsample, 10 per family, chosen by the lowest SHA-256 of the
  item id within each family. They show a fall or an overflow, not a small difference.

## 4. Arms and controls

All model arms run on the second router instance shared with E1 and E3, one pinned version, one
registry file and one condition label per arm (`GFBENCH_ARM_TAG`). Prompts are identical in
every arm except the tool surface (README prompt rule).

| Arm | Catalogue | Surface | Expansions |
|---|---|---|---|
| S5 | R5: the 5 backends most called in the development GeneTuring logs of the GeneFoundry arm (counted by script, development logs only, fixed before any Part B run) | search | builtin |
| S30, S30off | R30, the production registry | search | builtin; off |
| S60, S60off | R60: R30 plus the D2 decoy backends from a stub server | search | builtin; off |
| F5, F30 | R5, R30, every tool listed by the client | flat | n/a |
| Comparators | MARRVEL-MCP `81a3eba`, ToolUniverse 1.5.10 compact, BioMCP 0.9.3, documented stdio configuration | own | n/a |

**Decoys in Part B (B5).**
- One stub server lists the real decoy definitions, one endpoint per decoy backend.
- It answers every call with a schema-valid but non-informative result in the decoy's own
  envelope. That is the minimal valid instance of the decoy's output schema when it has one,
  else `{"results": [], "total": 0}`. It is identical in form across decoys, so a wrong pick
  is not revealed as an error and is not retried for that reason.
- The first tool chosen is scored (section 2) as well as the final answer.
- The router is unchanged; the stub is registry configuration.

**Expansions (M10).** The expansion setting is a pre-specified two-level factor in both parts:
`off` (equal footing, because decoys have no expansions) and `builtin` (production; it favours
the 30). In Part A both levels are scored, and `off` is primary. In Part B the cluster models run
S30/S60 at both levels. Haiku runs `builtin` only, because S30 at `builtin` is shared with E1 and
E3 and a second level would exceed the cap. Comparisons are made within one level only.

**Comparators (B12).** On held-out GeneTuring with the cluster models, 3 passes. They exist for
the convergence contrast and are free. The existing hosted comparator arms are not reused,
because they ran a different model set.

**Cut:** F60 (the expensive arm; F5/F30 show the trend); a second hosted model in Part B.

### Models and PAID vs CLUSTER

Models: the README panel.
- Cluster: Gemma 4 31B `17ba34c06c80`, gpt-oss 120B `714d86958b6e`, gpt-oss 20B `f38aa0c53da5`
  (21B total, 3.6B active, MXFP4) and Qwen3 8B `500a1f067a9f` (about 8B dense, Q4_K_M).
- Hosted: Claude Haiku 5.5, a small hosted model.
- Which models enter the decision rule and the convergence model set is fixed in the README's
  per-stream table, not here.

Cluster arms run 3 passes. The hosted arm runs 1 pass
with the provider pinned. Its flip rate is taken from E1's two-pass development runs (same model,
provider and harness). No arm sends a prompt-cache instruction; any provider-side caching is
logged.

- Part A, both task sets, both indexes: workstation CPU, no model, $0.
- S5, S30, S30off, S60, S60off, F5, F30 and the three comparators, all four cluster models:
  CLUSTER, $0. A listing over the context is a result with its token count; it is not rerun.
- S30 and S60, Haiku 5.5: PAID. Reason: the scaling claim must also hold for a hosted model,
  where context is not the limit. Cost: 2 x 175 samples x $0.02 = about $7.
  - S30 is shared with E1 (non-interference) and E3 (offline partner).
  - Batches alternate S30 and S60 in blocks of 25 items, so a stop at the cap leaves paired
    data.
- **E2 paid total: about $7, hard cap $8.** No flagship arm in E2.

## 5. Part A, fully specified ($0)

### 5.1 Inputs, pinned

Router genefoundry-router 0.14.16, commit `2f5ba4d`:

| File | SHA-256 |
|---|---|
| `tests/discoverability/heldout_tasks.yaml` (260 tasks, original set) | `ef22f798ca4bdcb6748f16954f4859f52c2b180233e9101e05036ae34f2cc5a3` |
| `tests/discoverability/catalog.json` (344 tools, 30 backends) | `eec2425f43888cf379a22de999dd2e987093e8d17c9c5348ad4904f9ba27f854` |
| `genefoundry_router/data/tool-expansions.json` | `19695110b314771fd10b2f64424789b573b4dc9dc1788d4a07b7f76462f69726` |

**Paraphrased task sets (B6).** Two blind paraphrases of the same 260 ids exist.

| Set | File (SHA-256) | Writer saw | Jaccard with original | Share of words in gold descriptions |
|---|---|---|---:|---:|
| v1 | `e2_paraphrased_tasks.yaml` (`5b7df7f2...82c`) | id, category, original wording, gold tool names; told to avoid gold-name words | 0.412 | **0.342** |
| v2 | `e2_paraphrased_tasks_v2.yaml` (`87928d04...9c09`) | id and original wording only; no gold tool names, no server names in its input; told to write from the clinical situation | 0.434 | 0.379 |
| original | router `heldout_tasks.yaml` | n/a (labelled from GeneFoundry descriptions) | 1.000 | 0.448 |

- Both writers were separate Claude agents on 2026-11-26. Neither was allowed to open any tool
  description, catalogue, search code, expansion file, router file or the web, and each reports
  opening only its input file.
- Their session context listed GeneFoundry backend and pinned tool names (the host's server
  instructions), without descriptions. Both say they did not use them. This limit cannot be
  removed in this environment.
- Coupling is measured by `experiments/2026-12-w3/e2_paraphrase_overlap.py`
  (`e2_paraphrase_overlap.tsv`), before any Part A score.
- **Primary: v2. Secondary: v1 and the original.** Coordinator's decision, 2026-11-26,
  before any Part A score.
  - Reason: the review asked for a re-paraphrase blind to gold tool names and server names, and
    v2 is the only set whose writer saw neither.
  - v1 has the lower share of words in the gold descriptions (0.342 against 0.379). Part of that
    comes from avoiding gold-name words it was shown, which is itself a coupling to the tools.
  - An earlier draft of this page ranked the sets by that share. It was replaced by this decision
    before any score existed.
  - Both sets are reported in the same tables.
- v2 adds clinical context to three queries (`h-concrete-mito`, `h-concrete-sv-gene`,
  `h-concrete-cnv-pvs1`) without changing the need or identifiers. They are kept as written.

The original set was labelled from GeneFoundry's descriptions, lives in the router repository
and had aggregate hit rates reported during development. That is why it is secondary.

Decoy definitions, pinned:
- ToolUniverse 1.5.10: the 2,734 tools its compact mode loads (`tools/tooluniverse_loaded.json`),
  with name, description and parameter schema from the package's `data/*.json`;
- MARRVEL-MCP `81a3eba` (44 tools) and BioMCP 0.9.3 (7 tools), from their tools/list exports in
  `experiments/2026-12-w3/tools/`.

### 5.2 Decoy series

A decoy backend is one upstream provider (one ToolUniverse data-file family, MARRVEL-MCP, or
BioMCP). Its namespace is the provider name, lower case `[a-z0-9]`, and its tools are
`<namespace>_<tool>`, cut to 64 characters, as the router names them.

- **D2, overlapping genetics.** Providers whose upstream source is one of the 30 backends'
  sources, or a genetics variant, gene or phenotype resource (fixed list in the decoy
  manifest), plus MARRVEL-MCP and BioMCP: about 450 tools, so **344 + about 450, about 794
  tools** at full size.
- **D1, other domains.** Every other loaded ToolUniverse provider (drugs and labels, chemistry,
  structures, trials, imaging, ecology, general literature): about 2,000 tools, of which 655
  are drawn. Their descriptions share words such as gene, variant, disease and protein, so
  search is not trivially easy.
- The decoy manifest (provider, series, tool count, source file, licence) is built by a
  committed script and reviewed by an agent that did not write it, both before any Part A score.
  A disputed provider goes to D2.
- Decoys never become gold. In the strict score (primary), a decoy that would serve a task is a
  miss. In the lenient score it counts as a hit when the manifest marks it equivalent to a gold
  tool; equivalence is coded from the definitions before scoring.

### 5.3 Sizes and draws

Seed 20261126; all random choices use `random.Random(seed + draw)`.

- **Subsets of the 30 backends.** Sizes 5, 10, 20 and 30.
  - For draw d (1 to 20) and task t, let G be the backends of t's expected tools, in listed
    order, and draw a permutation P of the 30 backends.
  - The catalogue of size k is G plus the first k - |G| backends of P that are not in G. If
    |G| >= k, it is the first k of G.
  - So catalogues are nested within a draw and always hold a gold backend. Size 30 is one
    catalogue.
- **Decoy sizes.** The 30 backends plus D decoy tools:
  - D1: D in {165, 330, 655}, giving about 509, 674 and 999 tools;
  - D2: D in {165, 330, all of D2}, giving about 509, 674 and about 794 tools.
  - In each draw a permutation of the series' decoy backends is drawn, and whole backends are
    added in that order until the count reaches D. Nested within a draw.
- Negative tasks run on the same catalogues.

### 5.4 Index and scoring

- The router's own engine (`genefoundry_router.devtools.discoverability` and the production
  BM25 search), never a reimplementation.
- Reranker off (`GF_SEARCH_RERANK=off`, the production default). Only `search_tools` results are
  scored, not pinned entry points.
- Index levels: `GF_SEARCH_EXPANSIONS=off` (primary, equal footing) and `builtin`
  (secondary, production).
- hit@k = 1 if any expected tool is in the top k; default `limit` 5.
- The runner writes one row per task, draw and catalogue (format in the header of
  `experiments/2026-12-w3/e2_analysis.py`). Tests before scoring:
  - nested catalogues keep G and grow;
  - decoys are never gold;
  - size 30 at `builtin` on the original set reproduces the router's own BM25 held-out report
    within rounding.

## 6. Tests and decision rule

- Part A primary, per series: paired bootstrap over tasks (10,000 draws, seed 20261126).
  - The one-sided non-inferiority p is the share of draws with delta <= -0.05. Equivalently,
    the 90% interval's lower bound lies above -0.05.
- Part B: S60 minus S30 per model, TOST at +/-0.05 with the 90% interval.
- **Decision rule, multiplicity (across series and models) and convergence model set: the E2
  row of the per-stream table in `docs/prereg/README.md`.** That table wins over anything on
  this page.
- Convergence: the README table's endpoint, with intervals.
- Analysis code: `experiments/2026-12-w3/e2_analysis.py` (`parta`, `partb`,
  `first_tool_scores`), tested with known answers in `tests/test_w3_analysis.py`. It prints
  intervals, unadjusted p and, as a convenience, Holm-adjusted p across the two series; the
  README rule decides.

## 7. Exclusions (fixed now)

README exclusions, plus:
- Part A: a task whose expected tools are all absent from the pinned catalogue is dropped and
  counted.
- Part B:
  - harness errors are retried with `--retry-on-error=3`;
  - an item still failing in any arm of a model is dropped from all arms of that model and
    counted;
  - above 10% dropped, the model's result is flagged.
- A flat listing over the context is a result (overflow), not an exclusion.

## 8. Fixed settings

README decoding and limits (protocol v3, temperature 0, `GFBENCH_MAX_TOKENS=16384`). The
router version, the registry files R5, R30 and R60, the stub server commit and the decoy
manifest hash go in the run card.

**Sealed components (README M5).** Hashed by `seal_components.py` before the first scored
Part A task or Part B sample: `experiments/2026-12-w3/w3_stats.py`, `e2_analysis.py`,
`e2_paraphrased_tasks.yaml`, `e2_paraphrased_tasks_v2.yaml`, `e2_paraphrase_overlap.py`,
`e2_paraphrase_overlap.tsv`, `geneturing_family_backends.tsv`, `tools/*.json`, and, once
written, the decoy manifest, the Part A runner and the decoy stub server.

## 9. Splits and hashing

- Part A: the original and paraphrased task sets are hashed above. The decoy manifest is hashed
  and committed before scoring.
- Part B: held-out GeneTuring, hashed under the README rule. The flat subsample is fixed by the
  rule in section 3.
- Development GeneTuring is used for set-up, the S5 choice and stub checks. The held-out set
  runs once, is announced first, and reports totals only.

## 10. Negative result

- Search does not hold in a series: the paper reports the fall of hit@5 with size for that
  series, and the tool count where it starts.
- Part B: S60 minus S30 outside +/-0.05 is a cost of a larger catalogue. A failed TOST around
  zero is "not shown".
- Decoys chosen first in many items, with the final answer intact: reported as a cost in calls
  and tokens, not hidden by the accuracy.
- Flat listing runs on the cluster models only, so no flat result is claimed for a hosted
  model. If F30 holds for a cluster model, the claim narrows to cost. This wording is fixed now:
  "Listing every tool worked for MODEL at 30 backends but cost N tokens per question; tool
  search kept accuracy at a fraction of that cost."
