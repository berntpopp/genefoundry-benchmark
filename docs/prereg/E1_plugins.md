# E1 protocol: three servers plugged in by configuration

**Status:** registered, not started, not frozen. **Written:** 2026-11-26; revised the same day
after the adversarial review (findings B2, B3, B4, M2, M9 and minors) and after the owner's
decision of 2026-11-26 ("Yes, withhold both": Orphanet and PanelApp are withheld in E1), before
any item is built or any run. **Tracks:** bench issue #71 (blocked on the author's go), plan 06 section 4 (E1).
**Shared rules:** `docs/prereg/README.md` (models and provider pinning, passes and the flip
rate, estimand, convergence endpoint, decision rule, hashing, sealing, prompts). This page
follows those rules and states only what is specific to E1; where this page is silent, the
README applies.

Amendments after the freeze are dated, listed at the end, and never made because of a result.

## 1. Hypothesis

A source added to the router by a registry block alone, with no router code, raises accuracy on
questions that only it can answer. Accuracy on other questions does not move.

The three servers are separately developed servers that conform to the specification:
Phentrieve (free text to HPO terms), SysNDD (neurodevelopmental gene-disease curation) and
Kidney-Genetics-DB (kidney gene curation). **Disclosure:** the author develops all three
servers and the databases behind them. They are independent codebases (two languages, three
data models, none written against the router), which supports "heterogeneous servers plug in";
it does not support any claim about outside groups.

## 2. Endpoints

**Primary.** Plug-in gain: mean item score of arm 3 (R33) minus arm 2 (R30) on the pooled sealed
curation items (sets A and B, n = 80), per model.

**Secondary.**
1. Plug-in gain per set (A, B), per model.
2. Convergence: as registered for E1 in the per-stream table of `docs/prereg/README.md`
   (endpoint and model set). E1 has no comparator arm, because comparators serve ClinGen and
   GenCC, the truth sources, and cannot be blanked. The contrast computed here is the
   between-model spread under R33 minus under R30.
3. R33exp (search expansions and pinned entry points for the new tools), only if the search
   check triggers (section 4). It is always a secondary arm and never replaces R33.
4. Arm 2 answers split into correct, wrong and "source not available".
5. Search hit rate (a new-source tool in the first `search_tools` result) and call rate.
6. Non-interference on GeneTuring (section 4).
7. Calls and tokens per item; integration effort per server (registry lines, environment lines,
   router code lines changed, minutes), counted by script at a recorded router commit.
8. Agreement of each plug-in's own record with the truth (descriptive, after the run).
9. Phentrieve: note-to-gene accuracy with and without Phentrieve (set C).

## 3. Unit of analysis, n and power

- Unit: the item; its score is the mean over passes (README estimand). Pairing by item.
- Eligible pairs after withholding (the feasibility counts below): **231 NDD pairs (226 genes)
  and 79 kidney pairs (71 genes)**. The item caps of section 5 draw from them:
  - Set A, NDD curation: 60 items (20 development, 40 sealed).
  - Set B, kidney curation: 60 items (20 development, 40 sealed).
  - Primary n = 80 sealed items per model.
- **Feasibility (M9, counted 2026-11-26 from the free exports; `experiments/2026-12-w3/
  e1_feasibility.py`, counts in `e1_feasibility_counts.tsv`, export hashes printed by its
  `fetch` step).** Pairs that pass the truth rule (ClinGen plus an agreeing GenCC submitter
  that no arm re-serves) and lie in the plug-in's own curation: **NDD 231 pairs (226 genes;
  215 at least moderate, 16 not)**, **kidney 79 pairs (71 genes; 72 and 7)**. Adding the gap
  proxy (no Orphanet or PanelApp submission for the gene) leaves **6 NDD and 4 kidney pairs**:
  PanelApp and Orphanet cover almost every curated gene. Consequences, decided by the owner
  on 2026-11-26:
  - **Orphanet and PanelApp are withheld**, together with ClinGen and GenCC, in every tool
    arm on sets A and B (section 4). Both re-serve the curation of GenCC submitters.
  - The gap filter is therefore not used. The 231 and 79 pairs are the pool.
  - "No" items are scarce (16 NDD, 7 kidney). Item types are sized to that (section 5).
  - **Disclosed in the paper:** E1 measures the gain in a fleet of 26 backends, with
    ClinGen, GenCC, Orphanet and PanelApp removed. That is not the production fleet of 30.
    Panel curation already covers almost every curated gene, so the gain over the full
    production fleet is not measured and is likely smaller.
