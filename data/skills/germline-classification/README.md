SYNTHETIC TEST FIXTURE SET (real public ClinVar records, used as a test key)

# Germline variant classification gold set

100 ClinVar variants whose germline classification was set by an expert panel
(review status "reviewed by expert panel", 3 stars). Used as the answer key for
testing a germline variant classification workflow skill. Research test data
only, not for clinical use.

## Counts

| tier                   | dev | heldout | all |
|------------------------|-----|---------|-----|
| pathogenic             | 14  | 6       | 20  |
| likely pathogenic      | 14  | 6       | 20  |
| uncertain significance | 14  | 6       | 20  |
| likely benign          | 14  | 6       | 20  |
| benign                 | 14  | 6       | 20  |
| total                  | 70  | 30      | 100 |

No tier is short. No 4-star (practice guideline) record is included; all rows are 3 stars.

Genes (13): ATM 8, CDH1 8, GAA 8, HNF1A 8, LDLR 8, MYH7 8, PAH 8, PTEN 8,
PTPN11 8, RUNX1 8, TP53 8, USH2A 7, MLH1 5. At most 3 variants per gene per
tier and 8 per gene (checked in `split.py`).

Consequence hints (read from the variant name, not from an annotation tool):
missense 57, splice 17, synonymous 8, frameshift 6, other 6, inframe 4, nonsense 2.

| tier                   | missense | splice | synonymous | frameshift | nonsense | inframe | other |
|------------------------|----------|--------|------------|------------|----------|---------|-------|
| pathogenic             | 8        | 4      | 0          | 3          | 2        | 2       | 1     |
| likely pathogenic      | 12       | 4      | 0          | 2          | 0        | 2       | 0     |
| uncertain significance | 15       | 3      | 0          | 1          | 0        | 0       | 1     |
| likely benign          | 10       | 4      | 6          | 0          | 0        | 0       | 0     |
| benign                 | 12       | 2      | 2          | 0          | 0        | 0       | 4     |

(The list of hard items is omitted here: it names held-out variants.)

## Files

- `all.jsonl`: one object per variant. Fields: `id`, `gene_symbol`, `hgvs`
  (ClinVar's own record name), `vcv`, `variation_id`, `classification`,
  `review_status`, `star_rating`, `consequence_hint`, `clinvar_release_date`,
  `source_tool`, `retrieved_at` (UTC, from the tool response).
- `dev.jsonl`, `heldout.jsonl`: 70/30 split, stratified by classification.
- `split.py`: rereads `all.jsonl`, checks it, rewrites both split files with
  `random.Random(20261121)` and prints the tier × split table. Standard library only.

## How it was built

- Source: GeneFoundry MCP gateway, tool `clinvar_get_variants_by_gene`
  (clinvar backend, server version 0.10.0), called with `min_stars=3` and one
  `classification` filter per call, 2 to 8 rows per call, sorted by name or by
  variation ID with an offset.
- 66 listing calls plus 2 `search_tools` calls, 2026-11-20 23:45 to 23:48 UTC.
- ClinVar weekly release reported by the tool: Mon, 16 Nov 2026 21:41:14 GMT.
- Every row was copied from a tool response in that session. Rows were picked
  by hand from the returned pages to mix variant types; they are not a random
  sample of expert-panel records.
- The tool's tokens `likely_pathogenic`, `vus`, `likely_benign` are written
  here as `likely pathogenic`, `uncertain significance`, `likely benign`.

## Intended scoring

- Primary: exact match on the five tiers.
- Secondary: within-one-tier tolerance on the order
  pathogenic > likely pathogenic > uncertain significance > likely benign > benign.

## Limits

- A model with ClinVar access (or one that memorised ClinVar) can look the
  answer up. The set measures classification reasoning only when lookup of the
  variant's own record is blocked or controlled for.
- Classifications are a snapshot of one ClinVar release. Expert panels revise
  records; a row may have changed since. Recheck against the current release
  before reporting results.
- Only the aggregate classification and review status from the gene listing
  were read. Not verified: the per-variant record (`clinvar_get_variant` was
  not called), which expert panel submitted each record, the condition the
  classification applies to, submissions from other laboratories that disagree
  with the panel, and the date of the panel's last evaluation.
- Not every record is from a ClinGen variant curation expert panel with a
  gene-specific specification. MLH1 records are likely from InSiGHT, and older
  records in other genes may predate the current specification.
- Recessive genes (PAH, GAA, USH2A, partly ATM) are classified for the
  recessive condition; the row does not carry the condition or inheritance.
- `consequence_hint` is a reading of the name. "splice" covers canonical sites
  and nearby intronic positions (for example c.1552-13G>A, c.1706-10G>A,
- (one example naming a held-out item is omitted here)
  with a consequence annotation tool.
- Transcript versions are as ClinVar names them and are not uniform
  (RUNX1 NM_001754.4 and .5, MLH1 NM_000249.3 and .4). GC096 (MLH1) is a
  multi-exon deletion with undefined breakpoints.
- Small and unevenly spread: 13 genes, 57 of 100 rows are missense, only 2
  nonsense. Per-tier accuracy has a wide interval at 20 items (6 in heldout).
