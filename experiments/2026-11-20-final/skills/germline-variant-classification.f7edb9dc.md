---
name: germline-variant-classification
description: Use when asked to classify a germline sequence variant (SNV or small indel) as pathogenic, likely pathogenic, VUS, likely benign or benign under ACMG/AMP, to re-derive or check an existing classification, or to say which ACMG criteria a variant meets — e.g. "classify NM_000492.4:c.1521_1523del in CFTR", "is this MYH7 missense a VUS?", "which ACMG codes apply to rs80357906?". Also mtDNA variants and repeat-expansion sizing via its references. Not for somatic/tumour variants or CNVs.
---

# Germline variant classification (ACMG/AMP)

Re-derive the class from evidence unless Step 0 finds an expert-panel class; never copy a
ClinVar aggregate or a report's class. Every criterion
is decided from a tool result, weighted by the rules below, and summed as points step by step.

Use the tools as listed below (direct, or through `call_tool`); never search for them. A tool
that is missing (not in your list, or "unknown tool") is unavailable for this session: never call it again under any name;
its codes are "not evaluated".

## Tool calls

<!-- tool-calls:start -->
- `autopvs1_get_variant_pvs1_data`(genome_build, variant_id, meta_mode, include_unmet) — direct
- `clingen_get_cspec`(gn_id) — via call_tool
- `clingen_get_cspec_criterion`(gn_id, code, rule_set_id) — via call_tool
- `clingen_get_gene_validity`(gene_symbol, classification, moi) — direct
- `clingen_get_variant_interpretation`(variant_id, refresh) — via call_tool
- `clingen_list_cspecs`(gene_symbol, affiliation, status, page, size) — via call_tool
- `clinvar_get_variant`(identifier, id_type) — direct
- `clinvar_search_variants`(query, gene_symbol, classification, min_stars, assembly, match_mode, count_mode, limit) — via call_tool
- `gencc_get_gene_curations`(gene_symbol, limit) — direct
- `genereviews_search_passages`(q, query, gene, nbk_id, sections, heading_path_contains, mode, limit, exclude, include, snippet_chars, rerank) — direct
- `gnomad_get_clinvar_variant_details`(variant_id, reference_genome, submissions_limit) — via call_tool
- `gnomad_get_gene_summary`(gene, dataset, clinvar_limit, include_expression, include_clinvar, include_constraint) — via call_tool
- `gnomad_get_mitochondrial_variant`(variant_id, dataset, include_heteroplasmy_zeros) — via call_tool
- `gnomad_get_variant_frequencies`(variant_id, dataset, populations, include_subcohorts, include_sex_split, exclude_zero_populations) — direct
- `gnomad_resolve_variant_id`(query, dataset, limit, enrich) — direct
- `litvar_get_variant_literature`(variant_id, limit) — direct
- `mavedb_find_variant`(variant; optional: gene_symbol, only_current, enrich, limit) — via call_tool
- `mavedb_get_variant_score`(urn; optional: hgvs) — via call_tool
- `mavedb_search_score_sets`(; optional: text, targets, target_organism_names, target_types, authors, facet_mode, published, limit) — direct
- `metadome_get_tolerance_landscape`(transcript_id, position_start, position_stop, limit) — direct
- `mitomap_get_variant`(variant) — via call_tool
- `pubtator_get_publication_passages`(pmids, sections, mode, full, max_passages_per_pmid, max_chars, include_tables, include_references, dry_run, verbosity) — via call_tool
- `spliceai_predict_splicing`(variant_id, genome_build, max_distance, mask, gene_set, transcripts, cross_build_check, include_hints, include_see_also, correlation_id) — direct
- `strchive_get_locus`(locus) — via call_tool
- `strchive_search_loci`(; optional: query, limit) — via call_tool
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

## Scope

- Germline SNV/indel against ONE gene–disease pair. If the user names no disease, use the
  curated disease(s) for the gene and classify per disease.
- mtDNA variant: also read `references/mitochondrial.md`. Repeat expansion: read
  `references/repeat-expansion.md` (sizing, not ACMG points).
- Somatic variants: use the `somatic-variant-interpretation` skill instead. CNVs: out of scope.
- ACMG/AMP v4 was not published as of 2026-11; do not apply v4 rules.

