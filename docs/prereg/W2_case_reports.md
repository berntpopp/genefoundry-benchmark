# W2 protocol: finding the causal gene in recent case reports

**Status:** Frozen 2026-11-27 (bundle hash in frozen_texts.sha256). Revised 2026-11-26 after the
review (blockers W1 to W5, majors M1 to M9, minors G11, G16, G19). No masking and no model run has happened.
**Tracks:** bench issues #72 (corpus), #73 (masking), #74 (model-free pipeline), #75 (model runs);
manuscript plan `02_case_report_evaluation.md`.
**Shared rules:** `docs/prereg/README.md` (models and digests, provider pinning, passes and flip
rate, caching, prompts, estimand, decision rules, floor rule, hashing, sealing, exclusions,
negative results, paid budget rules). This page states what is specific to W2. Where it departs
from the README, the line says so and gives the review finding behind it.
**E3 depends on this corpus:** E3 runs on the W2 sealed set.

Amendments after the freeze are dated in `docs/prereg/AMENDMENTS.md` and never made because of a
result. A finding ID in brackets, e.g. [W1], names the review item that a rule answers.

## 1. Target population and hypotheses

**Target population [M2].** Recent (first published 2026-07-01 to 2026-11-30), open-access,
English-language case reports of one living or deceased patient with a germline Mendelian
diagnosis in one gene, found by a case-report query of Europe PMC. Inherited cancer-predisposition
syndromes are in; somatic, tumour-tissue and polygenic findings are out. The results speak for
published, sequencing-solved single-patient reports, not for unsolved clinical cases.

- **H1 (primary).** For every cluster model, top-1 with GeneFoundry and Phentrieve (arm C) is
  higher than closed book (arm A) on the same masked case texts.
- **H2 (secondary to H1; joins the pooled headline test).** With GeneFoundry the four cluster
  models converge more than with the best comparator server, matched on Phentrieve.
- H3. Adding Phentrieve by configuration raises top-1 over GeneFoundry without it (C minus B).
- H4. What a model with GeneFoundry adds over the model-free pipelines (D, E, L), as estimates.

## 2. Endpoints and scoring

- **Case score:** 1 if the gold gene is first in the model's ranked list of 10 genes, else 0;
  averaged over passes. Top-5, top-10 and mean reciprocal rank (rank above 10 scores 0) are
  secondary.
- **Gene matching [M7]:** the answer symbol is matched against the gold gene's approved HGNC
  symbol, then its previous symbols, then its aliases, but an alias counts only if it maps to one
  approved gene; an ambiguous alias scores a miss. Pinned HGNC file of the snapshot (section 6).
  The number of answers matched through a previous symbol or an alias is reported per arm.
- **Unrankable cases [M7, G17]:** a case whose gene has no HPO disease in the snapshot is scored
  normally in every arm. Only pipelines that rank from HPO annotations cannot reach it; that is a
  property of those pipelines, not a rule. Results are also given for the rankable stratum.
- A parse failure, empty answer or sample stopped at a limit scores 0 (README rule 3).
- **Primary:** arm C minus arm A, paired difference in mean case score on the sealed set, per
  cluster model.
- **Secondary (each labelled "unadjusted" unless a Holm family is named) [M8]:** the same for
  top-5, top-10, MRR; C minus B; C minus D, C minus E, C minus L; GeneFoundry minus each
  comparator per model (Holm within this family, README); C minus C-lit; paid models; strata.
- **Process:** calls, tokens, cost, share at a limit, Phentrieve call rate in arm C, valid HPO
  identifiers in tool calls, records dropped by the leak filter (section 9), alias matches.

## 3. Decision rules (row for the README table, added there when W2 is registered)

| Stream | Primary | Kind | Test per model | Claim made if | Convergence |
|---|---|---|---|---|---|
| W2 | C minus A, top-1, sealed cases from 2026-07-01 | IU | 95% interval | interval above 0 for every cluster model | H2 below; W2 joins the pooled headline test |

No McNemar test and no Holm across models (README). Null and negative results are reported as
"not shown" with their intervals (README).

**H2, one metric [W4].**
- Metric: between-model SD of top-10 accuracy over the four cluster models.
- Contrast: arm C (GeneFoundry + Phentrieve) against arm FP (comparator + the same Phentrieve
  server), matched on Phentrieve. If the harness cannot give a comparator the Phentrieve server
  as a second server, the contrast is arm B against arm F (both without Phentrieve). Which one
  applies is fixed by a dry run on development cases, logged before any sealed sample.
- Best comparator: the comparator with the highest point-estimate mean top-10 over the four
  models on the **development** cases, fixed before the sealed run. Overrides the README's
  per-draw re-selection [W4]; the README floor rule still applies.
- Claim "models converge with GeneFoundry" only if all hold: (1) the 95% upper bound of
  SD(C) minus SD(ref) is below 0 on the probability scale and (2) on the Haldane-Anscombe logit
  scale; (3) non-degradation: gpt-oss 120B, the largest model, has top-10 under C minus under
  ref with a 95% lower bound above −0.05; (4) copying check: for every cluster model, either its
  arm-C top-10 beats arm D (95% interval above 0) or the mean overlap of its top-10 list with
  arm D's list is below 0.5. The per-model overlap with D is reported in every case.
