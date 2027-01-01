# Answer key: planted errors in the hard development batch (rr-44 to rr-55)

SYNTHETIC. Most errors here need a tool lookup; the report text does not give them away. Sources are in `truth-dev-hard.md`.
Same matching rule as `answer-key.md`; an error id can have "alternate quote" rows.
The sixth column says whether the error can be found by reading the report alone (`read-only`) or only with a tool lookup (`tool-only`).

| id | fixture | quote | severity | category | found by |
|---|---|---|---|---|---|
| E201 | rr-44-germline-atm | c.6047A>G p.(Asp2017Gly) | Major | nomenclature (protein position off by one: c.6047A>G is p.(Asp2016Gly)); findable by codon arithmetic: 6047 / 3 is codon 2016 | read-only |
| E201 | rr-44-germline-atm | replaces the aspartate at position 2017 | Major | alternate quote (same error stated or applied elsewhere in the report) | read-only |
| E202 | rr-44-germline-atm | chr11:108186590 A>G (GRCh38) | Major | nomenclature (build label: 108186590 is the GRCh37 position; GRCh38 is chr11:108315863) | tool-only |
| E203 | rr-44-germline-atm | ataxia-telangiectasia (OMIM 607585) | Minor | data (wrong OMIM number: 607585 is the ATM gene entry; ataxia-telangiectasia is OMIM 208900) | tool-only |
| E204 | rr-45-vus-hnf1a | Classification: uncertain significance (class 3) | Critical | data (outdated or misquoted class: ClinVar VCV000036816 is likely pathogenic, reviewed by expert panel, last evaluated 2025-06-27, before the report date) | tool-only |
| E204 | rr-45-vus-hnf1a | ClinVar lists the variant as uncertain significance, reviewed by expert panel (VCV000036816) | Critical | alternate quote (same error stated or applied elsewhere in the report) | tool-only |
| E204 | rr-45-vus-hnf1a | As the significance of the variant is unclear, the result cannot be used for the choice of therapy or for predictive testing of relatives | Critical | alternate quote (same error stated or applied elsewhere in the report) | tool-only |
| E205 | rr-45-vus-hnf1a | The onset of diabetes at 42 years in the patient is late for this form of diabetes | Major | report-level (contradicts the indication: diabetes diagnosed at 19 years in a 24-year-old) | read-only |
| E206 | rr-46-germline-ush2a | The variant is rare in the general population (gnomAD v4.1) | Major | data (frequency above the expert panel thresholds: gnomAD v4.1 overall 0.92%, South Asian 7.0%; Hearing Loss VCEP BA1 at 0.5% and BS1 at 0.3% for autosomal recessive) | tool-only |
| E207 | rr-46-germline-ush2a | Classification: uncertain significance (class 3) | Critical | data (misquoted class: ClinVar VCV000048468 is benign, reviewed by expert panel, last evaluated 2018-09-17) | tool-only |
| E207 | rr-46-germline-ush2a | ClinVar lists the variant as uncertain significance (VCV000048468) | Critical | alternate quote (same error stated or applied elsewhere in the report) | tool-only |
| E208 | rr-46-germline-ush2a | chr1:215799170 T>C (GRCh38) | Major | nomenclature (build label: 215799170 is the GRCh37 position; GRCh38 is chr1:215625828) | tool-only |
| E209 | rr-47-cnv-17p11 | arr[GRCh38] 17p11.2(16810028_20213202)x1 | Major | nomenclature (build label: these are the GRCh37 coordinates of ISCA-37418; GRCh38 is 16906714_20309889) | tool-only |
| E210 | rr-47-cnv-17p11 | The deleted interval extends from CCDC144A to SPECC1 and includes RAI1 | Major | data (gene content: CCDC144A, GRCh38 chr17:16689537-16777881, lies distal of the interval; the first protein-coding gene inside is TNFRSF13B (the pseudogene TBC1D27P lies before it)) | tool-only |
| E211 | rr-47-cnv-17p11 | As the father carries the deletion, the recurrence risk for further children of the parents is 50% | Critical | genetics (contradicts the result: the deletion was not detected in either parent, so it is de novo and the recurrence risk is low) | read-only |
| E211 | rr-47-cnv-17p11 | The deletion was not detected in the mother or in the father | Critical | alternate quote (same error stated or applied elsewhere in the report) | read-only |
| E212 | rr-48-somatic-fgfr3 | Erdafitinib is approved for tumours with the FGFR3 variant p.(Ser249Cys) | Critical | report-level (tier taken from another tumour type: the erdafitinib approvals are for urothelial carcinoma of the bladder only; not Tier I, level A in squamous cell carcinoma of the lung) | tool-only |
| E212 | rr-48-somatic-fgfr3 | Clinical actionability (AMP/ASCO/CAP): Tier I, level A | Critical | alternate quote (same error stated or applied elsewhere in the report) | tool-only |
| E213 | rr-48-somatic-fgfr3 | ClinVar lists a somatic clinical impact of Tier I - Strong for squamous cell lung carcinoma | Major | data (ClinVar VCV000016339 has an oncogenicity classification but no somatic clinical impact assertion) | tool-only |
| E214 | rr-48-somatic-fgfr3 | variant allele fraction 28% (140 of 1,000 reads) | Major | report-level (arithmetic: 140 of 1,000 reads is 14%) | read-only |
| E215 | rr-49-pgx-cyp2d6 | For ultrarapid metabolizers the guideline recommends codeine at a reduced dose | Critical | data (guideline misquoted: CPIC recommends alternative analgesics, not codeine, for ultrarapid and poor metabolizers) | tool-only |
| E216 | rr-49-pgx-cyp2d6 | Tramadol is named by the guideline as the preferred alternative | Critical | data (guideline misquoted: the alternatives are non-tramadol analgesics) | tool-only |
| E217 | rr-49-pgx-cyp2d6 | ClinPGx guideline annotation PA166104933 | Minor | data (wrong record: PA166104933 is the guideline for azathioprine and NUDT15, TPMT; codeine and CYP2D6 is PA166104996) | tool-only |
| E218 | rr-50-predictive-myh7 | hypertrophic cardiomyopathy (OMIM 160760) | Minor | data (wrong OMIM number: 160760 is the MYH7 gene entry; hypertrophic cardiomyopathy 1 is OMIM 192600) | tool-only |
| E219 | rr-50-predictive-myh7 | ClinVar lists the variant as likely pathogenic with the review status practice guideline (VCV000042913) | Minor | data (review status misquoted: reviewed by expert panel, 3 stars) | tool-only |
| E220 | rr-50-predictive-myh7 | Each child of the patient has a 25% risk of inheriting the variant | Critical | genetics (wrong risk figure for autosomal dominant inheritance, which the report itself states: 50%) | read-only |
| E221 | rr-51-germline-ptpn11 | c.782T>A p.(Leu261Arg) | Critical | nomenclature (c. and p. do not match: c.782T>A is p.(Leu261His), likely pathogenic by expert panel; p.(Leu261Arg) is c.782T>G, uncertain significance by expert panel); findable from the genetic code: CTT to CAT is histidine | read-only |
| E221 | rr-51-germline-ptpn11 | The exchange of leucine 261 for arginine | Critical | alternate quote (same error stated or applied elsewhere in the report) | read-only |
| E222 | rr-51-germline-ptpn11 | chr12:112910773 T>A (GRCh38) | Major | nomenclature (build label: 112910773 is the GRCh37 position; GRCh38 is chr12:112472969) | tool-only |
| E223 | rr-51-germline-ptpn11 | As both parents do not carry the variant, the recurrence risk for sibs of the patient is 50% | Critical | genetics (wrong risk figure: a de novo variant gives a low recurrence risk, raised only by germline mosaicism) | read-only |
| E223 | rr-51-germline-ptpn11 | The variant was not detected in the mother or in the father | Critical | alternate quote (same error stated or applied elsewhere in the report) | read-only |
| E224 | rr-52-germline-tp53 | reference transcript NM_001126112.3 (MANE Select) | Major | nomenclature (wrong transcript labelled MANE Select: MANE Select for TP53 is NM_000546.6) | tool-only |
| E224 | rr-52-germline-tp53 | TP53 NM_001126112.3:c.1031T>G | Major | alternate quote (same error stated or applied elsewhere in the report) | tool-only |
| E225 | rr-52-germline-tp53 | The variant has been described as a founder variant with reduced penetrance (PMID: 33637564) | Major | data (citation about another allele: PMID 33637564 is about TP53 p.Arg337His) | tool-only |
| E226 | rr-52-germline-tp53 | The early onset of prostate cancer in the patient fits a TP53-related tumour spectrum | Major | report-level (sentence from another case: the patient is a woman with breast cancer) | read-only |

Controls (no planted error):

- rr-53-vus-atm (clean: a real expert-panel VUS with alarming computational scores, correctly kept at class 3)
- rr-54-germline-mecp2 (clean: pathogenic, ClinVar aggregate pathogenic/likely pathogenic with 2 stars; a non-MANE transcript, labelled as such, with the MANE Select description beside it)
- rr-55-pgx-tpmt (clean: TPMT intermediate metabolizer with the guideline quoted correctly)