## Step 0: Is there already an expert-panel class? (1–2 calls)

`clinvar_get_variant` (`identifier` = the HGVS, rsID or VCV). If it returns 3 or 4 stars
(expert panel or practice guideline), that class is the class of record. It is not an ACMG
code: it replaces your own derivation as the final class, even when your points add up to
something else. "Classify this variant" or "classify with ACMG/AMP" is not a request for a
derivation; only an explicit ask for the codes ("derive", "show each criterion") is. Otherwise:
confirm the variant identity with one `vep_annotate_variant`
call, report the panel class with its date and review status, list what would change it,
and stop. This is the fast path: no code table, no gnomAD, REVEL, AutoPVS1 or SpliceAI. A 2-star "likely
pathogenic" is not a panel class (and may hide a "Pathogenic/Likely pathogenic" aggregate:
check with `gnomad_get_clinvar_variant_details`). Otherwise, or if ClinVar is unavailable or has no record, go on with Steps 1–5 below.

## Steps 1–5: Derive (only when Step 0 did not settle it)

No 3- or 4-star class, or the user asks for a derivation: read `references/derivation.md`
and follow it. In short:

| Evidence | Call | Codes |
|---|---|---|
| identity, MANE c./p., REVEL | `vep_annotate_variant`(`variant`= plain HGVS, `assembly`) | PP3/BP4 (REVEL thresholds in the reference) |
| gene–disease, mechanism | `clingen_get_gene_validity`(`gene_symbol`) | validity caps the class |
| gene-specific rules | `clingen_list_cspecs`(`gene_symbol`) → `clingen_get_cspec_criterion`(`gn_id`, `code`) | spec thresholds replace generic ones |
| frequency | `gnomad_get_variant_frequencies`(`variant_id`=`CHROM-POS-REF-ALT`) | BA1/BS1 before PM2; a failed call is "not evaluated" |
| null variant | `autopvs1_get_variant_pvs1_data`(`variant_id`, `genome_build`) | PVS1 strength |
| splicing | `spliceai_predict_splicing`(`variant_id`, `genome_build`) | splicing only |

Hard limit: 8 calls after Step 0, in this order, skipping rows that do not apply: VEP →
gnomAD (BA1 met: stop, the variant is benign; BS1 is −4 points in the sum, not a class) → AutoPVS1 only for a
null variant → SpliceAI only for an intronic, synonymous or splice-region variant → ClinGen
validity → cspecs only if ClinGen names a VCEP for the gene. At the limit, or when the
remaining codes need data no tool gives (segregation, de novo, functional, case counts):
stop. Every code you did not check is "not evaluated" and adds 0 points; never keep calling
to fill rows. Points by the reference's table, step by step; BA1 stands alone. A VUS for
lack of evidence is a valid answer. Ten calls in total, or two errors in a row ("not found" is a result, not an error): stop
calling now and write the answer, ending with the Class line.

## Step 6: Compare and stop

- `clinvar_get_variant`: report ClinVar classification, stars and review status.
  A 2-star "likely pathogenic" may stand for a "Pathogenic/Likely pathogenic" aggregate:
  confirm with `gnomad_get_clinvar_variant_details` before treating it as a disagreement.
- `clingen_get_variant_interpretation` (`variant_id` = ClinVar VariationID, CAID or HGVS): the
  expert panel's own classification and met/not-met codes, if one exists. Look up the one
  variant; do not list a gene's interpretations.
- If an expert panel (VCEP, ClinVar 3 or 4 stars) has classified this variant, its class is
  the class of record: report it as the final class, with your own derivation beside it and
  the codes that explain any difference (a panel class older than newer evidence you found
  is a reclassification flag for a human, not something you override).
- Otherwise the final class is your own. If ClinVar's aggregate differs, list which codes
  explain the difference.
- Stop at the limit above (Step 6 adds at most 2 calls). Do not page literature.

## Output

If the request specifies an answer format, answer in exactly that format; the template below is the default.

**Variant:** gene, MANE transcript, HGVS c./p., build, consequence.
**Gene–disease:** disease (MONDO), validity, inheritance, LoF mechanism yes/no, VCEP spec used.

