---
name: genetic-report-review
description: Use when asked to review, second-check, audit or sign out a genetic test report (germline panel, exome or genome, CNV/array, somatic tumour, pharmacogenomic, predictive or segregation report), or to find errors in a lab report before it is released or acted on, e.g. "review this exome report", "second look at this BRCA1 report", "is this report ready to sign out".
---

# Genetic report review (second look)

Research use only. Not clinical decision support. This is a structured second look that
helps a qualified reviewer. It does not replace the signing geneticist or the lab's own
release process.

Reach every tool through `search_tools` → `call_tool` (only pinned entry points are listed
up front). Tool names are `<namespace>_<tool>`.

## Before you start

1. **De-identified input only.** If the report contains a real name, full date of birth,
   address or record number, stop and ask for a de-identified copy. Age, sex and dates
   relative to the report are enough.
2. **Report type.** Identify it and read the matching reference before the passes below:

   | Report type | Reference |
   |---|---|
   | Germline SNV/indel (panel, exome, genome) | `references/germline.md` |
   | CNV, array, exome/genome CNV calls | `references/cnv.md` |
   | Negative or no-finding report (any type) | `references/negative.md` |
   | Somatic / tumour | `references/somatic.md` |
   | Pharmacogenomic | `references/pgx.md` |
   | Predictive, carrier-cascade or segregation test | `references/predictive-segregation.md` |

   A report can need more than one (e.g. an exome with a CNV and a negative SNV part).
3. **Report date.** Note it. Evidence newer than the report date is a reclassification
   flag, not a reporting error.

## Passes (in this order)

**Pass 0: Form your own expectation first (anti-anchoring).** Read the report only up to
the result section: the indication,
phenotype, age, sex and family history. Write down, before reading the result: the genes or
mechanisms you would expect (SNV, CNV, repeat expansion, imprinting/methylation, mtDNA,
mosaicism), the expected mode of inheritance, and what a good answer to this question would
look like. Then read the result. Disagreement between your expectation and the report is
where to look hardest; it is not itself an error.

**Pass 1: Does the test answer the question?** Was the test able to detect the suspected
mechanism? Does the panel or analysed gene list contain the expected genes (verify a named
panel with `panelapp_search_panels` / `panelapp_get_panel_genes` when the report names one)?
Does the method described match the test that the conclusion talks about (a targeted panel
must not be concluded as "exome")? A panel without a name, version or gene list cannot be
checked: Major, state "not confirmable".

**Pass 2: Identity and internal consistency.** Check, quoting the report:
- sex vs every pronoun, every sex-specific statement and X-linked reasoning;
- age or date of birth vs age-dependent claims (onset, penetrance, screening advice);
- the same gene, transcript, HGVS, zygosity and class everywhere (summary, table, text);
- no paragraph that belongs to another case (a gene, variant or name not in this case);
- no duplicated or contradicting paragraphs; verdict vs findings (a report with a P/LP or
  VUS finding is not worded as "no finding", and a "no finding" report lists no primary
  finding).

**Pass 3: Nomenclature (each variant).** Genome build and reference transcript stated
(MANE Select preferred, PMID 35388217). A "MANE Select" label is checked with
`hgnc_get_gene_cross_references` (`databases=["mane"]`); a non-MANE transcript labelled
MANE is Major. c. and p. agree with each other and with the
transcript; the genomic coordinate belongs to the stated build. Use
`vep_annotate_variant` (HGVS, MANE, consequence; `assembly` matters) and
`gnomad_resolve_variant_id`. Gene symbols current: `hgnc_resolve_symbols_batch`.
HGVS rules: PMID 39702242. Flag, never rewrite: give the corrected form as the fix.

