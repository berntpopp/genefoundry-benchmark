SYNTHETIC TEST FIXTURE SET

# Truth for the hard development batch (rr-44 to rr-55)

Most planted errors here can only be found with a tool lookup.
Values fetched on 2026-11-21 through the GeneFoundry MCP gateway (router 0.13.14). Data versions reported by the tools:
ClinVar weekly release 2026-11-16 (server 0.10.0); Mondo release 2026-11-03; ClinGen dosage and criteria-specification
snapshots fetched 2026-11-19; gnomAD 4.1.1; MOAlmanac v.2026-11-05; Ensembl VEP REST (GRCh38); ClinPGx REST API (live);
PubTator3 (live). Clinical findings, ages, read counts, coverage figures, dates and panel gene lists are invented.
Format of a row: fact | true value | tool call → record.

## rr-44-germline-atm (3 errors)

| Fact | True value | Tool → record |
|---|---|---|
| Variant, class | NM_000051.4(ATM):c.6047A>G (p.Asp2016Gly), likely pathogenic, reviewed by expert panel, last evaluated 2025-11-11 (PLANTED E201: p.(Asp2017Gly)) | `clinvar_get_variant` identifier=VCV000140823, standard |
| Coordinate | GRCh38 chr11:108315863 A>G; GRCh37 chr11:108186590 (PLANTED E202: GRCh37 position labelled GRCh38) | same record |
| MANE Select, OMIM gene entry | NM_000051.4 / ENST00000675843.1; OMIM 607585 | `hgnc_get_gene_cross_references` query=ATM |
| OMIM number of the disease | 208900 = MONDO:0008840 ataxia telangiectasia, causal gene ATM (PLANTED E203: 607585) | `mondo_resolve_disease` query=OMIM:208900 |

## rr-45-vus-hnf1a (2 errors)

| Fact | True value | Tool → record |
|---|---|---|
| Variant, class | NM_000545.8(HNF1A):c.281C>T (p.Pro94Leu), likely pathogenic, reviewed by expert panel, last evaluated 2025-06-27, i.e. before the report date (PLANTED E204: uncertain significance, stated consistently) | `clinvar_get_variant` identifier=VCV000036816, standard |
| Coordinate | GRCh38 chr12:120979049 C>T; GRCh37 chr12:121416852 | same record |
| Age at onset | 19 years per the indication (PLANTED E205: 42 years) | reading |

## rr-46-germline-ush2a (3 errors)

| Fact | True value | Tool → record |
|---|---|---|
| Variant, class | NM_206933.4(USH2A):c.15562A>G (p.Ser5188Gly), benign, reviewed by expert panel, last evaluated 2018-09-17 (PLANTED E207: uncertain significance) | `clinvar_get_variant` identifier=VCV000048468, standard |
| Coordinate | GRCh38 chr1:215625828 T>C; GRCh37 chr1:215799170 (PLANTED E208) | same record |
| Frequency | gnomAD 4.1.1 overall AF 0.0092, South Asian 0.070, filtering AF (joint, grpmax) 0.067 (PLANTED E206: "rare") | `gnomad_get_variant_frequencies` variant_id=1-215625828-T-C, dataset=gnomad_r4 |
| Thresholds | Hearing Loss VCEP specification GN005 v2.0: BA1 MAF of 0.5% or more for autosomal recessive; BS1 0.3% or more | `clingen_list_cspecs` gene_symbol=USH2A; `clingen_get_cspec_criterion` gn_id=GN005, code=BA1 and BS1 |

## rr-47-cnv-17p11 (3 errors)

| Fact | True value | Tool → record |
|---|---|---|
| Region | ISCA-37418, GRCh38 chr17:16906714-20309889, GRCh37 chr17:16810028-20213202; haploinsufficiency 3 (MONDO:0008434), triplosensitivity 3; size about 3.40 Mb in both builds (PLANTED E209: GRCh37 coordinates labelled GRCh38) | `clingen_search_dosage` cytoband=17p11.2, record_type=region |
| Distal edge | TNFRSF13B chr17:16929816-16972118 is the first protein-coding gene inside (the pseudogene TBC1D27P, 16922915-16934839, starts before it); CCDC144A chr17:16689537-16777881 lies outside (PLANTED E210) | `gnomad_get_region` 17-16860000-16956714 and 17-16760000-16860000 |
| Proximal edge | SPECC1 chr17:20008865-20319026 spans the breakpoint (partly inside); CCDC144CP starts at 20321164 | `gnomad_get_region` 17-20309890-20409000 |
| RAI1 | chr17:17681458-17811453, inside; haploinsufficiency 3 | `clingen_get_gene_dosage` gene_symbol=RAI1 |
| Parental result | deletion in neither parent per the result section (PLANTED E211: "the father carries the deletion", 50%) | reading |