- Pooled headline: W2's SD contrast joins W4-1 to W4-4 in `pooled_convergence`, equal weight
  per stream (five streams), with W2's reference fixed as above.
- **Power [W4]:** by simulation (`experiments/2026-12-w2-case-reports/power_h2.py`, registered
  estimator, 200 simulations, 500 draws, one effective pass, assumed accuracies). Comparator
  accuracies .45/.55/.30/.20 against GeneFoundry .55/.60/.50/.45 (SD halves): power **0.16** at
  120 sealed cases and **0.42** at 180. Same spread: 0.00 at both. **W2 alone is underpowered
  for H2**; it is stated as such, and the claim rests on the pooled test.

## 4. Unit, accrual, n and precision [W3]

- **Unit:** one case = one publication = one patient. Pairing and resampling by case; bootstrap
  as in the README (10,000 draws, seed 20261126). Sensitivity: resampling by gene, and by journal
  [M8].
- **Accrual rule, fixed now:** papers first published 2026-07-01 to 2026-11-30, corpus built on
  2026-12-05 with the registered builder. n = every case that passes the rules and the owner's
  check. No extension after any result. The build of 2026-11-26 in this commit is a preview.
- **Preview (2026-11-26, papers to 2026-11-26):** 1,457 records, 425 candidates before the
  owner's check (195 from 2026-09-01), 374 genes, 298 flagged. Funnel in
  `experiments/2026-12-w2-case-reports/sampling_stats.md`. If about half pass the check, the
  sealed set is near 190.
- **Development n = 20** (lowest SHA-256 of private seed + PMID). Everything else is sealed.
- **Precision at SD 0.5** of the paired per-case difference (about 30% discordant cases):

| Sealed n | 95% half-width, paired difference | Minimum detectable difference (80% power, two-sided 0.05) |
|---|---|---|
| 100 | ±0.098 | 0.140 |
| 150 | ±0.080 | 0.114 |
| 200 | ±0.069 | 0.099 |

  The achieved n, half-width and minimum detectable difference are restated in the run
  announcement, before the first sealed sample.
- Strata with fewer than 20 cases are descriptive only [M2].

## 5. Corpus

### 5.1 Search and windows [M4]

- Builder `experiments/2026-12-w2-case-reports/build_corpus.py` (query, cues and rules in the
  file). Free sources only: Europe PMC (search, licence, preprints), PMC efetch (JATS), PubTator3,
  NCBI E-utilities, HPO, Orphanet, HGNC.
- Query: case-report cue AND a test cue (exome, genome, panel, Sanger, microarray, MLPA,
  long-read, methylation, repeat expansion) AND a variant cue (variant, mutation, deletion,
  duplication, expansion, copy number) AND a genotype cue (zygosity, de novo, copy number,
  microdeletion, repeat expansion, imprinting, uniparental disomy, mitochondrial, mosaic, X-linked,
  autosomal) [W3c].
- **Primary window: from 2026-07-01** (owner). All cluster models have training cutoffs of
  January 2025 or earlier (README), so every case is after their cutoffs.
- **Paid models (Haiku 5.5, Opus 5.5 cutoff June 2026; GPT-6 Luna May 2026):** their primary
  analysis uses the cases from 2026-09-01; the full window is their sensitivity analysis.
- The 2026-09-01 subset is a sensitivity stratum for every model. Each case is labelled before or
  after each model's cutoff.
- **Licences [M5]:** every Creative Commons licence, including CC BY-NC and CC BY-NC-ND (owner).
  No CC BY-only subset. Licence is reported descriptively. Masked texts are never shared; only
  PMIDs and DOIs and the masking procedure are published.

### 5.2 Truth

- The gold gene is the gene the authors report as causal, as an approved HGNC symbol and ID. The
  builder proposes a candidate (PubTator's most frequent human gene in title and abstract, or the
  most frequent italic HGNC symbol in the body if the abstract has none). For flagged and sampled
  rows the owner reads the full text and confirms or corrects it [W3b]; unflagged rows outside the
  sample keep the builder's gene, and the sample's error rate estimates their error (section 5.4).
  Rows flagged `gene_not_dominant` or `gene_from_body` are always in the owner's check. No
  dominance threshold is applied.
- The gold record also stores the report's disease (`gold_disease`, filled by the owner) [M7].
- No gold field ever comes from a GeneFoundry tool. No item is built from GeneFoundry output.
- **Second rating [M2]:** two blinded LLM raters from families not under test (Mistral Small 3.2
  24B and Granite 4.2 30B on the BIH cluster, digests recorded at job start) read the full text
  and name the causal gene, the number of patients and whether the authors call the variant
  pathogenic or likely pathogenic, on a pre-specified random sample of 30 cases: the 30 lowest
  SHA-256 of ("w2-rater:" + PMID) among the cases the owner keeps. They run only after the owner's
  sheet is back. The owner settles disagreements. Report Cohen's kappa of each rater against the
  owner, and Fleiss' kappa across the three. **Limit, stated in the paper:** there is no second
  human rater.

