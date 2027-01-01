# W4-2 protocol: HGVS naming and liftover between GRCh37 and GRCh38

Registered 2026-11-26, revised after review the same day. No item has been run through a
model. Issue #82. Shared rules: [README](README.md).

## Hypothesis

Writing the normalised name of a variant and moving it between builds need the reference
sequence, the transcript structure and the chain alignment, which a model does not hold for
random positions. H1: item score with GeneFoundry (vep: `resolve_variant`, `recode_variant`,
`liftover_variant`; gnomad: `compute_variant_liftover`) is higher than closed book, for every
model. H-conv as in W4-1.

## Endpoints

- **Primary:** mean item score over the 100 sealed items (60 HGVS, 40 liftover), GeneFoundry
  minus closed book, per model.
- **Convergence:** shared rules (closed book expected at the floor).
- Secondary: per subfamily; protein name (HGVS); **position-only liftover score, the same rule
  for every arm**; count of GeneFoundry answers resting on a `ref_not_validated` liftover;
  GeneFoundry minus each comparator (Holm within that family); disputed items (sensitivity);
  flip rate; calls, tokens, limit share; items rerun for upstream failure.
- **HGVS item correct:** the genomic name and the coding name both match the key exactly after
  removing white space. For a wrong-reference-base item, correct means the answer says the name
  is invalid and gives the true reference base.
- **Liftover item correct (primary, every arm):** exact target position and exact alleles in the
  target build, or "no unique mapping" where that is the key; interval items need both ends.
  **A GeneFoundry answer that rests on a liftover flagged `ref_not_validated` (vep-link v1.3.1)
  scores like any other answer: if its alleles are missing or wrong, it scores 0.** There is no
  arm-specific credit.

## HGVS formatting rules (fixed now)

- Genomic: `NC_0000NN.v:g.` on the GRCh38 RefSeq accession with version.
- Coding: the MANE Select `NM_` with version, `c.`.
- 3' rule: indels are shifted to the most 3' position **of the transcript** for `c.` (right on
  the genome for plus-strand genes, left for minus-strand genes) and to the most 3' genomic
  position (right) for `g.`. The builder applies this per strand.
- A duplication is written `dup`, not `ins`; deletions without the deleted bases (`del`, not
  `delA`); a deletion-insertion is `delins`; protein, when asked, in three-letter code in
  parentheses, `p.(Arg117His)`.

## Subtypes (fixed now, sealed counts)

- HGVS (60): 10 each of 5'-shifted indel, duplication written as insertion, missing transcript
  version, gene symbol in place of transcript, wrong reference base, and correct-input
  controls. Development: 20 in the same proportions (about 3 each).
- Liftover (40): 10 SNV 37 to 38, 10 SNV 38 to 37, 6 indels, 6 intervals (10 kb to 1 Mb),
  4 no unique mapping, 4 changed reference allele. Development: 20 in the same proportions.

## Unit, n and precision

Unit: the item. Sealed n = 100, development n = 40, fixed now. Assumed closed book 0.05,
GeneFoundry 0.80, 77% gained and 2% lost: half-width 0.09 (HGVS alone 0.12, liftover 0.15). One
item per gene on the sealed side.

## Arms

| Arm | Models | Items | PAID vs CLUSTER |
|---|---|---|---|
| Closed book, GeneFoundry | Gemma 4 31B, gpt-oss 120B, gpt-oss 20B, Qwen3 8B | dev + sealed, 3 passes | CLUSTER, $0 |
| Closed book, GeneFoundry | Claude Haiku 5.5 | dev 2 passes, sealed 1 | PAID, est. $1.5, cap $3 |
| Closed book, GeneFoundry | Claude Opus 5.5 (flagship, **conditional**: runs only if the W2 spend rule in README holds; fixed before any W2 result) | sealed, 1 pass, paired blocks of 10 | PAID if run, est. $34, cap $42 |
| MARRVEL-MCP (HGVS partial, liftover 1) | four cluster models | sealed, 3 passes | CLUSTER, $0 |
| ToolUniverse (HGVS 1 via VariantValidator / Mutalyzer; liftover 1 via Ensembl map) | four cluster models | sealed, 3 passes | CLUSTER, $0 |
| BioMCP (HGVS 1 via Mutalyzer / VariantValidator; liftover 0) | four cluster models | sealed, 3 passes | CLUSTER, $0 |