**Pass 4: Classification (each variant).** Re-derive, do not re-read. First look for an
expert-panel (VCEP) classification of the variant: `clingen_get_variant_interpretations`
(`gene_symbol`), or `clingen_get_variant_interpretation` for one variant. A VCEP class published
before the report date that differs from the report is Major (Critical if it changes P/LP vs VUS). Follow
`references/germline.md`: current ClinVar class, stars and review status
(`clinvar_get_variant`); frequency (`gnomad_get_variant_frequencies`); each asserted ACMG
code met at the stated strength; points added step by step; double counting; gene-specific
(VCEP) rules over generic ones. Report over-called and under-called codes and whether the
code combination yields the stated class. If the stated codes do not reach the stated class
but the class itself is confirmed (e.g. an expert-panel ClinVar record), that is Major
("code support"), with the class listed under Checks out. An expert-panel (VCEP) ClinVar
classification outranks a generic predictor such as `autopvs1_get_variant_pvs1_data`
(arguments `variant_id`, `genome_build`); report the disagreement, don't let the predictor
overrule the panel.

**Pass 5: Literature and numbers.** Every cited PMID must describe this variant (or the
stated claim), checked with `litvar_get_variant_literature` (rsID) or
`pubtator_get_publication_passages` (the PMID itself). A PMID that cannot be tied to the
allele is flagged "not confirmable", a PMID about something else is "contradicted". Every
clinical number, mechanism, inheritance mode, de novo rate and OMIM number is checked
against the source chapter with `genereviews_search_passages`. An OMIM number given for a disease must be a phenotype entry: check it with
`mondo_resolve_xref` (`xref_id="OMIM:<n>"`) or `hpo_get_genes_for_disease`
(`disease_id="OMIM:<n>"`). A gene entry (as in `hgnc_get_gene_cross_references` with
`databases=["omim"]`) cited as the disease number is an error, even if ClinVar shows it.

**Pass 6: Gene–disease and inheritance math.** Gene–disease validity for the disease
named (`clingen_get_gene_validity`, `gencc_get_gene_curations`; flag disputed or refuted).
The stated inheritance matches the curated one. Then the math: zygosity × inheritance × sex
must explain the conclusion. Classic misses: a single heterozygous variant in an autosomal
recessive gene called diagnostic; two variants called compound heterozygous without phase;
a hemizygous call in a female; mosaic allele fraction ignored; recurrence risks that do not
follow from the inheritance mode.

**Pass 7: Phenotype fit.** Does the disease spectrum, onset and penetrance fit the patient
(`hpo_get_phenotypes_for_gene`, GeneReviews)? Features left unexplained suggest a second
diagnosis; say so as a suggestion.

**Pass 8: What was not tested.** Limitations must name what the method cannot see:
coverage gaps in reported genes, CNVs/SVs, repeat expansions, deep-intronic, mtDNA,
mosaicism below the detection limit, pseudogene or homology regions (check a region with
`ucsc_get_region_annotations`, tracks `genomicSuperDups` / `alllowmapandsegdupregions`).
A "detects all relevant variants" claim is an error.

**Pass 9: Recommendations.** They follow from the class and inheritance: counselling
referral; cascade testing only for P/LP (never predictive testing of relatives for a VUS);
segregation or parental testing where it would change the class; RNA or functional
follow-up where relevant; reanalysis or recontact statement (PMID 31015575). Secondary
findings are reported only in line with the documented consent and the lab's stated
policy. In Germany: a genetic counselling offer (GenDG §10), the report goes to the
ordering physician (§11), prenatal reports contain no adult-onset findings (§15).

**Pass 10: Freshness.** If ClinVar, ClinGen or the literature changed after the report
date, say what changed and whether it would change the class. That is a reclassification
flag, not an error of the original report.

**Pass 11: Communication.** A VUS is never worded as a cause. Uncertainty is stated.
There is one clear sentence for the referrer that answers the clinical question.

**Stop rule.** One pass per item; do not repeat a check that already has a state. When a
tool fails, mark the claim "not confirmable" and move on. Stop when every pass has a state.

## Severity

- **Critical**: would change the diagnosis, the management, or family testing if released
  (wrong inheritance or risk, VUS treated as causal, AR single het called diagnostic,
  consent violated, overstated negative, wrong patient). An identity mismatch that could mean
  a wrong patient or sample (age vs year of birth, a name or variant from another case) is
  Critical until a human rules it out.
- **Major**: a required element is wrong or missing, or a classification code is wrong
  without changing the final class (HGVS or build error, citation not about the variant,
  missing limitations, method/conclusion mismatch, sex/pronoun error, a correctly classified
  benign variant listed in the result section).