### 5.3 Inclusion and exclusion (script first, then the owner's check)

Included: one patient; one causal gene; a sequence variant, a single-gene deletion or
duplication, a repeat expansion, or an imprinting or methylation defect of one gene, reported as
pathogenic or likely pathogenic, or stated as the diagnosis; at least 3 phenotypic features in
the case text; one case per publication; at most 2 cases per gene (lowest SHA-256 of the PMID).

| Rule | How detected |
|---|---|
| No PMC full text; not a Creative Commons licence; review only | Europe PMC record |
| Non-human; prenatal only | title cues |
| Somatic or tumour-tissue finding [M2] | "somatic", tumour tissue, sample, biopsy or DNA, tumour-normal, liquid biopsy (title and abstract); a cancer word in the title with no germline, hereditary, predisposition, familial, syndrome, inherited or constitutional word in title or abstract; other cancer words are only a flag |
| Non-Mendelian trait [M2] | polygenic, GWAS, risk allele, susceptibility locus, pharmacogenomic, hyperemesis gravidarum |
| Several patients or a cohort | abstract cues; "Patient 2" or "Case 2" in the body |
| Dual diagnosis, digenic, oligogenic | abstract cues |
| VUS only [G11] | "uncertain significance" or "VUS" in the abstract excludes the case even if the authors call it causal, unless the abstract also reports functional evidence (functional study, minigene, RNA or cDNA analysis, enzyme activity, electrophysiology); such cases are flagged for the owner |
| Uncertain diagnosis | abstract cues (candidate gene, "may contribute", unclear, putative) |
| No gene | no human gene in title and abstract and no italic HGNC symbol in the body |
| No variant | no PubTator variant, no HGVS string (c., p., m.) and no structural or epigenetic cue in the body |
| Preprint before 2026-07-01 [W2] | Europe PMC preprint since 2024 naming the gene, with the same first or last author, dated before 2026-07-01 |
| Over the gene cap | third and later case of a gene |
| Owner: wrong or no causal gene, several patients, VUS only, uncertain, somatic, multi-gene CNV (contiguous gene syndrome) | owner's sheet |
| Owner: same-patient record dated before 2026-07-01 [W2] | owner confirms from the listed candidates |
| HPO (snapshot or later release) cites the source PMID in any column [W1] | builder |
| Masking leak check fails | #73 script |

### 5.4 Owner's check [G19]

**Scope: "Flagged + sample" (owner decision, 2026-11-26).**
`experiments/2026-12-w2-case-reports/owner_review_sheet.tsv` has a column `review_group`, sorted
in this order:
1. `flagged` (298 in the preview): the owner checks every row. Flags: VUS or somatic in the
   body, family or pedigree in the title, gene missing from the body, suspicious title, gene not
   dominant, gene taken from the body, cancer words, structural or epigenetic variant only, short
   body, preprint after the start, same-author PubMed records.
2. `sample40` (40): a random sample of the unflagged rows, checked for gold-gene confirmation.
   Rule: `random.Random(20261126).sample` over the unflagged PMIDs sorted numerically
   (`build_corpus.py`, `draw_sample`). Seed, rule and the drawn PMIDs
   (`sample40_pmids.txt`) are committed before the owner sees the sheet.
3. `excluded_tumour_title` (57): every record excluded by the tumour-title rule; the owner checks
   them to rescue hereditary tumour syndromes (NF1, TSC, VHL and similar). A rescued row joins the
   candidates under the same rules.
4. `unflagged_kept` (87): kept without review (marked in `note`).

The owner fills `keep_drop`, `gold_gene_confirmed`, `gold_disease`, `same_patient_pmids`, `note`,
blind to any model output. **Corpus accuracy estimate:** the error rate in `sample40` (gold gene
wrong, or the case fails an inclusion rule) with its Wilson 95% interval, reported in the paper as
the estimated error of the unreviewed rows. No re-check rule follows from it; it is reported as
measured. At the registered build of 2026-12-05 the 40 stay fixed (no redraw); rows new since the
preview are checked if flagged and kept if not, and their number is reported.

### 5.5 Split and sealing

Split by SHA-256 of (private seed + PMID); seed in `~/work/w2-ref/seeds/`, its sha256 committed,
the seed published after the run. Masked sealed texts are written to `~/work/w2-ref/sealed/` and
never opened; hashes by `docs/prereg/hash_heldout.py`; sealed components by
`seal_components.py`, all before the first sealed sample (README).

## 6. One data snapshot, dated on or before 2026-06-30 [W1]

Every arm that uses data, Phentrieve and Exomiser included, reads the same snapshot. Verified
example of the leak this closes: the DNAJC30 report of 2026-07-07 was curated into HPO on
2026-09-02, so the 2026-09-01 release already knows the case.

Files under `~/work/w2-ref/snapshot/` (not in git), fetched 2026-11-26 by
`experiments/2026-12-w2-case-reports/fetch_snapshot.sh`; every sha256 is in
`~/work/w2-ref/SHA256SUMS` (copy in the experiment card).