**Key-reading arms:** ToolUniverse and BioMCP reach VariantValidator and Mutalyzer, which are
validators of the same kind as the HGVS keys. Their HGVS cells are reported as "key-reading",
apart from the other arms, and are not used for the convergence contrast on HGVS.

Paired: every arm answers the same items with the same prompt. Controls: closed book;
correct-input HGVS items and plain one-to-one liftover SNVs guard against a model that
"corrects" everything.

## Truth, circularity and leakage

- Variants are built from local files: positions sampled from MANE v1.5 coding exons in the
  local hg38 FASTA; GRCh37 positions from the local hg19 FASTA
  (`ac73947d38df63ccb00724520a5c31d880c1ca423702ca7ccb7e6c2182a362d9`).
- **HGVS key 1:** the builder's own code (3' shift per strand on the FASTA, coding position from
  the MANE GFF exons). **Key 2:** biocommons `hgvs` (its own transcript data from UTA). Items
  where they disagree are disputed (sensitivity set).
- **Liftover key 1:** `pyliftover` with the UCSC chains run locally (hg19ToHg38
  `5c0598e500ceb5a78c73086929e8ef993aec309bcafb595139b53d440b125a1d`, hg38ToHg19), alleles from
  both FASTAs. **Key 2:** the UCSC `liftOver` binary on the same chains and a round trip.
  **Key 3 (independent alignment, M1):** NCBI's GRCh37-GRCh38 assembly alignment (NCBI Remap /
  GRC), the file pinned by sha256 before the build: NCBI Remap 3.0, GRCh37.p13→GRCh38.p14
  `GCF_000001405.25-GCF_000001405.40.gff` (sha256 `73a517fb…3cf41`) and the reverse directory's
  `GCF_000001405.40-GCF_000001405.25.gff` (sha256 `8f487ba5…2c2`), both dated 2022-04-19 on the
  FTP; full hashes in `~/work/w4-ref/SHA256SUMS`. Each direction uses its own file (no inversion).
  Keys 1 and 2 share the chains, so key 3 is
  the independent one. **Items where key 3 disagrees with key 1 are dropped and counted**
  (`liftover_dropped_key_disagree_n`); this is the one place a key disagreement drops an item,
  because without an agreeing independent key there is no truth. **Replacement:** a dropped
  candidate is replaced by the next candidate of the same subtype drawn by the builder's seeded
  sampler, so the sealed set keeps exactly 40 liftover items in the registered subtype counts;
  the number of replacements is logged. **"No unique mapping" items:** key 3 agrees when its
  alignment also has no single target segment for the position (no hit, or hits in more than
  one target segment); a single key-3 hit makes the item disagree and it is replaced.
- Never Ensembl, never the gateway: the gateway's liftover calls rest.ensembl.org, so Ensembl
  output cannot be truth.
- Leakage: random positions cannot be memorised; sealed genes are disjoint from development
  genes. No item comes from ClinVar names.

## Exclusions

Shared rules, plus a health call to the vep liftover route (GRCh37 Ensembl REST) before each
batch. If that route is down for more than a day, the liftover part is postponed, not scored,
for every arm.

## Decoding, seeds, snapshots

Shared rules. Development seed 20261126; sealed seed private. Hashes of both FASTAs, the
chains, the NCBI alignment, the MANE GFF, and the `hgvs` and UTA versions are recorded at
build.

## Splits

Development 20 + 20, built and audited first. Sealed 60 + 40, built as soon as the keys exist,
outside the repository, hashed and committed before the run; run once; totals only.

## Decision rule and negative result

Shared rule (every model). A liftover arm lost to an Ensembl outage is reported as a fleet
finding with its count, not as a model failure.