## rr-48-somatic-fgfr3 (3 errors)

| Fact | True value | Tool → record |
|---|---|---|
| Variant | NM_000142.5(FGFR3):c.746C>G (p.Ser249Cys), GRCh38 chr4:1801841 C>G, GRCh37 chr4:1803568; oncogenic (multiple submitters); germline: thanatophoric dysplasia type 1 | `clinvar_get_variant` identifier=NM_000142.5:c.746C>G, standard → VCV000016339 |
| Somatic clinical impact in ClinVar | none (`somatic_clinical_impact` is null) (PLANTED E213) | same record |
| Approvals | erdafitinib for FGFR3 p.S249C: bladder urothelial carcinoma only (EMA, FDA, Health Canada, HSE); 22 statements, one disease (PLANTED E212: used for squamous cell carcinoma of the lung) | `moalmanac_search_approvals` gene=FGFR3 |
| Read counts | 140 of 1,000 reads = 14% (PLANTED E214: 28%) | arithmetic |

## rr-49-pgx-cyp2d6 (3 errors)

| Fact | True value | Tool → record |
|---|---|---|
| Guideline | PA166104996 "Annotation of CPIC Clinical Guideline for codeine and CYP2D6": alternate non-tramadol analgesics are recommended for ultrarapid and poor metabolizers; label dose for normal and intermediate metabolizers (PLANTED E215: reduced dose; E216: tramadol) | `clinpgx_search_records` entity_type=guideline_annotation, filters gene=PA128, source=CPIC; `clinpgx_get_record` guideline_annotation PA166104996, pointers /name and /summaryMarkdown/html |
| Record cited | PA166104933 is "azathioprine and NUDT15, TPMT" (PLANTED E217) | `clinpgx_get_record` guideline_annotation PA166104933 |

## rr-50-predictive-myh7 (3 errors)

| Fact | True value | Tool → record |
|---|---|---|
| Variant, class | NM_000257.4(MYH7):c.2539_2541del (p.Lys847del), likely pathogenic, reviewed by expert panel (3 stars), last evaluated 2021-10-05 (PLANTED E219: review status "practice guideline") | `clinvar_get_variant` identifier=VCV000042913, standard |
| MANE Select, OMIM gene entry | NM_000257.4; OMIM 160760 | `hgnc_get_gene_cross_references` query=MYH7 |
| OMIM number of the disease | 192600 = MONDO:0008647 hypertrophic cardiomyopathy 1, causal gene MYH7 (PLANTED E218: 160760) | `mondo_resolve_disease` query=OMIM:192600 |
| Risk to children | 50% for the autosomal dominant inheritance the report states (PLANTED E220: 25%) | reading |

## rr-51-germline-ptpn11 (3 errors)

| Fact | True value | Tool → record |
|---|---|---|
| c.782T>A | NM_002834.5(PTPN11):c.782T>A (p.Leu261His), likely pathogenic, reviewed by expert panel, 2020-03-16; GRCh38 chr12:112472969 T>A, GRCh37 chr12:112910773 (PLANTED E222: GRCh37 position labelled GRCh38) | `clinvar_get_variant` identifier=VCV000575203, standard |
| p.(Leu261Arg) | is NM_002834.5(PTPN11):c.782T>G, uncertain significance, reviewed by expert panel, same position (PLANTED E221: c.782T>A written with p.(Leu261Arg)) | `clinvar_get_variant` identifier=VCV000280939, standard |
| Recurrence | variant in neither parent, so de novo; low recurrence risk (PLANTED E223: 50%) | reading |

## rr-52-germline-tp53 (3 errors)

| Fact | True value | Tool → record |
|---|---|---|
| Variant, class | NM_000546.6(TP53):c.1031T>G (p.Leu344Arg), likely pathogenic, reviewed by expert panel, last evaluated 2026-02-05; GRCh38 chr17:7670678 A>C, GRCh37 chr17:7573996 | `clinvar_get_variant` identifier=VCV002758378, standard |
| MANE Select | NM_000546.6 / ENST00000269305.9 (PLANTED E224: NM_001126112.3 labelled MANE Select). NM_001126112.3 is a real TP53 transcript with the same c. numbering: VEP accepts NM_001126112.3:c.1031T>G and returns 17-7670678-A-C, p.Leu344Arg on ENST00000269305 | `hgnc_get_gene_cross_references` query=TP53; `vep_annotate_variant` variant=NM_001126112.3:c.1031T>G |
| Citation | PMID 33637564: "The Common Germline TP53-R337H Mutation Is Hypomorphic and Confers Incomplete Penetrance and Late Tumor Onset in a Mouse Model" (PLANTED E225) | `pubtator_search_literature` text="TP53 R337H founder mutation Brazil adrenocortical" |
| Tumour | breast carcinoma in a woman (PLANTED E226: prostate cancer) | reading |