- **Minor**: wording, formatting, a non-decisive omission.

Only Critical and Major findings need tool evidence or a quoted contradiction; a finding
you cannot back is a question, not an accusation. Major needs either an error or a missing
element that reporting standards require (method, limitations, nomenclature, class,
recommendations). Information that is merely absent and not required (ACMG codes not listed
when the class is confirmed, QC details, sample-identity procedure) is Minor or goes under
"Not checked". Do not raise findings that only follow from another finding; fold them in.

## Output

If the request specifies an answer format, answer in exactly that format; the template below is the default.

**Expectation (Pass 0):** one or two lines, written before reading the result.

**Verdict:** concur / concur with comments / do not sign out yet — one sentence why.

**Findings** (most severe first; one row per finding; quote the report verbatim):

| Severity | Quote from report | Problem | Fix | Tool evidence | State |
|---|---|---|---|---|---|
| Critical | "…exact sentence or field…" | … | … | `tool` → record id / value | contradicted |

**Checks out:** short list of what was verified and is correct (with tool and record id).

**Not checked / needs a human:** items no tool could confirm, and items that need clinical
or lab judgement (sample identity, coverage files, consent records).

Do not rewrite the report. Never change HGVS, gene names, ACMG class or OMIM numbers
yourself; propose the fix in the table. Be concise.

## Tool calls

<!-- tool-calls:start -->
- `autopvs1_get_variant_pvs1_data`(genome_build, variant_id, meta_mode, include_unmet) — direct
- `civic_search_assertions`(; optional: molecular_profile_id, disease, therapy, assertion_type, amp_level, status, limit) — via call_tool
- `clingen_get_gene_dosage`(gene_symbol) — via call_tool
- `clingen_get_gene_summary`(gene_symbol) — via call_tool
- `clingen_get_gene_validity`(gene_symbol, classification, moi) — direct
- `clingen_get_variant_interpretation`(variant_id, refresh) — via call_tool
- `clingen_get_variant_interpretations`(gene_symbol, disease, expert_panel, classification, page, size) — via call_tool
- `clingen_search_dosage`(query, region, cytoband, haplo_score, triplo_score, record_type, page, size) — via call_tool
- `clinpgx_get_website_data`(operation, path_parameters, query_parameters, pointer, pointers, limit) — via call_tool
- `clinpgx_search_dataset`(dataset_id, member, query, filters, match, limit, include_fields, parent_fields) — via call_tool
- `clinvar_get_variant`(identifier, id_type) — direct
- `gencc_get_gene_curations`(gene_symbol, limit) — direct
- `genereviews_search_passages`(q, query, gene, nbk_id, sections, heading_path_contains, mode, limit, exclude, include, snippet_chars, rerank) — direct
- `gnomad_get_gene_summary`(gene, dataset, clinvar_limit, include_expression, include_clinvar, include_constraint) — via call_tool
- `gnomad_get_region`(region, dataset, include_clinvar, include_genes, max_clinvar_variants, max_genes, compact_rows) — via call_tool
- `gnomad_get_variant_frequencies`(variant_id, dataset, populations, include_subcohorts, include_sex_split, exclude_zero_populations) — direct
- `gnomad_resolve_variant_id`(query, dataset, limit, enrich) — direct
- `hgnc_get_gene_cross_references`(query; optional: databases) — via call_tool
- `hgnc_resolve_symbols_batch`(queries) — direct
- `hpo_get_genes_for_disease`(disease_id; optional: limit) — via call_tool
- `hpo_get_phenotypes_for_gene`(gene; optional: limit) — direct
- `litvar_get_variant_literature`(variant_id, limit) — direct
- `mavedb_search_score_sets`(; optional: text, targets, target_organism_names, target_types, authors, facet_mode, published, limit) — direct
- `metadome_get_tolerance_landscape`(transcript_id, position_start, position_stop, limit) — direct
- `moalmanac_search_approvals`(; optional: gene, biomarker, disease, therapy, agency, biomarker_type, limit) — via call_tool
- `mondo_resolve_xref`(xref_id; optional: limit) — via call_tool
- `panelapp_get_panel_genes`(panel_id, region, entity_type, min_confidence, limit) — via call_tool
- `panelapp_search_panels`(query, region, limit) — direct
- `pubtator_get_publication_passages`(pmids, sections, mode, full, max_passages_per_pmid, max_chars, include_tables, include_references, dry_run, verbosity) — via call_tool
- `spliceai_predict_splicing`(variant_id, genome_build, max_distance, mask, gene_set, transcripts, cross_build_check, include_hints, include_see_also, correlation_id) — direct
- `ucsc_get_region_annotations`(assembly, chrom, start, end, track; optional: limit) — via call_tool
- `vep_annotate_variant`(variant, assembly, transcripts, allele, vep_options) — direct
<!-- tool-calls:end -->

