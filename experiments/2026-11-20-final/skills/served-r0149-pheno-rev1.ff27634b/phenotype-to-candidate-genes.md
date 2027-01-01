---
name: phenotype-to-candidate-genes
description: Use when a patient's phenotypes (HPO terms or clinical features) must be matched to the most likely causal gene, with or without a candidate gene list from exome or genome variants — e.g. "which of these genes explains seizures, hypotonia and microcephaly", "rank candidate genes for these HPO terms", "pick the causal gene for this case". Research use only.
---

# Phenotype to candidate genes

Use this skill only to rank genes for a set of phenotypes. A question about one known gene
(its diseases, its phenotypes) is a single direct lookup: answer it without this skill.

Goal: the most likely causal gene in 1–3 tool calls, never more than 4.
`hpo_score_genes_for_phenotypes` does the ranking itself (all terms, ontology-aware); do not
rebuild it from single-term lookups, term searches or gene-by-gene phenotype lists.

## Steps

1. **HP ids.** Pass HP ids exactly as given; they need no lookup. Only if some features are
   free text without an HP id, resolve all of them in ONE `hpo_resolve_terms_batch` call and
   take each row's HP id (ambiguous row: first candidate; miss: list it as not used).
   Features stated as absent go into `excluded_hpo_ids`.
2. **Candidate genes (only if given and not symbols or NCBI ids).** Translate the whole list
   in ONE `hgnc_resolve_symbols_batch` call. Transcript ids (ENST…, NM_…) are not gene ids:
   list them as unresolved. Never guess a gene.
3. **Rank: one call.** `hpo_score_genes_for_phenotypes` with all `hpo_ids=[…]`, the
   `excluded_hpo_ids` and `candidate_genes` (when given). No paging, no re-ranking with
   term subsets.
4. **Confirm only a close call: at most one call.** If `close_call` is false, the answer is
   rank 1. If it is true, make ONE `gencc_get_genes_curations` call with the
   `close_call_genes` and `limit_per_gene=5`. A gene loses only if it has no Definitive /
   Strong / Moderate curation for a disease matching the phenotype, or only Disputed /
   Refuted ones; otherwise keep score order. If sex or family history is given, a gene whose
   inheritance does not fit (e.g. X-linked recessive in a female) loses. The answer is always
   one of the `close_call_genes`; if they are still tied, give the higher-ranked one and say
   it was a close call.
5. **Stop.** Answer now. Do not re-check the winner with other sources.

## Failure handling

- A ranking call that errors: retry once with fewer candidates only if the error names the
  list size; otherwise report the gap.
- An empty ranking means no annotated disease matched these terms, not that no gene explains
  the case. A gene in `unranked_candidate_genes` is not evidence against that gene.

## Output

If the request specifies an answer format, answer in exactly that format; otherwise:

- **Answer:** gene symbol
- **Deciding evidence:** score and best-matching disease from the ranking; for a close call,
  the curation (classification, disease id) that decided it
- **Runner-up(s):** gene and why it ranked lower
- **Not found / not used:** `ignored_hpo_ids`, `replaced_hpo_ids`, unranked candidates, failed calls

## Tool calls

<!-- tool-calls:start -->
- `gencc_get_genes_curations`(genes, limit_per_gene) — via call_tool
- `hgnc_resolve_symbols_batch`(queries) — direct
- `hpo_resolve_terms_batch`(queries) — via call_tool
- `hpo_score_genes_for_phenotypes`(hpo_ids; optional: excluded_hpo_ids, candidate_genes, limit) — direct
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
