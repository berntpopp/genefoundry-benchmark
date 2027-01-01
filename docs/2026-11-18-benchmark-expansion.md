# Benchmark expansion — deterministic public suites, 2026-11-18

Two suites were added to the two legacy ones. Both are scored without an LLM judge and
both load through `select_split`, so each has a fixed `dev` half and a `heldout` half
balanced within category.

**Held-out rule.** Questions, gold and traces of `heldout` items must not be read,
printed or triaged while tools, prompts or scorers can still change. Only aggregate
scores of heldout runs are reported. The loaders, scorers and this document were
written from `dev` items and from aggregate checks (counts, types, patterns) only.
`python -m gfbench.triage` must not be run on heldout logs.

## Suites

| | `geneturing_core` | `rare_core` |
|---|---|---|
| Source | GeneTuring, `data/geneturing.json` in [ncbi/GeneGPT](https://github.com/ncbi/GeneGPT) | [biomni/Eval1](https://huggingface.co/datasets/biomni/Eval1), task `patient_gene_detection` |
| Pinned revision | git `0a2a327a507be49e660597769cc53431abd6613a` | HF `51f97feb9e377fac7384faae49046bc067283c38` |
| Licence | Public domain (NCBI, US Government Work) | Apache-2.0 |
| Items total / dev / heldout | 350 / 175 / 175 | 50 / 25 / 25 |
| Categories | 7 tasks, 50 / 25 / 25 each (table below) | `patient_gene_detection` |
| Scorer | `geneturing_match` | `rare_gene_match` |
| Sample ids | `geneturing-<task-slug>-<nnn>`, position in the source task | `rare-patient-gene-detection-<nnn>`, the source `task_instance_id` |
| Tasks | `src/gfbench/tasks/geneturing.py` | `src/gfbench/tasks/rare.py` |

Hashes, retrieval dates and the parquet conversion command are in `data/PROVENANCE.md`.
Neither suite needs `GFBENCH_GRADER_MODEL`.

### `geneturing_core` categories

Scoring mirrors `evaluate.py` of GeneGPT at the pinned commit (`get_answer` and the
scoring loop). Answers are case-folded and whitespace-normalised first.

| Category | Gold | Rule | Backends exercised | Caveats |
|---|---|---|---|---|
| Gene alias | one official symbol | exact match of the single answer | hgnc | Gold is NCBI Gene's alias table of 2023; HGNC holds fewer aliases (see marrvel-020 in the failure attribution). Some aliases are ambiguous |
| Gene name conversion | one official symbol for an Ensembl gene id | exact match | hgnc, gnomad | Symbols renamed since 2023 score as wrong |
| Gene location | `chrN` | last token as a chromosome, `chr13` == `13` == `chromosome 13`; a cytoband is wrong | hgnc, gnomad | Several dev questions use retired clone-based names (`RP11-…`, `CTD-…`, `AC…`) or a non-standard id that no fleet backend resolves |
| Gene disease association | one or more symbols | fraction of gold genes named (recall); extra genes are not penalised | gencc, clingen, orphanet, mondo, hpo, panelapp | Gold comes from OMIM through NCBI; the fleet has no OMIM. Recall-only scoring rewards long lists. A few disease names are vague (dev: "Liver failure", "Superoxide dismutase") |
| Protein-coding genes | `TRUE` / `NA` | Yes/True == `TRUE`, No/False/NA == `NA` | hgnc | 6 of 25 dev questions ask about NCBI `LOC…` genes, which HGNC does not hold. 21 of 25 dev gold values are `NA`, so "No" is a strong prior |
| Gene SNP association | one symbol | exact match | gnomad (rsID resolver), vep, clinvar, litvar | Gold is dbSNP's gene annotation of 2023; the fleet has no dbSNP. Most rsIDs are rare and may be absent from gnomAD. Needs Ensembl for VEP |
| SNP location | `chrN` | as Gene location | gnomad (rsID resolver), vep | As above |

Both SNP tasks are **included**: every SNP location gold value is a chromosome string
(all 50 match `chrN`, checked in aggregate) and every dev gene–SNP gold is a single
gene symbol,
which is what gnomAD's rsID resolver and its variant annotation return. Whether the
fleet actually resolves these rsIDs is an empirical result of the run, not a reason to
drop the task; see the sanity run below.

Outcome: `correct` when the score is 1, `not_attempted` when the score is 0 and the
answer is blank, an empty list, or says the information is unavailable / unknown /
cannot be determined, otherwise `incorrect`. Partial recall (0 < score < 1) is
`incorrect` in the outcome column and keeps its fractional score.

Differences from GeneGPT's script, all in normalisation only: matching is
case-insensitive, the answer may be a JSON `answers` array instead of a `, `-joined
string, and `True`/`False` are accepted next to `Yes`/`No`.

### `rare_core`

| Category | Gold | Rule | Backends exercised | Caveats |
|---|---|---|---|---|
| patient_gene_detection | one Ensembl gene id that is among the candidates in the prompt | the set of `ENSG` ids in the answer equals the gold id | hpo (genes for phenotype, phenotypes for gene), hgnc (id to symbol), then gencc, orphanet, mgi | n = 25 per half. Three dev prompts carry a stray non-Ensembl token in the candidate list. Chance level is roughly 1 in 13 (8–22 candidates). Phenotype–gene knowledge has moved since the items were built |

Biomni's evaluator (`biomni/eval/biomni_eval1.py`) scores 1 for any overlap between
the predicted list and the gold gene. That is identical for a one-gene answer. A
longer list is scored 0 here, otherwise naming every candidate would always score.
The source prompt's trailer `Output format: {'causal_gene': [gene1]}` is replaced by
the shared `answers`-array instruction; nothing else in the prompt is changed. No
top-k scoring: the source defines none.

## Excluded, and why

| Dataset / task | Reason |
|---|---|
| GeneTuring `Human genome DNA aligment`, `Multi-species DNA aligment` | Need BLAST/BLAT; no fleet backend aligns sequences |
| Biomni-Eval1 `rare_disease_diagnosis` (30) | Gold is an OMIM number only and the scorer compares that number. The fleet has no OMIM backend, and a mapping to MONDO/Orphanet would have to be built and pinned from a Mondo release first. With 15 items per half it is not worth that yet |
| Biomni-Eval1, the other 8 tasks | Out of scope here (GWAS, LAB-Bench, CRISPR, screens) |
| RareBench (`chenxz/RareBench`, rev `6f054e04071953ef2c1779b279074245f2ab398c`; 1,122 public cases in RAMEDIS, MME, HMS, LIRICAL) | (1) The source scores top-1/3/10 on disease *names* with an LLM judge, so a deterministic id rule would be ours, not theirs. (2) Gold is a set of mixed OMIM / Orphanet / CCRD ids; 190 cases are OMIM-only. (3) The cases are patient-level records gathered from four upstream collections and relicensed as Apache-2.0 by the RareBench authors; the upstream terms were not verified, so redistribution of a pinned copy is not clearly clean. (4) Case counts are heavily skewed per disease (up to 82 cases of one), so a fair subset needs its own sampling design. Nothing from RareBench is stored in this repository |

## Commands

Export `.env` first (`set -a; . ./.env; set +a`). Dev half, protocol v2:

```bash
uv run inspect eval \
  src/gfbench/tasks/geneturing.py@geneturing_closed_book \
  src/gfbench/tasks/geneturing.py@geneturing_genefoundry \
  --model "$GFBENCH_EVAL_MODEL" -T protocol=v2 -T split=dev \
  --max-samples 1 --max-connections 1 --log-dir logs/<run>

uv run inspect eval \
  src/gfbench/tasks/rare.py@rare_closed_book \
  src/gfbench/tasks/rare.py@rare_genefoundry \
  --model "$GFBENCH_EVAL_MODEL" -T protocol=v2 -T split=dev \
  --max-samples 1 --max-connections 1 --log-dir logs/<run>

uv run python -m gfbench.analysis logs/<run> --out experiments/2026-11-19-expansion/results/<where>_<model>
```

`samples.csv` gains an `outcome` column (`correct` / `incorrect` / `not_attempted`) and
each arm in `summary.json` a `not_attempted_rate`. For suites without a judge,
analysis and triage read the deterministic scorer (`geneturing_match`,
`rare_gene_match`); the legacy suites still read `model_graded_fact`.

## Live sanity run, dev split only (2026-11-18)

`openrouter/anthropic/claude-haiku-5.5`, protocol v2, one epoch, logs in
`logs/2026-11-18-expansion-sanity/` (not committed). Three runs: the first 3 dev
samples of each suite in both arms (`--limit 3`); one dev sample of each remaining
GeneTuring category in both arms (`--sample-id`); and a live-arm re-run of the three
samples the gateway failure below left unscored (`rerun/`, `--retry-on-error=2`).
Every score was compared by hand with the submitted answer; all agree with the rules
above. Numbers are a plumbing check, not a result.

| Suite / category | Item | Closed-book | GeneFoundry |
|---|---|---|---|
| geneturing / Gene alias | 002, 003, 004 | 0, 0, 0 (incorrect) | 1, 1, 1 |
| geneturing / Gene disease association | 000 | 0 (PFKM) | 0 (PFKM) |
| geneturing / Gene location | 000 | 0 (chr16) | 1 |
| geneturing / Gene name conversion | 000 | 0, abstained | 1 |
| geneturing / Protein-coding genes | 001 | 0, abstained | 0, abstained (re-run) |
| geneturing / Gene SNP association | 002 | 0, abstained | 1 (re-run) |
| geneturing / SNP location | 002 | 0, abstained | 1 (re-run) |
| rare / patient_gene_detection | 269, 303, 486 | 1, 0, 1 | error, 1, 1 |

Findings:

- **Both SNP tasks are reachable.** `gnomad_resolve_variant_id` returned the
  chromosome and the gene symbol for the rsID in one call each (one sample per task).
- **Infrastructure.** Three live samples died with the gateway's
  `Server returned an error response` (the class already filed as router #294); Inspect
  then stopped both live runs. They are unscored (`error=True`, empty `outcome`), not
  wrong. Use `--retry-on-error=2` for real runs, as the README does.
- **Scorer fix made from this run.** A closed-book answer "Unable to verify: no lookup
  tool is available…" was first recorded as `incorrect`; the abstention pattern now
  covers "unable to verify / confirm". The table shows the corrected outcome; the
  stored log still carries the earlier one.
- **Gold that looks unreachable or debatable (not changed):**
  - Gene disease association 000: gold `PFKL` for "Hemolytic anemia due to
    phosphofructokinase deficiency" (OMIM's gene–phenotype pairing). Both arms answered
    `PFKM`; GenCC and Mondo did not resolve the disease name at all.
  - Protein-coding genes 001: an NCBI `LOC…` gene. HGNC, gnomAD, GTEx and MGI all
    returned nothing; the model abstained, which is the right behaviour and is scored
    `not_attempted`. Gold `NA` here means "not protein-coding", so a correct abstention
    and a correct answer are textually close; only Yes/No is scored.
  - Gene alias 002 (`IMD20`): a disease-style alias; the model needed 10 calls, 7 of
    them errors or not-found, before reaching the gold symbol.
- `tool_calls` in `samples.csv` counts the v2 `submit` call, so closed-book rows show 1.
  That is existing behaviour of `gfbench.analysis`, left as is.