| Code | Strength | Points | Evidence (tool, record id, value) | State |
|---|---|---|---|---|

States: met / not met / not evaluated (why) / not confirmable.

**Sum:** the points line. **Class:** one of the five; when an expert-panel class exists, the
final class is the panel class (fast path: no table and no sum; if you derived, show your sum
beside it as "own derivation").

**ClinVar comparison:** class, stars, review status; reason for any difference.
**What would change the class:** the one or two missing data points with the largest effect
(e.g. parental testing for PS2, an RNA study).
**Tools used and data versions.** Research use only; not clinical decision support.

Unless another format is requested, the last line is exactly
`Class: <Pathogenic | Likely pathogenic | Uncertain significance | Likely benign | Benign>`.


## references/derivation.md

# ACMG/AMP derivation (Steps 1–5)

Read this only when Step 0 found no 3- or 4-star (expert panel or practice guideline)
class, or when the user asks for a code-by-code derivation.

The hard limit in `SKILL.md` (8 calls after Step 0, then stop and answer with what you have)
wins over the step budgets below.

## Step 1: Normalize (2–3 calls)

1. Ask for or confirm the genome build. `vep_annotate_variant` (`assembly`) → MANE Select
   HGVS c./p., consequence, gene, REVEL/AlphaMissense, gnomAD-style id.
2. An rsID can cover several ALT alleles at one position (VEP returns one entry per ALT).
   Keep only the ALT that matches the stated change; pass `allele` to `vep_annotate_variant`.
3. Use the MANE Select transcript for every later step and say so.
   VEP's default `most_severe_consequence` / representative transcript can come from another isoform: take the consequence, c. and p. from the transcript named in the input or the MANE Select entry in the transcript list.
