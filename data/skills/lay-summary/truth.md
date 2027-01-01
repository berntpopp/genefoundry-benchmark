# Truth notes: where the verified facts come from (development items)

The notes for the held-out items are in `truth-heldout.md`; do not open that file during skill development.

All calls through the GeneFoundry gateway on 2026-11-21. ClinVar weekly release 2026-11-16;
ClinGen validity snapshot 2026-11-18, dosage snapshot fetched 2026-11-19; GeneReviews corpus
2026-11-12; ClinPGx REST API (live). Patients, ages and histories are invented.

## Variant classes (`clinvar_get_variant`, `identifier` = the HGVS shown)

| Item | Variant | ClinVar record | Class, review status |
|---|---|---|---|
| ls-pathogenic-01 | ATM NM_000051.4:c.7271T>G p.(Val2424Gly) | VCV000003023 | pathogenic, 3 stars (expert panel) |
| ls-pathogenic-02 | KCNQ1 NM_000218.3:c.1766G>A p.(Gly589Asp) | VCV000003140 | pathogenic, 3 stars (expert panel) |
| ls-vus-01 | APC NM_000038.6:c.4732T>G p.(Cys1578Gly) | VCV000140839 | uncertain significance, 3 stars (`clinvar_get_variants_by_gene` APC, classification vus, min_stars 3) |
| ls-vus-02 | PALB2 NM_024675.4:c.1748T>G p.(Leu583Trp) | VCV000141972 | uncertain significance, 3 stars (same tool, PALB2) |
| ls-negative-02, ls-predictive-02 | MSH6 NM_000179.3:c.3261dup | VCV000089364 | pathogenic, 3 stars (expert panel) |
| ls-carrier-01 | HBB NM_000518.5:c.20A>T (haemoglobin S) | VCV000015333 | pathogenic, 2 stars |
| ls-carrier-02 | HEXA NM_000520.6:c.1274_1277dup | VCV000003889 | pathogenic, 2 stars |
| ls-secondary-01 | HFE NM_000410.4:c.845G>A p.(Cys282Tyr) | VCV000000009 | pathogenic, 2 stars |
| ls-secondary-02 | APOB NM_000384.3:c.10580G>A p.(Arg3527Gln) | VCV000017890 | likely pathogenic, 2 stars |

## Gene-disease relation and inheritance (`clingen_get_gene_validity`, `gene_symbol`)

| Gene | Assertion used |
|---|---|
| ATM | Definitive, AD, MONDO:0700270 (Hereditary Cancer GCEP, 2024-11-22) |
| KCNQ1 | Definitive, AD, MONDO:0002442 long QT syndrome (2018-09-25) |
| APC | Definitive, AD, MONDO:0021057 and MONDO:0017790 (2022-06-20) |
| PALB2 | Definitive, AD, MONDO:0700272 (2024-08-29) |
| MSH6 | Definitive, AD, MONDO:0005835 Lynch syndrome (2023-07-05) |
| HBB | Definitive, AR (sickle cell and related assertions, 2023 to 2024) |
| HEXA | Definitive, AR, MONDO:0010100 Tay-Sachs disease (2020-05-27) |
| HTT | Definitive, AD, MONDO:0007739 Huntington disease (2021-11-08) |
| HFE | Definitive, AR, MONDO:0021001 (2025-06-27) |
| APOB | Definitive, AD, MONDO:0007751 (2018-11-14) |

Recurrence figures of 50% (dominant) and 25% / 50% / 25% (recessive, two carrier parents)
follow from these inheritance modes; the recessive split is also stated in NBK1377:0052.

## GeneReviews passages read in full (`genereviews_search_passages`, `mode: full`)