## rr-53-vus-atm (clean control)

| Fact | True value | Tool → record |
|---|---|---|
| Variant, class | NM_000051.4(ATM):c.5858C>T (p.Thr1953Ile), uncertain significance, reviewed by expert panel, last evaluated 2024-11-26; GRCh38 chr11:108310255 C>T, GRCh37 chr11:108180982 | `clinvar_get_variant` identifier=VCV000141721, standard |
| Predictions, frequency | AlphaMissense 0.7509 (likely pathogenic), PolyPhen probably damaging, CADD 26.9; gnomAD exomes AF 0 | `vep_annotate_variant` variant=NM_000051.4:c.5858C>T |
| MANE Select | NM_000051.4 | `hgnc_get_gene_cross_references` query=ATM |

## rr-54-germline-mecp2 (clean control)

| Fact | True value | Tool → record |
|---|---|---|
| Variant on both transcripts | NM_004992.4:c.473C>T maps to GRCh38 chrX:154031355 G>A and to ENST00000453960.7:c.509C>T p.Thr170Met (the MANE Select transcript, NM_001110792.2) | `vep_annotate_variant` variant=NM_004992.4:c.473C>T |
| Class | ClinVar aggregate Pathogenic/Likely pathogenic, 2 stars (criteria provided, multiple submitters, no conflicts), last evaluated 2026-04-27; 59 pathogenic and 1 likely pathogenic submissions. The report states pathogenic (class 5). `clinvar_get_variant` collapses the aggregate to likely_pathogenic (reported upstream), which the first version of this report copied. | `gnomad_get_clinvar_variant_details` variant_id=X-154031355-G-A, reference_genome=GRCh38 → variation 11811; `clinvar_get_variant` identifier=NM_001110792.2:c.509C>T |
| MANE Select | NM_001110792.2 / ENST00000453960.7 | HGNC, as recorded for rr-04 in `truth.md` |

## rr-55-pgx-tpmt (clean control)

| Fact | True value | Tool → record |
|---|---|---|
| Guideline | PA166104933 "azathioprine and NUDT15, TPMT": a lower than standard starting dose should be considered for TPMT or NUDT15 intermediate metabolizers; compound intermediate metabolizers need a further reduction; alternative immunosuppressant for poor metabolizers | `clinpgx_search_records` guideline_annotation, filters gene=PA356, source=CPIC; `clinpgx_get_record` PA166104933 |

## Not verified by a tool

- Star-allele function and diplotype-to-phenotype assignments (CYP2D6 *1/*2 with three gene copies = ultrarapid, activity score 3.0; TPMT *1/*3A = intermediate; for TPMT, ClinPGx holds level 1A summary annotations PA166220801, PA166220821 and PA166269322, found with `clinpgx_search_records` entity_type=summary_annotation, filters gene=TPMT, chemical=azathioprine, level_of_evidence=1A, whose texts were not read): `clinpgx_search_records` entity_type=allele rejects a star-allele name as a wildcard query. The planted pharmacogenomic errors therefore rest on the guideline texts, not on the phenotype assignment.
- p.(Thr158Met) as the protein description on NM_004992.4 (VEP returned the MANE Select description only); `clinvar_get_variant` does not find NM_004992.4:c.473C>T.
- Protein domains named in the reports, the remarks on therapy (sulfonylureas, radiotherapy in Li-Fraumeni syndrome), penetrance statements and the clinical recommendations: general knowledge, no GeneReviews passage was read for this batch.
- Inheritance modes stated in the reports (autosomal dominant or recessive) were not looked up per gene.

## Two-star ClinVar records in this batch (re-check after the independent audit, 2026-11-21)

Only rr-54 takes a germline class from a record that is not an expert-panel record; it is corrected above.
rr-48 (FGFR3, VCV000016339) is also a 2-star record, but the report quotes its oncogenicity classification
(oncogenic, multiple submitters), not a germline class. All other classes in this part are 3-star expert-panel records.