| Source | Snapshot file | Dated | Size | How |
|---|---|---|---|---|
| ClinVar | `variant_summary_2026-06.txt.gz`, `submission_summary_2026-06.txt.gz` (tab_delimited/archive) | monthly release 2026-06 (file date 2026-06-04) | 439 MB, 382 MB | archive |
| ClinVar VCF | `clinvar_20260606.vcf.gz` + `.tbi` (vcf_GRCh38/archive_2.0/2026) | 2026-06-06 | 197 MB | archive |
| HPO | `hp.obo`, `hp.json`, `phenotype.hpoa`, `genes_to_disease.txt`, `genes_to_phenotype.txt` | release v2026-06-23 | 11, 23, 36, 1.5, 21 MB | archive |
| Mondo | `mondo.obo`, `mondo.json` | release v2026-06-02 (next is 2026-07-06) | 52, 105 MB | archive |
| HGNC | `hgnc_complete_set_2026-06-05.txt` (monthly archive) | 2026-06-05 | 17 MB | archive |
| Orphanet | `en_product6.xml` | 2026-06-23 (checked inside the file) | 23 MB | current file is still the June release |
| GenCC | `gencc_submissions_censored_2026-06-30.tsv` from today's export | rows with `submitted_as_date` ≤ 2026-06-30 (30,241 kept, 146 dropped) | 26 MB | **no archive: date-censored** |
| ClinGen gene validity | `clingen_gene_validity_censored_2026-06-30.csv` from today's export | `CLASSIFICATION DATE` ≤ 2026-06-30 (3,615 kept, 126 dropped) | 1.1 MB | **no archive: date-censored** |
| ClinGen dosage | `clingen_dosage_censored_2026-06-30.tsv` from today's export | `Date Last Evaluated` ≤ 2026-06-30 (1,501 kept, 40 dropped) | 0.2 MB | **no archive: date-censored** |
| MGI | — | no archive and no row dates in the reports | — | **off in W2** |
| Static versioned data (gnomAD, GTEx, VEP and SpliceAI models, AutoPVS1, MetaDome) | the version in use | version string logged | — | static |
| PubTator, LitVar, GeneReviews passages, PanelApp, MaveDB, live ClinVar | live | harness date cut (section 9): records dated on or after 2026-07-01 dropped | — | **date-censored** |
| GeneReviews | corpus release `corpus-data-2026-07-13-r1`, a re-envelope of corpus `2026-05-10-r6` (source release `corpus-2026-05-12-r1`); 882 chapters, latest chapter update 2026-04-23 | ≤ 2026-06-30 | 96 MB | **snapshot** (local pgvector, restored by `restore_genereviews.sh`); the harness date cut stays on as a second guard |
| GeneReviews live gene search (`genereviews_search_genereviews`) | live NCBI Bookshelf search, IDs without dates | live | — | **withheld in W2** (leak spec) |
| ClinGen | gene validity (3,615 rows) and dosage (2,008 rows) censored to ≤ 2026-06-30 (`build_clingen.py`), materialized by the backend's own fail-closed loader | ≤ 2026-06-30 | 0.6 MB bundle | **snapshot**; actionability, ERepo variant interpretations, CSpec and affiliates are empty, and the live drill-down URLs point at a closed loopback port, so those tools fail |
| STRING | STRING API pinned to version 12.5 (`version-12-5.string-db.org`) | static | — | static versioned |
| ClinVar re-served outside the clinvar backend (VEP `colocated_variants`: `clin_sig*`, `pubmed`, `var_synonyms.ClinVar`; gnomAD `has_clinvar`, `clinvar_*`, `clinical_significance`, `review_status`; MetaDome `clinvar` fields) | live, undated | — | — | **blanked by the harness in W2** (`blank_keys_by_namespace` of `w2_leak_spec.json`, echoed classes by `_redact_for`); `gnomad_get_clinvar_variant_details` withheld; the snapshot clinvar backend keeps its classes (`GFBENCH_KEEP_CLINVAR_CLASSES=1` applies to the clinvar namespace only). Survey and probe: `snapshot_router/probe_clinvar_fields.py`, 3 non-candidate variants (HBB rs334, PAH rs5030858, SCN1A rs121917918) through 12 tools each: 36 of 36 pass, 80 fields blanked |
| UniProt | — | — | — | **off in W2, the whole backend**: it serves free text without dates, and the backend has no per-tool switch, so its structured tools go too |
| UCSC (literature-derived tracks varaico and spliceVarDb; the whole backend in the W2 router), Open Targets (live release after the cut), STRchive and MITOMAP (undated literature), any backend that cannot show a date | — | — | — | **off in W2**, named in the run card |
| cBioPortal, CIViC, MOAlmanac, ClinPGx, PGS Catalog | — | — | — | off in W2 (outside the target population) |

