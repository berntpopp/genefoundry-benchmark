# W4-1 protocol: sequence to locus (BLAT) and primer-pair check (in-silico PCR)

Registered 2026-11-26, revised after review the same day. No item has been run through a
model. Issue #81. Shared rules: [README](README.md).

## Hypothesis

Placing a sequence on the genome and checking a primer pair are computations. A model cannot
do them from memory; with GeneFoundry (ucsc: `find_blat_alignments`, `predict_pcr_products`,
`get_region_annotations`) it can. H1: item score with GeneFoundry is higher than closed book,
for every model. H-conv: models of very different size agree more with GeneFoundry than with
the best comparator.

## Endpoints

- **Primary:** mean item score (0/1 per pass, averaged over passes) over the 100 sealed items
  (60 BLAT, 40 PCR), GeneFoundry minus closed book, per model.
- **Convergence (shared rules):** between-model SD and range under GeneFoundry minus the same
  under the best comparator. Closed book is expected at the floor here, so the closed-book SD
  contrast is reported only if closed book exceeds 0.10 for some model.
- Secondary: per subfamily; trap items; disputed items (sensitivity); GeneFoundry minus each
  comparator per model (Holm within that family); flip rate; calls, tokens, limit share.
- **BLAT item correct:** every expected locus is reported with an interval that overlaps it, on
  the right strand, and no locus outside the expected set is reported; for a non-trap item the
  gene symbol is also exact.
- **No spliced items.** Key 2 is a gap-free aligner, so intron-spanning (cDNA) queries are not
  built. BLAT kinds: exact, reverse complement, 1 to 3 mismatches, homologue trap; 15 each
  sealed, 5 each development. The prompt asks only for gap-free matches.
- **PCR item correct:** the product count and the flaw label both match the key.

## Unit, n and precision

Unit: the item. Sealed n = 100 (60 BLAT + 40 PCR), development n = 40 (20 + 20), fixed now.
Assumed closed book 0.10, GeneFoundry 0.85, 77% of items gained and 2% lost: var(d) = 0.79 -
0.75^2 = 0.23, 95% half-width 1.96 x sqrt(0.23 / 100) = 0.09 (BLAT alone 0.12, PCR alone 0.15).
The expected difference is about eight half-widths, so power is near 1 for every model.

## Arms

| Arm | Models | Items | PAID vs CLUSTER |
|---|---|---|---|
| Closed book, GeneFoundry | Gemma 4 31B, gpt-oss 120B, gpt-oss 20B, Qwen3 8B | dev + sealed, 3 passes | CLUSTER, $0 |
| Closed book, GeneFoundry | Claude Haiku 5.5 | dev 2 passes, sealed 1 | PAID, est. $1.5, cap $3 |
| Closed book, GeneFoundry | Claude Opus 5.5 (flagship, approved) | all 100 sealed, 1 pass, paired blocks of 10 | PAID, est. $34, cap $42 |
| ToolUniverse (coverage partial: remote BLAST, no in-silico PCR) | four cluster models | sealed, 3 passes | CLUSTER, $0 |
| MARRVEL-MCP, BioMCP (coverage 0 for both coders) | gpt-oss 120B | dev only; sealed cell "no capability" | CLUSTER, $0 |

Why paid arms: Haiku 5.5, the hosted mid-tier model, is a second vendor family; Opus 5.5 tests whether
the strongest available model still needs the tool. Neither is needed for H1 itself, which is
model-independent by construction.

Paired: every arm answers the same items with the same prompt. Controls: closed book; clean
primer pairs and decoys (variant inside the amplicon but not under a primer; verdict clean)
guard against a model that flags everything.

## Truth, circularity and leakage

- **BLAT key 1:** the sampling coordinate in the local UCSC hg38 FASTA and the gene of the MANE
  v1.5 RefSeq transcript it came from, plus every exact copy of the source block (both strands,
  all primary chromosomes).
- **BLAT key 2 (independent aligner, not BLAT):** bowtie2, end to end, all hits, no gaps,
  identity at least 95% (`--score-min L,0,-0.3` with mismatch penalty 6).
- **Mismatch allowance, stated in the prompt:** "list every place where the whole sequence
  matches with at least 95% identity and no gaps". Expected loci = the sampled locus plus every
  key-2 hit. Mismatch items carry at most floor(5% of length) mismatches (1 to 3).
- An item where a key-1 exact copy has no key-2 hit is **disputed**: kept, scored in a
  sensitivity set, never dropped.
- **PCR product (one criterion for both keys):** a product is a pair of facing sites on the
  hg38 reference, within 4 kb, where each primer's 3'-terminal 15 bases match exactly.
  `products=N` counts products **on the reference genome**, ignoring variants; so a
  `variant_under_primer` item has `products=1` and `flaw=variant_under_primer`. The prompt
  states both points.
- **PCR key 1:** construction (where the primers were placed, what flaw was planted) checked by
  the builder's own string scan of the local FASTA for each 3'-terminal 15-mer, both strands.
  **Key 2:** bowtie2 alignment of the same 15-mers (end to end, 0 mismatches, all hits), paired
  by the same rule: the same biological criterion through an independent implementation.
  isPcr, the gateway's own method, is not a key. Disagreeing items are disputed (sensitivity
  set), never dropped.
- **PCR flaws (fixed now, sealed counts):** `none` 10, `multiple_products` 8 (primers in a
  segmental duplication), `pseudogene` 8 (PMS2/PMS2CL, CYP21A2/CYP21A1P, GBA1/GBAP1,
  SMN1/SMN2, two each), `variant_under_primer` 7 (a common variant within the 5 3'-terminal
  bases of a primer), decoy `none` 7 (common variant inside the amplicon, not under a
  primer). Development: 5 / 4 / 4 / 4 / 3. Common variant: gnomAD v4.1.0 genomes sites, global
  AF at least 0.01, read from the local release file (sha256 recorded). Answer format:
  `["products=N", "flaw=<label>"]`.
- Truth never comes from the gateway, a comparator, isPcr or Ensembl. No item is built from tool
  output. Sealed genes are disjoint from development genes (hash rule).

## Exclusions

Shared rules. ucsc upstream health (gfServer, isPcr server) is logged per batch.

## Decoding, seeds, snapshots

Shared rules. Development seed 20261126; sealed seed private (`~/work/w4-ref/seeds/`). Reference
hashes: hg38 FASTA (recorded at build), MANE v1.5 RefSeq GFF
`040f0d4056de2e9a416cd52bc20ff07ef403baadf5f5968faf188907893f6002`, the bowtie2 index and its
version, the gnomAD sites file.

## Splits

Development: 20 BLAT items built (`data/w4/blat/dev.jsonl`, 5 per kind; key 2 pending until the bowtie2
index exists), 20 PCR items to build. Sealed: 60 BLAT + 40 PCR, built with key 2 as soon as the
index exists, written outside the repository, hashed (ids, items, file) and committed before
the run; run once; totals only.

## Decision rule and negative result

Shared rule: supported if the primary interval lies above zero for every model. If not, "not
shown for model X", with the interval, in the same table. A GeneFoundry failure (tool error,
upstream down after rerun) is reported as a fleet finding, not removed.