4. Write the variant in the form each tool takes, or the call fails:
   - VEP, ClinVar: one plain HGVS (`NM_000059.4:c.3901_3903del`), no gene name or protein
     around it; write repeat notation (`c.3901ACT[1]`) as del/dup first.
   - gnomAD: `CHROM-POS-REF-ALT` with both alleles (from VEP's output) or an rsID. Never pass
     "GENE c.change" to `gnomad_resolve_variant_id`; recode it with VEP first. "Not found"
     in gnomAD is a valid result (absent, relevant to PM2), not a failed call.
   - LitVar: an rsID; an HGVS without rsID or a coordinate usually returns not_found.

## Step 2: Gene–disease and mechanism (1–2 calls)

- `clingen_get_gene_validity` (and `gencc_get_gene_curations` if ClinGen has no curation).
- If validity for the disease is Limited, Disputed or Refuted: say so; a variant cannot be
  more than VUS for that disease (ClinGen advice). Continue only on request. If the gene has
  no curation at all, say so and state that the gene–disease link is unassessed; do not cap
  the class on that basis alone.
- Note the mode of inheritance and whether loss of function (LoF) is a known mechanism
  (needed for PVS1). `gnomad_get_gene_summary` constraint is context, never a criterion.

## Step 3: Expert-panel rules override generic ones (1–2 calls)

`clingen_list_cspecs` (`gene_symbol`). If a Released specification exists for the gene and
disease, read it with `clingen_get_cspec`, or one code at a time with
`clingen_get_cspec_criterion` (`gn_id`, `code`). Its thresholds, strengths and "not
applicable" codes replace the generic rules below. Name the spec (GN id, version).

## Step 4: Gather evidence (batch; 5–8 calls)

| Evidence | Tool | Codes | Rules |
|---|---|---|---|
| Population | `gnomad_get_variant_frequencies` | BA1, BS1, BS2, PM2 | Compare `summary.faf95…grpmax`, not raw max AF; no faf95 (very low AC) → use AC/AN as the VCEP spec says. BA1: allele frequency > 0.05 unless the VCEP sets a lower value (Ghosh 2018, PMID 30311383). BS1: only with a disease-specific threshold (VCEP or stated calculation); otherwise "not evaluated". Check BA1/BS1 against the spec's thresholds before PM2. PM2: Supporting strength only (ClinGen SVI 2020), and only if gnomAD answered and the variant is absent or below the spec's PM2 threshold. A failed or unresolved gnomAD call gives "not evaluated", never "absent". Never PM2 together with BS1 or BA1. |
| Null variant | `autopvs1_get_variant_pvs1_data` (`genome_build`, `variant_id`) | PVS1 (any strength) | Read `references/pvs1.md`. Only if LoF is a disease mechanism. |
| Splicing | `spliceai_predict_splicing` | PP3, BP4, BP7, PVS1 (RNA) | Read `references/splicing.md`. SpliceAI answers only the splicing question; it never gives PP3/BP4 for a missense effect. |
| Missense predictor | `vep_annotate_variant` (REVEL) | PP3, BP4 | One tool chosen before seeing the score: the spec's named predictor, else REVEL with the thresholds below. One PP3 or BP4 per variant. |
| Functional | `mavedb_find_variant` (`variant`, `gene_symbol`) | PS3, BS3 | Read `references/functional.md`. Only calibrated assays. |
| Same residue | `clinvar_search_variants` (gene + residue), `clinvar_get_variant` | PS1, PM5 | Name the comparator variant, its class and stars; a comparator that is not itself P/LP gives nothing. |
| Hotspot/domain | VCEP spec; `metadome_get_tolerance_landscape` as context | PM1 | If the spec defines PM1 residues or domains (`clingen_get_cspec_criterion`, `code="PM1"`), check the variant's residue against them. Without a VCEP definition, apply PM1 only with a stated, cited domain/hotspot rationale. |
| Case data | PMIDs cited by `clinvar_get_variant` / `clingen_get_variant_interpretation` first, then `litvar_get_variant_literature`; verify with `pubtator_get_publication_passages` | PS2, PM6, PS4, PM3, PP1, PP4 | A PMID counts only after its passage shows this exact allele and the case data; otherwise "not confirmable". LitVar lists any mention under the rsID (other ALTs included); its top hits are often reviews. Case data the user gives (de novo, phase, segregation) is used as stated. |

ClinVar's aggregate classification is a comparator (Step 6), never an evidence code.
Do not use PP5 or BP6 (reputable-source codes; Biesecker 2018, PMID 29543229).

REVEL (Pejaver 2022, PMID 36413997, Table 2), missense only:

| Strength | PP3 (pathogenic) | BP4 (benign) |
|---|---|---|
| Supporting | ≥ 0.644 and < 0.773 | > 0.183 and ≤ 0.290 |
| Moderate | ≥ 0.773 and < 0.932 | > 0.016 and ≤ 0.183 |
| Strong | ≥ 0.932 | > 0.003 and ≤ 0.016 |
| Very strong | not reached | ≤ 0.003 |

Scores between 0.290 and 0.644 are indeterminate: no PP3, no BP4.

## Step 5: Weigh and add up (no tool calls)

Points (Tavtigian 2020, PMID 32720330): Supporting 1, Moderate 2, Strong 4, Very strong 8;
benign codes count negative. BA1 is stand-alone and never added: BA1 met means Benign unless
the variant is on the ClinGen SVI BA1 exception list (Ghosh 2018, PMID 30311383) or a VCEP
exempts it. Classes (same paper, Table 3):

| Total points | Class |
|---|---|
| ≥ 10 | Pathogenic |
| 6 to 9 | Likely pathogenic |
| 0 to 5 | Uncertain significance |
| −1 to −6 | Likely benign |
| ≤ −7 | Benign |

Before adding, apply the double-count rules:

- PM4 is never applied when PVS1 is applied at any strength (Abou Tayoun 2018, PMID 30192042).
- PP3 is never applied together with PVS1; PP3 is used once per variant, for splicing or
  protein effect, not both (Walker 2023, PMID 37352859).
- PM1 + PP3 together count at most Strong (4 points) (Pejaver 2022, Table 4).
- PS3 from an RNA splicing assay is not used: RNA evidence goes to PVS1 (RNA) or BP7 (Strong)
  per `references/splicing.md`.

Write the sum as a line: `PVS1 (8) + PM2_Supporting (1) = 9 → Likely pathogenic`.


## references/functional.md

# Functional evidence (PS3 / BS3), including MAVE data

Source: Brnich et al. 2019, ClinGen SVI PS3/BS3 recommendations (PMID 31892348).

## Four steps (from the paper)

1. Define the disease mechanism.
2. Decide whether the general class of assay reflects that mechanism.
3. Judge the specific assay instance (controls, replicates, validation).
4. Apply the evidence to the variant at a strength the validation supports.

Without rigorous statistical calibration, an assay needs at least 11 total pathogenic and benign
variant controls to reach moderate-level evidence. With fewer controls: supporting at most.

## Tools

- `mavedb_find_variant` (`variant` = HGVS, `gene_symbol`): every MaveDB score set that measured
  this variant, with score and calibrated classification when the set carries one.
- `mavedb_get_variant_score` (`urn`, `hgvs`): one score set's row for the variant.
- `mavedb_search_score_sets` (`targets: [gene]`): which assays exist for the gene.

## Rules

- Use only the strength the score set's calibration states (its `calibrations` /
  `classifications`). A raw score without calibration is reported as context, state
  "not evaluated: uncalibrated assay".