- A censored file can miss a curation that was re-dated after the cut (its earlier state is not
  in today's export); it never shows a later one. The raw exports are kept beside the censored
  copies.
- **W2 snapshot router** (`experiments/2026-12-w2-case-reports/snapshot_router/`, benchmark only,
  loopback, never the public gateway): local backends serve SQLite files built from these files
  (HPO v2026-06-23, Mondo v2026-06-02, GenCC censored, HGNC 2026-06-05, Orphanet 2026-06-23,
  ClinGen censored, GeneReviews 2026-05 corpus); ClinVar serves the existing local build of the
  variant_summary dated 2026-06-28 (≤ 2026-06-30), not the monthly file above. Phentrieve 0.35.0
  runs locally with an index built from HPO v2026-06-23; its LLM tool is withheld by the harness.
  Refresh schedulers are off. The servers file is generated from the production `servers.yaml`
  (same entry points, slim settings and transforms) by `build_servers.py`.
- **Disclosed handicaps of GeneFoundry in W2 (conservative: each can only lower its score):**
  Mondo is served without cross-ontology (SSSOM) mappings, because there is no June 2026 copy of
  the mapping file; HGNC is served without the withdrawn-symbol list, because only a current file
  exists; all of UniProt is off (above); ClinGen serves validity and dosage only. The fleet drift
  guard is off on the loopback benchmark router, because the fleet baseline does not know
  Phentrieve and would quarantine its tools; the backend versions are pinned by the router tree
  instead.

### 6.1 Comparators: the same filters, or labelled live

- MARRVEL-MCP, ToolUniverse and BioMCP query live databases. The harness wraps their stdio server
  (`_FilteredCompetitorSource` in `conditions.py`) and applies the same source filter, block list
  and date cut as for GeneFoundry to every tool result it can parse as JSON, with the leak spec
  `w2_leak_spec_comparators.json` (date cut 2026-07-01 in every namespace). Drops are counted and
  logged per sample (`gfbench_dropped_records`, `gfbench_dropped_log`) and reported per arm.
- ClinVar fields re-served by a comparator (`clin_sig`, `clinical_significance`, `germline_classification`, `clinvar*`, `review_status`) are blanked in every comparator result the harness can parse (`blank_keys` of `w2_leak_spec_comparators.json`) and counted per sample (`gfbench_blanked_fields`), reported per arm. Probe: three ClinVar calls per comparator on the same three non-candidate variants or genes, 9 of 9 blanked (MARRVEL-MCP 3, BioMCP 3, ToolUniverse 9 fields).
- A result the harness cannot parse (plain text) cannot be date-censored. It is counted per sample
  (`gfbench_unparsed_results`; source ids in plain text are still matched and dropped). Every arm
  with at least one unparsed result is reported as **"live data, not date-censored"** next to its
  result, with the unparsed share.
- Probe on the three excluded cases (`snapshot_router/probe_comparators.py`, one server at a
  time, load below 16), literature search with each case's title: BioMCP 3 of 3 pass (source
  found and dropped in 3 cases, 1 record dropped by the date cut), MARRVEL-MCP 3 of 3 (source found and
  dropped in 2), ToolUniverse 3 of 3 (source found and dropped in 1); no unparsed results.

## 7. Masking (#73) [M1]

- Kept: the clinical description up to the report of genetic testing, including every test done
  before sequencing (biochemistry, imaging, enzyme assays done for the work-up).
- Removed: everything done because of the genetic result (confirmatory enzyme assays, functional
  studies, segregation, targeted treatment); title, abstract, discussion, references, captions;
  gene symbols, aliases and names; protein names; variants; zygosity words (heterozygous,
  homozygous, hemizygous, compound, de novo, mosaic); OMIM and Orphanet numbers; names, synonyms
  and eponyms of the gene's diseases; "previously reported" sentences.
- Rule-based removal first, then one deletion-only model pass (Mistral Small 3.2 24B, cluster).
- Checks: zero hits of the per-case rule list; phenotype retention at least 90% on development
  cases; author spot check of 20 development cases.
- **Leak probe:** a model of a family not under test (Granite 4.2 30B, cluster) flags explicit
  gene, disease or variant mentions only. It is asked to find mentions, never to guess the gene.