## Evidence rules (all GeneFoundry skills)

- Research use only. Not clinical decision support. Use de-identified input only; if the input
  contains names, dates of birth or record numbers, stop and ask for a de-identified version.
- Every fact comes from a tool result in this session. Cite the record id the tool returned
  (PMID, VCV, HGNC id, MONDO id, ...). Never cite from memory.
- Give every checked claim one state: **confirmed** (tool agrees), **contradicted** (tool disagrees;
  show the evidence), **not confirmable** (tool returned nothing or failed), **not checked**.
  "Not found in source X" never means "negative" or "benign".
- State genome build and transcript before any variant lookup. Resolve identifiers once, in batch.
- Tools marked "via call_tool" below are not in your tool list: call them as
  `call_tool(name="<tool>", arguments={...})` straight away, with the argument names given,
  without trying the bare name or searching for them first.
- Scores, points and risks are added up step by step by the stated rule, never estimated.
- If a call errors or is rate limited, do not repeat the identical call: use another source or
  report the gap. Stop when the skill's stop rule is met.
- End with: tools used and the data versions their results already report (never make a call
  only to get a version).


## references/cnv.md

# CNV report checks

Standard: ACMG/ClinGen CNV technical standards (Riggs 2020, PMID 31690835), points-based.

1. **Description.** Gain or loss, genomic coordinates with build, size, cytoband, and the
   method's resolution. Cytogenomic notation per ISCN where the lab uses it. Coordinates
   from one build must not be compared with tools on another.
2. **Gene content.** List genes in the interval: `gnomad_get_region` (≤100 kb) or
   `ucsc_get_region_annotations` with track `mane` (≤2 Mb). The report's gene count or gene
   list must match.
3. **Dosage sensitivity.** `clingen_search_dosage` (region or cytoband; recurrent ISCA
   regions) and `clingen_get_gene_dosage` for genes inside. A loss over a gene with
   haploinsufficiency score 3, or a gain over a triplosensitivity score 3, supports
   pathogenicity; score 30 means "autosomal recessive" and a single-copy loss is then a
   carrier state, not a diagnosis.
4. **Points.** Riggs sections 1 to 5 (genomic content, overlap with established regions,
   gene number, case evidence, inheritance). Check the stated total reaches the stated class
   (pathogenic ≥ 0.99, likely pathogenic 0.90 to 0.98, VUS −0.89 to 0.89, likely benign
   −0.90 to −0.98, benign ≤ −0.99). Show the sum.
5. **Partial gene overlap and breakpoints.** A deletion of part of a gene: is the
   consequence (frameshift, exon loss) stated? A gain inside a gene: tandem orientation is
   usually unknown; the report should say so.
6. **Recessive unmasking.** A deletion over an AR gene: was the other allele looked at?
7. **Limitations.** Single-exon CNVs in NGS data, balanced rearrangements, low-level
   mosaicism and segmental duplication regions are hard to detect; the report must say what
   applies (check segdups with `ucsc_get_region_annotations`, track `genomicSuperDups`).
8. **Recommendations.** Parental testing for inheritance; orthogonal confirmation where
   the lab's policy needs it.


## references/germline.md

# Germline SNV/indel report: per-variant checks

Use with Passes 3 to 6 of `SKILL.md`. One block per reported variant.

## 1. Identity of the variant