- Literature functional data: a PMID counts only after its passage shows this exact variant was
  assayed. Verify with `pubtator_get_publication_passages`.
- RNA splicing assays are not PS3/BS3: see `splicing.md`.


## references/mitochondrial.md

# Mitochondrial DNA variants

Source: McCormick et al. 2020, ClinGen mtDNA specifications of ACMG/AMP (PMID 32906214).
Those specifications address maternal inheritance, heteroplasmy, threshold effects, the absence
of splicing, haplogroup context, mtDNA databases and computational tools. Where the specification
gives a code-level rule, use it; this file only lists what to gather.

## Gather (2–3 calls)

- `mitomap_get_variant` (`variant`, e.g. `m.3243A>G`, rCRS NC_012920.1): MITOMAP status
  ("Reported", "Cfrm" = confirmed), disease, homoplasmy/heteroplasmy as reported, GenBank
  frequency, reference count. `found=false` means MITOMAP does not list it, not "benign".
- `gnomad_get_mitochondrial_variant` (`variant_id` = `M-POS-REF-ALT`): homoplasmic and
  heteroplasmic allele counts and the heteroplasmy distribution.
- `clinvar_get_variant` for the ClinVar record and stars.

## Rules for the report

- Always state heteroplasmy level (from the patient's test if given) and tissue tested.
- Population frequency: report homoplasmic and heteroplasmic counts separately.
- Haplogroup background can explain a variant's frequency; if the variant is a haplogroup
  marker, say so (MITOMAP polymorphism record) rather than calling it rare.
- No splicing codes for mtDNA. PVS1 does not apply the nuclear way; follow the specification.
- If the specification's code rules are not available in this session, report codes as
  "not evaluated" rather than applying nuclear thresholds.


## references/pvs1.md

# PVS1: predicted loss of function

Source: Abou Tayoun et al. 2018, ClinGen SVI PVS1 recommendations (PMID 30192042).

## Preconditions

- PVS1 applies only when loss of function (LoF) is a known disease mechanism for the gene and
  disease. Take this from the VCEP specification or the gene–disease curation.
- If the mechanism is not established, the SVI paper suggests applying PVS1 only if LoF sequence
  and/or copy-number variants make up at least 10% of the reported pathogenic variants in the
  gene and at least three LoF variants are classified pathogenic without using PVS1. Otherwise
  report PVS1 as "not evaluated: LoF mechanism not established".

## Use AutoPVS1, then check it

`autopvs1_get_variant_pvs1_data` (`genome_build`: hg19 or hg38, `variant_id`). Read the
decision path and final strength. Widen to `response_mode: "standard"` only if you need to
explain the tree. Check the tool's path against these rules from the paper:

- **NMD:** nonsense-mediated decay is generally not predicted when the premature stop lies in
  the 3'-most exon or within the 3'-most 50 nucleotides of the penultimate exon.
- **Truncations escaping NMD:** if the removed region is not known to be critical, removing
  more than 10% of the protein supports PVS1_Strong and less than 10% PVS1_Moderate.
- **Variant types** covered by the decision tree: nonsense/frameshift, canonical ±1,2 splice
  sites, initiation codon, single- or multi-exon deletion and duplication. Each has its own
  branch; quote the branch AutoPVS1 used.
- **Biologically relevant transcript:** if the affected exon is absent from relevant
  transcripts, the strength drops. Say which transcript the tool used and whether it is MANE.

## Combination rules

- Never apply PM4 when PVS1 is applied at any strength.
- Never apply PP3 together with PVS1 (Walker 2023, PMID 37352859).
- If RNA data show the splicing outcome, see `splicing.md`: the RNA result sets the PVS1 (RNA)
  strength.

## Report

`PVS1_<strength>`: AutoPVS1 branch, transcript, NMD prediction, % protein removed if relevant,
and any disagreement between the tool's path and the rules above.


## references/repeat-expansion.md

# Repeat expansions (STR sizing)

ACMG/AMP points are not used for repeat sizes. The question is which published range the
measured repeat count falls into, for this locus.

## Gather (1–2 calls)

- `strchive_search_loci` (`query` = gene, disease or motif) if the locus is unclear.
- `strchive_get_locus` (`locus`, e.g. `HTT`, `HD_HTT`, `RFC1`): benign / intermediate /
  pathogenic ranges as the source states them (closed `[min, max]` in repeat units; a range the
  source does not state is `null` with `not_stated_by_source`), pathogenic motifs and
  interruptions, inheritance, coordinates per build, PMIDs.
- `genereviews_search_passages` (`q`, `gene`, `sections: ["molecular_genetics"]`) for allele
  classes and penetrance wording when GeneReviews covers the disease.

## Rules

- Compare the measured size, in the same unit (repeat units, not base pairs), to each range.
  Show the comparison: `42 CAG in [40, ∞) → full-penetrance range (STRchive)`.
- A range the source does not state is "not stated", never inferred from neighbours.
- Motif matters: a pathogenic size with a non-pathogenic motif (e.g. RFC1) is not pathogenic.
  Say whether the motif was determined by the test.
- Intermediate and reduced-penetrance ranges are reported as such, never rounded up.
- Sizing accuracy and the method's upper limit come from the lab; report them as given.


## references/splicing.md

# Splicing evidence

Source: Walker et al. 2023, ClinGen SVI Splicing Subgroup (PMID 37352859).

## Prediction (`spliceai_predict_splicing`)

Call with `variant_id` and `genome_build`; read the SpliceAI maximum Δ score from the headline.
For variant interpretation the paper's calibration uses SpliceAI; Pangolin agreement is context.

| SpliceAI max Δ | Meaning (Walker 2023, Table 1) | Code |
|---|---|---|
| ≥ 0.2 | predicted spliceogenic | PP3 (supporting) |
| > 0.1 and < 0.2 | uninformative | none |
| ≤ 0.1 | predicted not spliceogenic | BP4 (supporting); for a missense or in-frame variant only if the missense predictor is also in its BP4 range. SpliceAI ≤ 0.1 never cancels a REVEL PP3. |

- PP3 is used once per variant. If PP3 is already used for a splicing prediction, do not
  add it again for a missense predictor, and vice versa (pick the stronger, state why).
  PP3 may still be applied for a missense or in-frame indel with computational evidence for a
  protein effect when there is no splicing prediction.
- Canonical ±1,2 donor/acceptor variants go through the PVS1 tree (`pvs1.md`), not PP3.

## BP7

- BP7 applies to synonymous variants and to intronic variants at or beyond positions +7/−21,
  after BP4 is met (no predicted splice impact).
- Never apply BP7 inside a designated splice region, or for synonymous changes at the first
  base or the last 3 bases of an exon.

## RNA (observed) evidence

- Splicing assay showing an LoF transcript: use PVS1 (RNA) with the strength from the PVS1 tree,
  and remove PP3/BP4 for that variant. PS3/BS3 are not used for RNA splicing results.
- Splicing assay showing no aberrant transcript: BP7_Strong (RNA). For a missense or in-frame
  variant, this alone does not make it benign; the protein effect still needs evidence.
- Results from tumour tissue or complex readouts (two or more alternative transcripts from one
  allele) carry less weight; say so.