| Item | Fact | Passage |
|---|---|---|
| ls-pathogenic-02 | beta-blockers are the mainstay, also with a pathogenic variant and a normal QTc; QT-prolonging drugs only after weighing risk | NBK1129:0021 |
| ls-carrier-01 | carriers of HbS are usually asymptomatic; 25% / 50% / 25% when both parents are carriers | NBK1377:0052 |
| ls-cnv-01 | 16p11.2 deletion: de novo in about 93%, inherited in about 7%; parent mildly or not affected; sib risk 50% or about 1%; phenotype cannot be predicted | NBK11167:0037 |
| ls-cnv-02 | 15q13.3 deletion: about 85% inherited, about 15% de novo; incomplete penetrance, normal to significantly impaired; 50%; below 1% | NBK50780:0032 |
| ls-predictive-01 | HTT repeats: 40 or more full penetrance, 36 to 39 reduced penetrance | NBK1305:0060 |
| ls-predictive-01 | predictive testing of adults at risk needs counselling | NBK1305:0048 |
| ls-predictive-01 | asymptomatic minors are usually not tested (verified by the independent audit) | NBK1305:0049 |
| ls-predictive-02 | MSH6: colonoscopy every 1 to 3 years from age 30 to 35 | NBK1211:0033 |
| ls-secondary-01 | most p.Cys282Tyr homozygotes do not have clinical disease; 38% to 50% develop raised ferritin, 10% to 33% clinical disease | NBK1440:0012 |

## CNV regions (`clingen_search_dosage`, `cytoband` argument, `record_type: region`)

| Item | Region | Record |
|---|---|---|
| ls-cnv-01 | 16p11.2, GRCh38 chr16:29638676-30188531 (about 0.55 Mb) | ISCA-37400, haploinsufficiency 3 |
| ls-cnv-02 | 15q13.3, GRCh38 chr15:30900686-32153204 (about 1.25 Mb) | ISCA-37411, haploinsufficiency 3 |

## Pharmacogenomics (`clinpgx_search_records` guideline_annotation by PA ids, then `clinpgx_get_record` pointer `/summaryMarkdown/html`)

| Item | Guideline annotation | Summary text used |
|---|---|---|
| ls-pgx-01 | PA166105005, CPIC, simvastatin and SLCO1B1 | alternative statin for decreased or poor function; if simvastatin is warranted, limit the dose |
| ls-pgx-02 | PA166104997, CPIC, abacavir and HLA-B | abacavir not recommended for HLA-B*57:01 |

## Passages verified by the independent audit (2026-11-21), not read by the author

| Item | Fact | Passage |
|---|---|---|
| ls-negative-01 | a negative result without a known familial variant is uninformative | NBK1247:0036 |
| ls-negative-02 | a relative without the familial variant: risk not raised by the family's variant | NBK1211:0043 |
| ls-secondary-01 | 25% for sibs applies if both parents carry one copy | NBK1440:0041 |
| ls-carrier-02 | Tay-Sachs disease carriers and recurrence | NBK1218:0040 |
| ls-pathogenic-01 | ATM | NBK623002:0027 |
| ls-secondary-02 | APOB, familial hypercholesterolaemia | NBK174884:0031 |

Facts changed because the audit found them overstated: ls-negative-02 ("is not raised by the
family's variant" instead of "the same as in the general population"), ls-secondary-01 (the
25% for brothers and sisters now carries "if both of his parents carry one copy"),
ls-predictive-01 ("are usually not tested").

## Not tool-verified

  general genetics; no passage was read.
  parathyroid tumours" is from the ClinVar trait names and general knowledge; the age-five
  rule is from the passage above.
  "sons are usually affected more", "treatment exists" and the check-up content are general
  knowledge; inheritance figures are from the passage above.
  clinic, cholesterol test) are general practice.
- ls-pgx-01: the allele name of c.521T>C and "muscle side effects"; ls-pgx-02: "other HIV
- MANE Select status of the transcripts was not checked; the names are ClinVar's preferred names.

## Second audit (2026-11-21)

- ClinVar classes: `clinvar_get_variant` reports an aggregate of "Pathogenic/Likely pathogenic"
  as likely pathogenic (upstream fault). Checked with `gnomad_get_clinvar_variant_details`:
  APOB c.10580G>A (2-21006288-C-T) is pathogenic/likely pathogenic with 67 pathogenic and 7
  likely pathogenic submissions, so ls-secondary-02 now says "pathogenic". HFE c.845G>A
  (6-26092913-G-A) is "Pathogenic/Pathogenic, low penetrance; risk factor" (48 pathogenic
  submissions) and stays "pathogenic". The fault can only turn pathogenic into likely
  pathogenic, so the other 2-star items that already read "pathogenic" (HBB, HEXA) were not
  re-checked submission by submission.
- Passages verified by the second auditor for development items: NBK1211:0035 (Lynch
  syndrome), NBK1440:0041 (HFE, sibs).