- `vep_annotate_variant` with the report's HGVS and the stated `assembly`: does the tool's
  `hgvsc`/`hgvsp` match the report? Is the transcript MANE Select (PMID 35388217)? If the
  report uses another transcript, it should say why.
- Genomic coordinate: `gnomad_resolve_variant_id` (or the coordinates field of `clinvar_get_variant`) gives the
  position per build. A GRCh37 coordinate labelled GRCh38 (or the reverse) is a Major error.
- rsID: resolve once; use it for LitVar.
- Mechanism vs variant type: "truncating" or "loss of function" said of a missense or
  in-frame variant is contradicted by the VEP consequence.

## 2. Current classification

- `clinvar_get_variant` (`response_mode` compact): report the exact aggregate class, stars
  and review status, plus the release date. A 3–4 star (expert panel / practice guideline)
  record that disagrees with the report is a Major finding at least; 0–1 star disagreement
  is a note.
- `clingen_get_gene_summary` shows whether a ClinGen VCEP exists for the gene. If it does,
  the VCEP's gene-specific rules (thresholds, code strengths, codes not applicable) apply
  instead of the generic ones below.

## 3. ACMG/AMP codes (Richards 2015, PMID 25741868)

Check each asserted code is met at the stated strength. Typical checks:

| Code | Check | Tool |
|---|---|---|
| PVS1 | LoF is a known disease mechanism for this gene; NMD predicted (not last exon or last 50 bp of the penultimate exon); the exon is in the biologically relevant transcript. Strength per the ClinGen PVS1 decision tree (PMID 30192042). | `autopvs1_get_variant_pvs1_data`, `clingen_get_gene_dosage` (haploinsufficiency), `gnomad_get_gene_summary` (constraint is context, not proof) |
| PS1 / PM5 | Same amino-acid change (PS1) or a different pathogenic missense at the same residue (PM5) exists and is itself well classified. | `clinvar_get_variant` |
| PS2 / PM6 | De novo confirmed with both parents tested (PS2) or only assumed (PM6). The report must say which. | report text |
| PS3 / BS3 | Functional assay is validated and calibrated for this gene (PMID 31892348). | `mavedb_search_score_sets`, the cited PMID |
| PS4 | Case counts or odds ratio are about this exact allele. | `litvar_get_variant_literature` |
| PM1 | Hotspot or critical functional domain without benign variation. | `metadome_get_tolerance_landscape` |
| PM2 | Absent or extremely rare for the disease model. ClinGen SVI recommends supporting strength by default. | `gnomad_get_variant_frequencies` |
| PM3 | In trans with a pathogenic variant (recessive); phase shown, not assumed. | report text |
| PM4 | In-frame length change in a non-repeat region; never together with PVS1. | `vep_annotate_variant` |
| PP3 / BP4 | Calibrated predictor thresholds (PMID 36413997); PP3 plus PM1 together capped at strong. | `vep_annotate_variant` (REVEL, AlphaMissense), `spliceai_predict_splicing` |
| Splicing codes | Per ClinGen SVI splicing (PMID 37352859): PVS1 for a canonical splice site, PP3 for predicted splice impact; do not count both for the same effect. | `spliceai_predict_splicing` |
| BA1 / BS1 | BA1 = allele frequency above 5% (or the VCEP threshold); BS1 = above the disease-specific threshold (prevalence, penetrance, heterogeneity). | `gnomad_get_variant_frequencies` (use the group maximum filtering allele frequency) |

Double counting to flag: PVS1 with PM4; PVS1 with PP3 for the same splice effect; PS3 and
PP3 resting on the same data; PM1 with PP3 above strong; PP5/BP6 used as evidence
(ClinGen SVI advises against them; use the underlying data instead).

## 4. Points (Tavtigian 2020, PMID 32720330)

Add step by step: very strong 8, strong 4, moderate 2, supporting 1; benign codes count
negative the same way. BA1 is not added: it is stand-alone, so BA1 alone means Benign unless
a VCEP lists an exception for the variant (Ghosh 2018, PMID 30311383).
Totals: pathogenic ≥ 10; likely pathogenic 6 to 9; VUS 0 to 5; likely benign −1 to −6;
benign ≤ −7. Show the sum. If the stated codes do not reach the stated class, that is a
Major finding; if the class would change the clinical message (e.g. LP → VUS), Critical.