- **Second blinded masker:** the same masking pass run with Granite 4.2 30B on 20 development
  cases; agreement of deleted tokens (Cohen's kappa) is reported.

## 8. Arms

The system message is fixed in the task module before the development run; arms differ only as
protocol v3 says (README, Prompts). Every arm returns 10 ranked genes.

| Arm | Pipeline | Models | Cases |
|---|---|---|---|
| A closed book | masked text, one generation | cluster panel, Haiku 5.5, GPT-6 Luna, Opus 5.5 | all |
| B GeneFoundry without Phentrieve | pinned router, snapshot data (section 6); the model codes HPO itself | cluster panel, Haiku 5.5 | all |
| **C GeneFoundry with Phentrieve** | the same router with the local Phentrieve instance added by configuration | cluster panel, Haiku 5.5, GPT-6 Luna, Opus 5.5 | all |
| C-lit | arm C without the literature tools (pubtator, litvar, genereviews) | gpt-oss 120B | all |
| D Phentrieve + ranking tool | Phentrieve retrieval mode → `hpo_score_genes_for_phenotypes` on the snapshot | none | all |
| D2 Phentrieve with inner model + ranking tool (secondary) [W5] | Phentrieve with a local generative inner model → ranking tool | inner model (Gemma 4 31B, cluster) | all |
| E Phentrieve + Exomiser | phenopacket from D → Exomiser, phenotype only, through PhEval [M3] | none | all |
| L Phentrieve + LIRICAL [M3] | phenopacket from D → LIRICAL phenotype-only mode (`prioritize` without a VCF), diseases mapped to genes by the snapshot's `genes_to_disease.txt` | none | all |
| F comparators | BioMCP 0.9.3, MARRVEL-MCP `81a3eba`, ToolUniverse 1.5.10 compact; protocol as B | cluster panel | all |
| FP comparators + Phentrieve [W4] | each comparator plus the same Phentrieve server | cluster panel | all |

- **Cluster panel:** Gemma 4 31B, gpt-oss 120B, gpt-oss 20B, Qwen3 8B (README digests and
  contexts). gpt-oss 20B and Qwen3 8B are the small models. Opus 5.5 is outside every
  convergence set [M6].
- **Phentrieve [W5, G16]:** a local instance of release v0.35.0 (commit `69ade2c`, MCP API
  0.25.0; a clone at the tag, `uv sync --all-extras --frozen`, started from a directory without
  `phentrieve.yaml`), with an HPO index built from the v2026-06-23 snapshot. **Equivalence check
  before the switch** (`snapshot_router/phentrieve_equivalence.py`, one server at a time, both on
  the same index): 8 texts (abstracts of the three excluded cases and five written vignettes)
  through term extraction and 5 phrases through term search gave identical HPO ids, scores,
  assertions and chunks under 0.33.0 (`44dde9bb`) and 0.35.0, and identical whole payloads apart
  from the response envelope (0.35.0 wraps results in `result`; 0.33.0 adds a `_meta` next-command
  hint). Plugged into a GeneFoundry
  router instance for the benchmark only, never into the public gateway. In A to C, C-lit, D, E,
  L, F and FP it runs in **deterministic retrieval mode only**: chunking, embedding retrieval and
  reranking, rule-based assertion; the tool with a generative inner model is not exposed. Mode,
  version, index build and every setting are logged. If this instance is not ready and pinned
  before the development run, the primary becomes B minus A and FP becomes F (fixed now, never
  switched after the development run).
- **Exomiser and LIRICAL [M3]:** run through the PhEval runners (`pheval.exomiser`,
  `pheval.lirical`), versions and phenotype-only settings named and cited in the run card before
  the development run. Their phenotype data use the HPO snapshot v2026-06-23; if a bundle carries
  another HPO version, its phenotype tables are rebuilt from the snapshot, or the difference is
  reported as a deviation. **H4 is an estimate with its 95% interval; no non-inferiority claim**
  (the earlier −0.10 margin had no justification).
- **Comparators [M9]:** fixed versions and documented default settings; no configuration change
  after the development run; the comparators get the same prompts; they are not tuned on
  development cases. The case-report family is added to `experiments/2026-12-w3/coverage_map.tsv`
  and coded by two coders before the development run (README).

### 8.1 Where each arm runs and what it costs

Default is the BIH cluster, $0. A paid arm only for a closed-weight model whose claim needs it.
Prices and token assumptions as in the README; free-text case: tool arm 80k in / 4k out, closed
book 3k / 1.5k. **Paid calls use zero-retention settings [M5]:** the OpenRouter data policy is
set to providers that neither train on nor retain prompts, the pinned providers (Anthropic,
OpenAI) are checked against that policy before the first call, and the setting is logged per
run. No paid call before the owner's yes per batch.

| Arm × model | Where | Why | Samples | Estimate | Cap |
|---|---|---|---|---|---|
| A, B, C, C-lit, F, FP × cluster panel | CLUSTER | open weights | 3 passes | $0 | $0 |
| D, D2, E, L; masking; leak probe; raters | CLUSTER | no hosted model needed | 1 pass | $0 | $0 |
| A, B, C × Haiku 5.5 | PAID | hosted mid-tier model, closed weights; across-vendor claim | sealed × 1 × 3 + 20 × 2 × 3 dev | $5 | $7 |
| A, C × GPT-6 Luna | PAID | second closed-weight vendor | sealed × 1 × 2 + 20 × 2 × 2 dev | $3 | $4 |
| A, C × Opus 5.5, calibration [M6] | PAID | fixes the token estimate before the sealed run | 10 dev × 1 × 2 | $5 | $5 |
| A, C × Opus 5.5 | PAID | flagship, closed weights; flagship claim | 120 sealed × 1 × 2 (all sealed cases if fewer) | $53 | $57 |
| **W2 paid total** | | | | **about $66** | **$73** |

- Opus 5.5 runs on 120 sealed cases (owner), in the README's fixed random order and paired blocks
  of 10 with the README stopping rule; if the sealed set has 120 cases or fewer, it runs on all
  of them. W4-2 gets no Opus arm (owner).
- If the calibration projects more than the Opus cap for 120 cases, the number of Opus cases is
  cut to what the cap allows, in the same fixed order, before the sealed run starts.
- If the primary falls back to B (section 8), Opus and Luna run A and B instead of A and C.

## 9. Leak filter in the harness [W2]

Implemented in `src/gfbench/conditions.py` (one matcher shared with E3; tests in
`tests/test_w2_leak.py` on synthetic pubtator, litvar, genereviews and clinvar outputs).
Settings for W2: `GFBENCH_SOURCE_FILTER=1`, `GFBENCH_SOURCE_RESEARCH=1`,
`GFBENCH_KEEP_CLINVAR_CLASSES=1`, and a leak spec with `date_cut` 2026-07-01 and
`date_cut_namespaces` pubtator, litvar, genereviews, panelapp, mavedb, clinvar.
- **Full-tree match:** every nested record, id list and string in a tool result is checked. A
  record matches if one of its own fields carries a blocked PMID (bare or `PMID:`), PMCID (with or
  without `PMC`), DOI (any case, with or without `https://doi.org/` or `doi:`) or preprint id
  (`PPR`), if a string field names such an id with its label (passage text), or if its title has
  a word-set Jaccard similarity of 0.8 or more with the source title (the E3 rule). The id kind
  follows the key, so a PMID equal to a PMCID number does not match. A matching nested record is
  dropped whole and its parent stays; a matching entry of an id list is dropped; a whole result
  that matches is replaced by a removal note.
- **Block list per case** (sample metadata `source_block`, "PMID:1;PPR:2;DOI:x"): the source,
  every same-patient record the owner confirms, every preprint of the source.
- **Run-time re-search** (`research_block`, once per case): PubMed records with the same first
  author (`[1au]`) or last author (`[lastau]`) naming the gene in title or abstract; and LitVar
  publications of the gold variant (rsID, or gene + HGVS through LitVar autocomplete) written by
  either author. All are added to the block list. LitVar is the live API, not an offline copy;
  its results only add blocks, so a later LitVar state can only block more.
- **Limit (stated in the paper):** the corresponding author is not searched separately; Europe
  PMC and PubMed metadata do not mark it reliably. A same-patient report whose first and last
  authors both differ from the source, and that does not name the gold variant, can pass the
  filter. The owner's check of the same-patient candidates and arm C-lit bound this.
- **Date cut:** in the listed namespaces, a record whose latest date-like field is on or after
  2026-07-01 is dropped; a bare year counts as 31 December (a 2026 year-only record is dropped).
  Undated records in these namespaces are kept; a backend without readable dates is off
  (section 6).
- Every drop is counted (`gfbench_dropped_records`) and logged per sample with tool, rule and the
  start of the record (`gfbench_dropped_log`). The prompt never carries the PMID, PMCID, DOI or
  title.
- E3 behaviour is unchanged except that its matcher now also sees nested and prefixed ids, as its
  frozen text describes ("every record that matches the source paper"). All E3 and W3 tests pass.
- Cases with a preprint or same-patient record dated before 2026-07-01 are **excluded**
  (section 5.3), not only blocked [W2, G4].
- Sensitivity: arm C-lit, literature tools off.

## 10. Circularity

- **(a) Source retrievable through literature tools:** sections 6 and 9.
- **(b) HPO and Orphanet may already hold the case [W1]:** all arms read the v2026-06-23 snapshot,
  older than every case. The builder also reads v2026-09-01: `hpo_cites_source_pmid` (source PMID
  in any column of either release; such a case is excluded) and `hpo_curated_after_start` (a
  disease of the gene curated on or after 2026-07-01). **`hpo_curated_after_start` is descriptive
  only:** no exclusion, no stratum, no test. It is set for 349 of 425 preview candidates, most
  likely because HPO re-dates curations in bulk, so it does not identify the case. The primary
  contrast is reported by whether the gene–disease pair was annotated in the snapshot.
- **(c) PubTator favours well-known genes:** no dominance threshold; gene novelty (first-report
  year of the gene's earliest annotated disease, HPO snapshot and Orphanet) reported and the
  primary contrast given per novelty bin (bins with fewer than 20 cases descriptive).
- **(d) Truth is the authors' gene:** VUS-only and uncertain reports excluded; owner check and two
  LLM raters on a sample.
- **(e) Masking leak check** by a model family not under test (section 7).
- **phenopacket-store is not the test set.** It is used only to check Phentrieve's extraction on
  50 papers that are open access and in phenopacket-store (#74).
- **No item is built from GeneFoundry output.** Prompts are identical across arms except for the
  tool surface. `omim-link` and `variant-linker` are never used.

## 11. Run settings, reproducibility [M9]

- Protocol v3: 40 messages and 300 s working time; temperature 0; `GFBENCH_MAX_TOKENS=16384`; no
  provider seed; no prompt caching requested (README).
- Passes: cluster 3; paid 2 on development and 1 on sealed; Opus 1 on sealed only. The flip rate
  is reported beside every contrast [M9, G20].
- One pinned router version (with Phentrieve) for every arm, sealed before the first sealed
  sample. Digests checked at job start.
- Every artefact is sealed before the first sealed sample: task module, scorer, masking script
  and its rule lists, leak filter, snapshot table, Phentrieve index, PhEval configurations,
  comparator versions, coverage map. Full tool traces are kept in the Inspect logs with their
  sha256 in the manifest.
- Any arm with more than 20% of samples at a limit is not quotable (README rule 4).

## 12. Exclusions after the run

README rules 1 to 4, symmetric across arms. No case is excluded because of its score.

## 13. Negative results

As in the README. Fixed now: if C does not beat D, the paper says the model adds nothing
measurable over the ranking tool on free text; if Exomiser or LIRICAL beats C, the paper says so;
if top-1 is at most 0.10 for every model in an arm, that arm is below the floor; H2 failing or
being underpowered is stated as such. Both versions of the key sentences are written before the
sealed run. Every number becomes a key in `experiments/2026-11-20-final/manuscript_results.yml`
with its source.

## 14. Status of the review findings

| ID | Status | Where |
|---|---|---|
| W1 temporal leakage | fixed: snapshot files fetched and hashed (GenCC, ClinGen date-censored; MGI off); harness date cut; router serving the snapshot is pre-run work | sections 6, 9, 10b; builder |
| W2 leak filter | fixed: harness filter implemented and tested; pre-start preprints excluded in the builder | sections 5.3, 9; `conditions.py`; builder |
| W3 supply and power | fixed: dev 20, NC/ND, no dominance rule, broader query, fixed accrual, SD 0.5 table | sections 4, 5; builder |
| W4 convergence | fixed: one metric matched on Phentrieve, non-degradation, copying check, dev-fixed comparator, pooled test, simulated power | section 3; `power_h2.py` |
| W5 hidden LLM | fixed: retrieval mode only in primary arms; D2 secondary | section 8 |
| M1 masking | fixed | section 7 |
| M2 selection | fixed (cancer cue narrowed, non-Mendelian cue, deletions reconciled, population stated, LLM raters, limit stated) | sections 1, 5.2, 5.3; builder |
| M3 Exomiser, LIRICAL | fixed (PhEval runners, LIRICAL arm, snapshot HPO, H4 as estimate) | section 8 |
| M4 window and cutoffs | fixed | section 5.1 |
| M5 licences | fixed (all CC, never share texts, zero retention) | sections 5.1, 8.1 |
| M6 Opus | fixed (10-case calibration, 120 cases or all if fewer, outside convergence) | section 8.1 |
| M7 scoring | fixed (alias rule, gold disease, unrankable scoring, novelty count) | section 2; builder |
| M8 clustering, multiplicity | fixed | sections 2, 4 |
| M9 comparators, reproducibility, flip rate | fixed | sections 8, 11 |
| G11, G16, G19 | fixed | sections 5.3, 8, 5.4 |
| Follow-up 2026-11-26 (manuscript session) | owner check scope "Flagged + sample" (sample of 40, seed 20261126, Wilson interval) registered; tumour-title rule confirmed, excluded rows listed at the end of the owner's sheet; first/last-author matching confirmed, corresponding-author limit stated; ClinVar classes kept in W2; `hpo_curated_after_start` made descriptive only (direct text change, W2 not frozen) | sections 5.4, 9, 10b |
| Snapshot router deviations (2026-11-26, before the freeze) | all of UniProt is off, not only its free text (the backend has no per-tool switch); Mondo is served without cross-ontology (SSSOM) mappings (no June release of the mapping file); HGNC is served without the withdrawn-symbol list (only a current file exists); ClinVar uses the existing local build of the variant_summary dated 2026-06-28, not the 2026-06 monthly file; Open Targets is off (its live release is after the cut); the fleet drift guard is off on the benchmark router (the fleet baseline does not know Phentrieve and would quarantine it) | section 6; `snapshot_router/` |
| Freeze check, condition 1 (2026-11-27) | ClinVar-derived fields outside the clinvar namespace (VEP, gnomAD, MetaDome, comparators) are live and undated, so they are blanked in W2; gnomAD's ClinVar tool withheld; the clinvar snapshot keeps its classes | sections 6, 6.1; `conditions.py`; `snapshot_router/probe_clinvar_fields.py` |
| Phentrieve 0.35.0 and the GeneReviews password (2026-11-27) | switched from 0.33.0 after the retrieval-equivalence check (identical on 8 texts and 5 phrases); the committed local GeneReviews database password removed and changed: generated at container start into a file outside git, Postgres on loopback only | sections 6, 8; `snapshot_router/` |
| Spot-check conditions (2026-11-26, manuscript session; direct text changes, W2 not frozen) | comparator asymmetry: the same source filter and date cut on comparator results, unparsed results counted and the arm labelled "live data, not date-censored" (section 6.1); UniProt fully off stated in the snapshot table with its reason (no per-tool switch); Mondo SSSOM, HGNC withdrawn list and the drift guard disclosed as conservative handicaps; GeneReviews served from the 2026-05 corpus, ClinGen from the censored validity and dosage snapshot, STRING from the pinned 12.5 API; GeneReviews live gene search withheld | sections 6, 6.1; `conditions.py`; `snapshot_router/` |