- **Power, per model, at two-sided alpha 0.05.** The decision rule and any multiplicity
  adjustment are in the README table.
  - With 80 items, a gain of 0.40 (45% of items gained, 5% lost) has a 95% interval of about
    +/-0.13 and power above 0.99.
  - A gain of 0.20 (25% gained, 5% lost) has an interval of about +/-0.11 and power about 0.94
    per model. Per set (n = 40) the interval is about +/-0.18. The withholding makes a large gain
  likely; HPO annotations can still answer some inheritance items in arm 2, which
  lowers the gain and is reported as found.

## 4. Arms and controls

All tool arms run on a second router instance of one pinned version; production is untouched.
Prompts are identical in every arm except the tool surface (README prompt rule; the closed-book
arm differs only in the one sentence that describes the tools, protocol v3). Each arm has its
own condition label (`GFBENCH_ARM_TAG`: `R30`, `R33`; on GeneTuring `S30`, the arm shared with E2,
and `R33`; suites are kept apart by log directory).
**Withholding is the same in every tool arm on sets A and B**: `clingen_`, `gencc_`,
`panelapp_` and `orphanet_`, plus Phentrieve's LLM tool. Closed book has no tools.

| Arm | Registry | Withheld (client filter) | Sets |
|---|---|---|---|
| 1 Closed book | none | n/a | A, B |
| 2 Before (R30) | production registry | `clingen_`, `gencc_`, `panelapp_`, `orphanet_` | A, B |
| 3 After (R33) | R30 plus the three blocks | the same four | A, B |
| Non-interference (S30, R33) | R30 against R33 | nothing | GeneTuring |
| Phentrieve | R30 against R33 | Phentrieve's LLM tool | C |

**Leak control (B4).**
- Plug-in outputs: every field that carries a ClinGen, GenCC, G2P or PanelApp classification
  or inheritance (SysNDD's comparison tables, Kidney-Genetics-DB's per-source evidence for
  those four sources) is blanked in the client, as the benchmark already blanks echoed ClinVar
  classes. Only each plug-in's own curation reaches the model.
  - **SysNDD:** its own curated entity records (category, inheritance, disease, as reviewed by
    SysNDD curators). Its aggregation of other sources is withheld or blanked: the comparison
    tables and tools listing Gene2Phenotype, PanelApp, Radboudumc, SFARI, NDD GeneHub,
    Orphanet and OMIM NDD status. The primary uses only pairs answerable from the entity
    records.
  - **Kidney-Genetics-DB:** only its raw Literature and DiagnosticPanels evidence rows. Every
    precomputed aggregate is blanked, because it is built over all sources, including the
    withheld ones: evidence score, tier, evidence group, source count and source list. So is the
    per-source evidence for ClinGen, GenCC and PanelApp.
- Every other backend: any echoed ClinGen or GenCC classification (for example Open Targets'
  ClinGen and Gene2Phenotype evidence) is blanked the same way, for all non-withheld backends,
  not a chosen few.
- The field list is fixed from the tool schemas and development outputs, committed with a test
  (synthetic results with each field present come back blanked) before the first sealed
  sample. Pre-run code: the client filter still lets `search_tools` name withheld tools; the
  filter is extended to drop them from search results too, with a test.
- Phentrieve's LLM-assisted tool sends text to a hosted model; it is withheld in every arm.

**What the withholding does to the non-interference arm.**
- Nothing is withheld there. It compares the production registry with and without the three
  blocks on GeneTuring, where the key is NCBI-based and no withheld source holds a truth record.
- So it tests whether the three blocks disturb the production catalogue that users get. It
  does not cover the reduced 26-backend fleet in which the curation gain is measured. The paper
  says so.
- It also keeps the GeneTuring R30 arm identical to E2's S30 arm, which is shared.
- Withholding Orphanet and PanelApp on GeneTuring would remove tools that some
  gene-disease items use, and would confound interference with removal. That is why it is not
  done.