## 5. Literature and GeneReviews

- For each PMID: `pubtator_get_publication_passages` (mode `full_abstract`) and, if the
  variant has an rsID, `litvar_get_variant_literature`. Is this allele in the paper? Is the
  paper's claim the one the report makes (case report vs functional study vs review)?
- Every clinical percentage, penetrance figure, de novo rate, inheritance and OMIM number:
  `genereviews_search_passages` with `gene` set and `sections` such as
  `["clinical_features"]`, `["genetic_counseling"]` or `["molecular_genetics"]`. Quote the
  passage id. A number that the chapter states differently is contradicted; a number the
  chapter does not state is not confirmable.

## 6. Gene–disease and zygosity

- `clingen_get_gene_validity` and `gencc_get_gene_curations`: classification and mode of
  inheritance for the disease named in the report. Disputed or refuted = Critical when it
  carries the diagnosis.
- Zygosity × inheritance: AD heterozygous fits; AR needs two alleles in trans or a
  homozygous call (consider a deletion or uniparental disomy for apparent homozygosity);
  X-linked: hemizygous in males, heterozygous in females with variable expression.
- Recurrence risk: AD 50% per child; AR 25% for a couple who are both carriers; X-linked
  depends on the transmitting parent's sex. A stated risk must follow from these unless the
  report states why not (de novo with possible parental germline mosaicism, reduced
  penetrance, mosaicism, imprinting); an unexplained departure is a finding.


## references/negative.md

# Negative or no-finding report checks

A negative report is mostly a statement about scope. Most of the review is Passes 1, 8, 9.

1. **Wording.** "No clinically significant (pathogenic or likely pathogenic) variant was
   identified that explains the phenotype" is acceptable. "Normal result", "genetic cause
   excluded", "negative for disease X" overstate what any test can show (Deans 2022,
   PMID 35361922). Overstating = Critical, because it stops further work-up.
2. **Scope.** The exact genes (panel name and version, gene list) or the exome/genome
   analysed, the transcript set, and the build. A named panel must contain the genes the
   indication needs (`panelapp_search_panels`, `panelapp_get_panel_genes`). An expected gene
   missing from the panel is Major.
3. **Method matches conclusion.** A targeted panel cannot be concluded as "exome
   sequencing normal", and a phenotype-filtered exome analysis depends on the HPO terms
   supplied: the report should say so.
4. **Limitations.** Coverage threshold and the share of target covered; regions below it
   in the key genes; what was not assessed (CNVs/SVs, repeat expansions, deep-intronic,
   mtDNA, mosaicism, pseudogene regions). Missing = Major (Matthijs 2016, PMID 26508566).
5. **No benign lists.** Benign and likely benign variants are not listed in the result
   (Deans 2022). Listing them is Minor; listing them in a way that reads as a finding is
   Major.
6. **VUS handling.** A VUS related to the question may be reported with a clear statement
   that it is not used for decisions; a VUS unrelated to the question follows the lab's
   stated policy.
7. **Secondary findings.** Present only if the documented consent allows them and the
   lab's policy covers them. A secondary finding reported against a documented refusal is
   Critical. Absence of secondary findings must not be worded as "no actionable variants".
8. **What next.** Reanalysis or recontact statement (Deignan 2019, PMID 31015575); other
   tests that fit the expectation from Pass 0 (CNV analysis, repeat testing, methylation,
   trio, genome, RNA).


## references/pgx.md

# Pharmacogenomic report checks

Standard terms: CPIC (Caudle 2017, PMID 27441996). Sources: ClinPGx/PharmGKB, CPIC.

1. **Alleles tested.** The report lists which star alleles or variants the assay can
   detect. A "*1/*1" (normal) call is only "no tested variant found"; untested alleles must
   be stated as a limitation.
