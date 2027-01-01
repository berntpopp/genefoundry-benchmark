---
name: phenotype-to-candidate-genes
description: Use when ranking or choosing the causal gene for a patient from HPO phenotypes (optionally with a candidate gene list from exome/genome variants), via the GeneFoundry gateway. Research use only; not clinical decision support.
---

# Phenotype to candidate genes

Goal: pick the most likely causal gene for a patient's phenotypes in about 4-6 tool calls,
and say which evidence decided it.

## Steps

1. **Phenotypes to HP ids.** If the input already has HP ids, use them as given. Otherwise
   resolve each free-text phenotype with `hpo_search_terms` (take the top hit; do not page).
   Note phenotypes stated as absent: they go in `excluded_hpo_ids`.
2. **Candidate genes, once, in batch.** If candidate genes are given as anything other than
   gene symbols or NCBI gene ids (Ensembl ENSG, HGNC:, RefSeq, UniProt), translate the whole
   list in ONE `hgnc_resolve_symbols_batch` call. Never resolve genes one at a time.
   Transcript ids (ENST...) are not gene ids.
3. **One ranking call.** Call `hpo_score_genes_for_phenotypes` ONCE with all `hpo_ids`, the
   `excluded_hpo_ids`, and `candidate_genes` (if any). Never score terms one at a time.
   Do not page the ranking with `offset`.
4. **Close call only.** If `close_call` is false, the answer is rank 1. If `close_call` is
   true, compare only the tied top genes (usually 2-3): call `gencc_get_gene_curations`
   (or `clingen_get_gene_validity`) for each, and prefer the gene whose curated disease
   matches the phenotype best and has the stronger classification (Definitive > Strong >
   Moderate > Limited). Do not pick rank 1 just because it is first.
5. **Stop.** Answer after step 3 (clear winner) or step 4 (close call). Do not keep checking.
   If a tool errors or is rate-limited, do not repeat the identical call: continue with what
   you have and state what is missing.

## Output

- **Answer:** gene symbol (HGNC id)
- **Deciding evidence:** score and best-matching disease from the ranking; for a close call,
  the curation that broke the tie
- **Runner-up(s):** gene and why it lost
- **Not found / not used:** inputs that were ignored or unranked, and any source that failed
- Research use only; not clinical decision support.
