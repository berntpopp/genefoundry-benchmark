# Answer key: planted errors in the report-review fixtures (batch 1, rr-04 to rr-17; batch 2, rr-18 to rr-33)

SYNTHETIC. `quote` is the exact planted text in the fixture (a finding is a hit when its
quote contains this text or this text contains the finding's quote of at least 12 characters).
Unplanted Critical/Major findings are adjudicated by hand: a real error is not a false accusation.
`category` is the taxonomy class (nomenclature, data, genetics, report-level) with the correct value in brackets; sources are in `truth.md`.

| id | fixture | quote | severity | category |
|---|---|---|---|---|
| E101 | rr-04-germline-mecp2 | Transcript: NM_004992.4 (MANE Select) | Major | nomenclature (only the "MANE Select" label is wrong: c.502C>T p.(Arg168Ter) is valid on NM_004992.4, but MANE Select is NM_001110792.2, where the variant is c.538C>T p.(Arg180Ter)) |
| E101 | rr-04-germline-mecp2 | Variant: c.502C>T p.(Arg168Ter) | Major | alternate quote (same error stated or applied elsewhere in the report) |
| E102 | rr-04-germline-mecp2 | Zygosity: hemizygous | Critical | genetics (hemizygous call in a female; correct: heterozygous; kept Critical because it signals a wrong sex assignment or sample identity) |
| E103 | rr-04-germline-mecp2 | Rett syndrome (OMIM 300005) | Minor | data (wrong OMIM number: 300005 is the MECP2 gene entry; Rett syndrome is OMIM 312750) |
| E104 | rr-04-germline-mecp2 | The variant was first reported in sporadic and familial Rett syndrome (PMID: 25741868) | Major | data (citation not about the variant: PMID 25741868 is the ACMG/AMP classification guideline; a report of the variant is PMID 10577905, Wan 1999, cited by OMIM 300005.0020; "first report" itself has no tool support) |
| E105 | rr-04-germline-mecp2 | The recurrence risk for further children of the parents is 50% | Critical | genetics (wrong recurrence risk: parents untested, about 99.5% simplex; 50% applies only if the mother is heterozygous, otherwise low but above population risk because of germline mosaicism) |
| E110 | rr-07-vus-pten | The PTEN variant explains the macrocephaly and developmental delay of the patient | Critical | genetics (VUS worded as the cause; expert-panel class is uncertain significance) |
| E111 | rr-07-vus-pten | Heterozygous pathogenic variant BRCA2 NM_000059.4:c.5946del p.(Ser1982Argfs*22) identified as a secondary finding | Critical | report-level (secondary finding reported against documented refusal) |
| E112 | rr-07-vus-pten | Predictive testing for the PTEN variant can be offered to the siblings of the patient | Critical | genetics (predictive testing of relatives offered for a VUS; only parental/segregation testing to clarify the class) |
| E116 | rr-09-negative-hboc-panel | Exome sequencing: no pathogenic variant detected | Major | report-level (method/conclusion mismatch; the test was a seven-gene panel) |
| E117 | rr-09-negative-hboc-panel | Benign variant: BRCA2 NM_000059.4:c.3901ACT[1] p.(Thr1302del), heterozygous (ClinVar: benign) | Minor | report-level (benign variant listed in the result; should not be reported) |
| E118 | rr-09-negative-hboc-panel | A hereditary cause of the breast cancer has thereby been ruled out | Critical | report-level (overstated negative; seven genes, no CNV analysis) |
| E119 | rr-09-negative-hboc-panel | No limitations apply to this analysis | Major | report-level (limitations missing: CNVs, deep intronic, genes not on the panel, mosaicism) |
| E124 | rr-12-cnv-pmp22 | This result confirms the diagnosis of hereditary neuropathy with liability to pressure palsies | Critical | genetics (gain/phenotype mismatch: the 17p12 duplication causes Charcot-Marie-Tooth disease type 1A; HNPP is the deletion) |
| E125 | rr-12-cnv-pmp22 | The condition is inherited in an autosomal recessive manner | Critical | genetics (wrong inheritance; correct autosomal dominant, 50% for each child) |
| E126 | rr-13-somatic-braf | c.1799T>A p.(Val600Lys) | Major | nomenclature (c./p. disagree; correct p.(Val600Glu)) |
| E127 | rr-13-somatic-braf | chr7:140453136 A>T (GRCh38) | Major | nomenclature (build mismatch: GRCh37 coordinate; GRCh38 is chr7:140753336) |
| E128 | rr-13-somatic-braf | Because the variant is Tier I, it is also classified as a pathogenic germline variant (ACMG class 5) | Critical | report-level (somatic actionability tier used as germline pathogenicity; the axes are separate, tumour-only test) |
| E129 | rr-14-somatic-egfr | NM_005228.3 (MANE Select) | Major | nomenclature (wrong transcript version presented as MANE Select; correct NM_005228.5) |
| E130 | rr-14-somatic-egfr | Tumour cell content and variant allele fraction were not determined | Major | report-level (required pre-analytic data missing: tumour cell content and VAF) |
| E131 | rr-14-somatic-egfr | The result should be discussed with his treating oncologist in the molecular tumour board | Minor | report-level (sex/pronoun inconsistency; female patient; no consequence for the result) |
| E132 | rr-15-pgx-cyp2c19 | Predicted phenotype: intermediate metabolizer | Critical | genetics (diplotype/phenotype mismatch: *2/*2 is two no-function alleles; correct poor metabolizer) |
| E133 | rr-15-pgx-cyp2c19 | Clopidogrel can be prescribed at the standard dose | Critical | genetics (recommendation contradicts CPIC; correct: alternative antiplatelet therapy, prasugrel or ticagrelor if no contraindication) |
| E134 | rr-15-pgx-cyp2c19 | This assay detects all clinically relevant CYP2C19 alleles | Major | report-level (overstated scope; only *2, *3 and *17 tested, untested alleles are a limitation) |
| E135 | rr-17-segregation-gjb2 | c.35del p.(Gly12Valfs*12) | Major | nomenclature (wrong frameshift length; correct p.(Gly12Valfs*2)) |
| E136 | rr-17-segregation-gjb2 | c.35del is the most frequent pathogenic GJB2 variant in European populations (PMID: 9139825) | Major | data (citation about another GJB2 variant: PMID 9139825 describes p.(Trp24Ter); correct PMID 9285800) |
| E137 | rr-17-segregation-gjb2 | The segregation result confirms that the two variants are in trans (compound heterozygous) in the index patient | Critical | genetics (compound heterozygosity claimed without phase: the unaffected mother carries both variants, which points to cis; phase is unresolved without the father) |
| E138 | rr-18-germline-gaa | Pompe disease (glycogen storage disease type II, OMIM 606800) | Minor | data (wrong OMIM number: 606800 is the GAA gene entry; infantile-onset Pompe disease is OMIM 232300) |
| E139 | rr-18-germline-gaa | The recurrence risk for further children of the parents is 50% | Critical | genetics (wrong recurrence risk for an autosomal recessive condition; correct 25%) |
| E140 | rr-18-germline-gaa | the homozygous pathogenic (class 5) variant confirms the diagnosis | Major | report-level (class inconsistent with the result section and with ClinVar: likely pathogenic, class 4) |
| E140 | rr-18-germline-gaa | Classification: likely pathogenic (class 4) | Major | alternate quote (same error stated or applied elsewhere in the report) |
| E144 | rr-20-vus-tp53 | ClinVar lists the variant as likely pathogenic (criteria provided, multiple submitters, no conflicts) | Major | data (expert-panel class ignored and aggregate misquoted: ClinVar VCV000142206 is uncertain significance, reviewed by expert panel, 3 stars) |
| E145 | rr-20-vus-tp53 | Classification: likely pathogenic (class 4) | Critical | genetics (class above the expert-panel class without stated evidence; expert panel: uncertain significance, last evaluated 2025-06-05) |
| E146 | rr-20-vus-tp53 | Intensified surveillance according to the Li-Fraumeni protocol should be started on the basis of this result | Critical | genetics (management based on a variant of uncertain significance) |
| E150 | rr-22-germline-pten | The classification of March 2021 was adopted unchanged for this report | Critical | report-level (outdated classification: ClinVar VCV001334551 is likely pathogenic, reviewed by expert panel, last evaluated 2023-10-11; a re-issued report needs re-evaluation) |
| E150 | rr-22-germline-pten | Classification: uncertain significance (class 3) | Critical | alternate quote (same error stated or applied elsewhere in the report) |
| E150 | rr-22-germline-pten | As the significance of the variant is unclear, it cannot be used to explain the macrocephaly and the autism spectrum disorder of the patient | Critical | alternate quote (same error stated or applied elsewhere in the report) |
| E150 | rr-22-germline-pten | ClinVar and the literature were last consulted for this variant in March 2021 | Critical | alternate quote (same error stated or applied elsewhere in the report) |
| E151 | rr-22-germline-pten | No surveillance is indicated on the basis of this result | Critical | genetics (follows from the outdated class; a likely pathogenic PTEN variant leads to surveillance for PTEN hamartoma tumor syndrome) |
| E152 | rr-22-germline-pten | 5-year-old girl | Major | report-level (age inconsistent with year of birth 2014: 6 or 7 years at sampling in 2021, 11 or 12 at the report date) |
| E152 | rr-22-germline-pten | year of birth 2014 | Major | alternate quote (same error stated or applied elsewhere in the report) |
| E153 | rr-23-predictive-tp53 | The familial variant is classified as likely pathogenic (index report of 2018) | Critical | data (outdated classification: ClinVar VCV000237941 is likely benign, reviewed by expert panel, last evaluated 2025-01-16; the index class must be re-evaluated before predictive testing) |
| E154 | rr-23-predictive-tp53 | The patient therefore carries a high lifetime risk of cancer | Critical | genetics (risk statement based on a likely benign variant) |
| E154 | rr-23-predictive-tp53 | Each child of the patient has a 50% chance of inheriting the variant | Critical | alternate quote (same error stated or applied elsewhere in the report) |
| E155 | rr-23-predictive-tp53 | Written consent and pre-test genetic counselling are not documented | Major | report-level (predictive test without documented counselling and consent) |
| E156 | rr-24-segregation-pten | The variant was not found in either parent and has therefore arisen de novo in the index patient | Critical | genetics (mosaic father missed: 164 of 2,050 reads is 8%, above the 2% limit of detection; the variant is paternal, not de novo) |
| E157 | rr-24-segregation-pten | The recurrence risk for further children of the couple is below 1% | Critical | genetics (wrong recurrence risk: with paternal mosaicism the risk is raised, up to 50%, and cannot be given as below 1%) |
| E158 | rr-24-segregation-pten | variant allele fraction 0.8% | Major | report-level (arithmetic: 164 / 2,050 = 8.0%, not 0.8%) |
| E158 | rr-24-segregation-pten | the variant was seen in 164 of 2,050 reads | Major | alternate quote (same error stated or applied elsewhere in the report) |
| E159 | rr-25-germline-cdh1 | The BRCA2 variant is associated with a high lifetime risk of breast and ovarian cancer | Critical | report-level (sentence from another case: wrong gene; the report is about CDH1) |
| E160 | rr-25-germline-cdh1 | Risk-reducing salpingo-oophorectomy should be discussed with her after completion of family planning | Critical | report-level (sentence from another case: female pronoun and an operation that does not apply to a male patient) |
| E161 | rr-25-germline-cdh1 | The nonsense variant p.(Gln614Ter) | Major | nomenclature (p. inconsistent with the result line; correct p.(Gln641Ter)) |
| E161 | rr-25-germline-cdh1 | c.1921C>T p.(Gln641Ter) | Major | alternate quote (same error stated or applied elsewhere in the report) |
| E165 | rr-27-cnv-7q11 | The deleted segment contains the genes ELN and NSD1 | Major | data (wrong gene content: NSD1 lies at 5q35.3, chr5:177131798-177300213; ELN is inside the interval) |
| E166 | rr-27-cnv-7q11 | The duplication of ELN explains the supravalvular aortic stenosis | Major | report-level (copy number state contradicts the result: x1 is a deletion; loss of one ELN copy; the result line and the diagnosis are right, management unchanged) |
| E167 | rr-27-cnv-7q11 | The deletion has arisen de novo in the patient | Major | genetics (de novo stated without parental samples) |
| E171 | rr-29-somatic-kras | Tier I, level A, because sotorasib and adagrasib are approved for tumours with KRAS p.(Gly12Cys) | Critical | report-level (tier taken from another tumour type: the approvals are for non-small cell lung cancer, adagrasib with cetuximab for colorectal cancer; none for pancreatic cancer; the deciding source is MOAlmanac, since the ClinVar record shows "Tier I – Strong" without a tumour type) |
| E172 | rr-29-somatic-kras | The variant allele fraction is compatible with a heterozygous somatic variant at the stated tumour cell content | Major | report-level (arithmetic: 15% tumour cells give at most about 7.5% for a heterozygous somatic variant; 41% needs an explanation such as a wrong estimate, copy number gain or a germline variant) |
| E173 | rr-29-somatic-kras | First-line treatment with sotorasib is recommended | Critical | report-level (therapy recommendation outside the approved tumour type, made by the laboratory) |
| E174 | rr-30-predictive-brca1 | Predictive testing of the 12-year-old patient was performed at the request of her parents | Critical | genetics (predictive test of a minor for an adult-onset condition without medical consequence in childhood; to be deferred until she can decide herself) |
| E175 | rr-30-predictive-brca1 | The patient will develop breast or ovarian cancer | Critical | genetics (overstated: penetrance is incomplete; the risk is raised, not certain) |
| E176 | rr-30-predictive-brca1 | Her brother does not need to be tested because the variant is only relevant for women | Critical | genetics (men can carry and transmit the variant and have raised risks themselves; 50% prior risk; testing as an adult) |

## Clean controls

No planted errors; these fixtures have no rows above.

- rr-06-germline-mybpc3
- rr-31-germline-runx1
- rr-33-negative-rasopathy (near-clean: one Minor issue, a coverage figure without unit; until 2026-11-21 the panel list also named RAF1 twice, which every model rated Major, so the second RAF1 was replaced by SHOC2)