2. **Diplotype → phenotype.** The phenotype term is a CPIC standard term (e.g. "poor
   metabolizer", "intermediate metabolizer", "decreased function"). Check the diplotype's
   phenotype against CPIC data via `clinpgx_search_dataset` (CPIC allele / diplotype tables)
   or `clinpgx_get_website_data` (CPIC routes); find the right dataset id first with
   `search_tools`. If no table is reachable, apply the CPIC standard-term rule itself: two
   no-function alleles = poor metabolizer; one no-function plus one normal-function allele =
   intermediate metabolizer (Caudle 2017). A phenotype that contradicts the diplotype is Critical
   when it changes the drug recommendation.
3. **Activity score.** Where CPIC uses one (e.g. CYP2D6, DPYD), add the allele values step
   by step and compare with the stated phenotype.
4. **Drug recommendations.** Each recommendation cites the CPIC (or DPWG) guideline and
   its level; no dose that the guideline does not state. A recommendation that contradicts
   the guideline is Critical.
5. **Copy number and hybrids.** CYP2D6 deletions, duplications and hybrid alleles: was
   copy number assessed? If not, the report must say so.
6. **Scope.** Germline PGx results apply lifelong; the report should say they are relevant
   for future prescriptions.


## references/predictive-segregation.md

# Predictive, cascade (familial variant) and segregation report checks

1. **Index case linked.** The familial variant is named exactly as in the index report
   (gene, transcript, HGVS, build) and the index report is referenced. Any difference in
   HGVS between the two reports is Major.
2. **Index classification current.** Re-check the index variant with `clinvar_get_variant`.
   Predictive testing is offered only for P/LP variants; predictive testing for a VUS is
   Critical. A downgrade since the index report must be stated.
3. **Scope wording.** "Only the familial variant was tested; the gene was not fully
   analysed." A negative result means the person did not inherit the familial variant; the
   remaining risk is the general population risk for that condition, not zero.
4. **Sample identity.** Confirmation on a second, independently drawn sample, or a stated
   reason why not; a positive control (the index sample) where the lab's policy requires it.
5. **Segregation reports.** State which relatives were tested, their affected status and
   the result for each, and what this means for the classification (co-segregation or
   de novo evidence). Phase (cis/trans) for two variants follows from the parents' results: one variant in each
   parent means trans; one parent carrying both means cis in that parent (and, for a recessive
   disease, an unaffected double carrier argues for cis). With only one parent tested, phase is
   not established; a report that claims trans from that is Critical.
6. **Counselling and age.** Predictive testing of minors only for conditions with
   preventive or treatment options in childhood. In Germany a genetic counselling offer
   is required (GenDG §10), and prenatal testing must not report conditions that start in
   adulthood (GenDG §15).


## references/somatic.md

# Somatic (tumour) report checks

Standards: AMP/ASCO/CAP tiers (Li 2017, PMID 27993330); ClinGen/CGC/VICC oncogenicity
(Horak 2022, PMID 35101336). For the evidence chain itself, follow the
`somatic-variant-interpretation` skill (`skill://somatic-variant-interpretation/SKILL.md`).

1. **Three axes kept apart.** Oncogenicity (Horak), clinical actionability (AMP tier) and
   germline pathogenicity (ACMG) are separate statements. A report that uses one for the
   other (e.g. "Tier I, therefore pathogenic germline") is Critical: it can trigger wrong
   germline or family testing.
2. **Pre-analytics.** Tumour type, tumour cell content, sample type and, for liquid
   biopsy, the amount of cell-free DNA; variant allele fraction (VAF) per variant;
   the limit of detection. Missing VAF or tumour content is Major.
3. **Tier vs evidence.** Each tier claim is backed by a regulatory approval or guideline
   for this tumour type (`moalmanac_search_approvals`), or by curated evidence
   (`civic_search_assertions`, `clinvar_get_variant` somatic blocks). Tier I in one tumour
   type does not carry over to another.
4. **Negative wording.** "No evidence found in source X" is never "not actionable".
   A wild-type result for a biomarker must state the detection limit.
5. **Possible germline origin.** A VAF near 50% or 100% in a cancer-predisposition gene
   (`clinvar_get_variant` germline class, `gnomad_get_variant_frequencies`) should prompt a
   recommendation for germline testing with counselling.
6. **Nomenclature** as for germline (Pass 3), with the build stated; many cancer sources
   are GRCh37-first.