**Search check and R33exp.** If R33 fails the search check on development items (a new-source
tool in the first search result in under 80% of samples), one extra arm runs:
- R33exp, with search expansions and pinned entry points for the new tools.
- It is a secondary arm, reported beside R33, and never replaces it. The primary stays the
  zero-code R33.
- **Cut** (as in #71): the server mounted alone.

### Models and PAID vs CLUSTER

Cluster = BIH, Ollama, no fee, 3 passes (README). Hosted = OpenRouter, provider pinned
(`order`, `allow_fallbacks: false`), 1 pass on sealed items, 2 passes on development items for
the flip rate (README). No arm sends a prompt-cache instruction (`cache_control`); provider-side
caching, if any, is the same for every arm and its counts are logged. Planning cost per Haiku
sample: $0.02 with tools, $0.003 closed book (logged: $0.009 per tool sample; doubled for margin).

| Model | Size as published | Where | Arms | Cost |
|---|---|---|---|---|
| Gemma 4 31B (`gemma4:31b`, `17ba34c06c80`, Q4_K_M, context 65,536) | 31B dense | CLUSTER | all | $0 |
| gpt-oss 120B (`gpt-oss:120b`, `714d86958b6e`, MXFP4, context 131,072) | 117B total, 5.1B active | CLUSTER | all | $0 |
| gpt-oss 20B (`gpt-oss:20b`, `f38aa0c53da5`, MXFP4, context 131,072) | 21B total, 3.6B active | CLUSTER | all | $0 |
| Qwen3 8B (`qwen3:8b`, `500a1f067a9f`, Q4_K_M, context as in the README panel) | about 8B dense | CLUSTER | all | $0 |
| Claude Haiku 5.5 (`anthropic/claude-haiku-5.5`) | not published | PAID | 1, 2, 3 on A+B; non-interference | see below |

Haiku 5.5 is a small hosted model (README terminology). Which models enter the decision rule
and the convergence model set is fixed in the README's per-stream table, not here. **E1 has no
flagship (Opus 5.5) arm** (coordinator's decision, 2026-11-26; priced at about $80 and not
run).

Paid lines:
- Haiku, development A+B: 40 items x 2 passes x (2 tool arms + closed book): about $3.40.
- Haiku, sealed A+B: 80 items x 1 pass x (2 tool arms + closed book): about $3.40.
- Haiku, non-interference: R33 on all 350 GeneTuring items and R30 on the 175 development items
  (R30 on the 175 sealed items is the E2 S30 arm, same instance, registry and version, shared):
  525 samples, about $10.50.
- **E1 paid total: about $17.30, hard cap $25.**

## 5. Sets and ground truth

No item is built from GeneFoundry output, and no item is scored against GeneFoundry output.
Truth never comes from a plugged-in database.

**Set A, NDD curation (60).** Built by a seeded script (README builder rules) from dated
releases:
- Truth: the ClinGen gene-disease validity export, plus agreement from at least one GenCC
  submitter that no arm re-serves: not ClinGen, G2P (served through SysNDD), Orphanet, either
  PanelApp, OMIM (mirrored by HPO and Mondo) or Radboudumc (ingested by SysNDD). OMIM and
  Radboudumc are not submitters in the 2026-11-26 export, so the counts are unchanged.
  Agreement means the same band (at least moderate, or not) and, for inheritance, the
  same mode. Any disagreement among eligible sources removes the pair. Release dates and
  SHA-256 of both exports are recorded in the build manifest.
- Scope: Mondo "neurodevelopmental disorder" subtree or HP:0012759 (Mondo and HPO releases
  recorded). The scope test never reads SysNDD.
- Primary pairs: those inside SysNDD's own curation (the plug-in has an entity for the gene);
  membership is read from the public SysNDD export, never through the MCP server, and is used
  for selection only, never as truth.
- Item types: 40 inheritance items ("What is the mode of inheritance of GENE in DISEASE?") and
  20 evidence items ("Does at least moderate evidence support GENE as a cause of a
  neurodevelopmental disorder?"; 10 yes, 10 no).

**Set B, kidney curation (60).** The same build, with:
- Scope: Mondo "kidney disease" subtree or a ClinGen kidney gene curation expert panel.
- Primary pairs: genes with Literature or DiagnosticPanels evidence in Kidney-Genetics-DB's
  public gene list (selection only).
- Item types: 30 inheritance items, 20 disease-group items ("Which kidney disease group?"; truth
  = the ClinGen kidney expert panel that made the curation, mapped by a committed table) and 10
  evidence items (5 yes, 5 no; only 7 "no" pairs exist).
- Kidney-Genetics-DB's own score, tier and source count are never asked.

**Set C, note to gene (Phentrieve).** Truth: the published causal gene of each case. Vignettes
come from the sealed W2 case-report corpus by a fixed template, HPO identifiers and labels
removed, including the non-English stratum. Cluster models only. Run only after W2 is sealed; if
it is not, set C reports integration and search hit rate only.

**Audit.** An agent that did not build the sets checks every development item against the cited
release files before any model sees it.

**Scoring.** Rule-based: inheritance and group by exact class after a committed synonym table;
evidence yes or no. "Source not available" scores 0. No LLM judge.

## 6. Tests and decision rule

- Estimand and interval: README (mean item score, paired item bootstrap, 10,000 draws, seed
  20261126). The primary contrast per model is R33 minus R30 on the pooled sealed items.
- **Decision rule, multiplicity and convergence model set: the E1 row of the per-stream table
  in `docs/prereg/README.md`.** That table wins over anything on this page.
- Non-interference: TOST at margin 0.05 with the two-sided 90% interval, per model.
  - n = 350: all GeneTuring items (development and sealed). The two arms differ only by three
    registry blocks, so development use of these items does not favour either arm.
  - Power at a true difference of 0: about 0.8 at 10% discordant items, and only about 0.35 at
    20% discordant items.
  - Three cluster passes lower the item noise. A failed TOST with an interval around zero is
    reported as "not shown", not as interference.
- Convergence: the README table's endpoint, with intervals.
- Analysis code: `experiments/2026-12-w3/e1_analysis.py` (`curation`, `noninterference`),
  tested on synthetic data with known answers in `tests/test_w3_analysis.py`. It uses the
  README's `--seed`.
  - It prints per-model intervals and unadjusted p, and also Holm-adjusted p as a convenience
    output.
  - The decision is taken by the README table's rule from these outputs.

## 7. Exclusions (fixed now)

README exclusions, plus:
- Items removed by the agreement rule or the audit, before any run (counted).
- Samples: harness errors are retried with `--retry-on-error=3` (as in
  `scripts/run_final_panel.sh`).
- An item still failing in any arm of a model is dropped from all arms of that model and
  counted; above 10% the model's result is flagged, not replaced.

## 8. Fixed settings

README decoding and limits (protocol v3: 40 messages, 300 s working time, temperature 0,
`GFBENCH_MAX_TOKENS=16384`). Router: one pinned version; commit, registry files and backend
versions in the run card. Plug-in servers: published images at recorded digests; SysNDD release
fixed by the author. Digests are checked against `run.env` at job start.

**Sealed components (README M5).** Hashed by `seal_components.py` before the first sealed
sample: `experiments/2026-12-w3/w3_stats.py`, `e1_analysis.py`, `e1_feasibility.py`,
`e1_feasibility_counts.tsv`, `src/gfbench/conditions.py`, and, once written, the E1 synonym
table, the kidney disease-group map and the blanking field list with their tests.

## 9. Splits and hashing

- Split by gene (no gene on both sides), development 20 + 20, sealed 40 + 40.
- Sealed files: hashed under the README rule (canonical id, input and target, and the whole
  file) and committed before the first sealed sample; never read by hand.
- GeneTuring: the existing splits, hashed under the same rule.
- Development items decide the search check and the blanking list. The sealed set runs once,
  is announced first, and reports totals only.

## 10. Negative result

- Not supported: no primary model shows the gain under the decision rule. The paper says the
  source was reachable but did not raise accuracy, with the search hit rate beside it.
- A gain shown here holds for the 26-backend fleet only. The paper never states it as a gain over
  the production fleet of 30, which already serves panel curation.
- Interference: the 90% interval leaves +/-0.05. This is reported as a cost of plugging in.
- Router code lines changed above zero: the sentence "by configuration alone" is not used.
- A small gain on set C for the hosted models is expected and accepted in advance.
- All of these are reported with the same prominence as a positive result.
