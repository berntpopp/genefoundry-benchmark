# Failure attribution — smoke panel and hand-traced items, 2026-11-18

Every failed live-arm sample that was traced by hand, attributed to the **dataset**
(gold or question), the **model**, the **tools** (GeneFoundry backend or gateway), or
**infrastructure**. First-pass classes come from `python -m gfbench.triage`; the
attribution below was decided from the trace and reproduced with direct tool calls.

Runs: protocol v2, local RTX 5090 (Gemma 4 12B/31B, gpt-oss 20B) and OpenRouter
(Claude Opus 5.5, GPT-6.2 Sol, Gemini 4 Carbon). Ensembl REST was down all evening, so
VEP-backed items were not run. MARRVEL core (26 items) is treated as fully **dev**:
all of it has now been inspected.

| Item | Question (short) | Models failing | Primary cause | Evidence | Upstream |
|---|---|---|---|---|---|
| marrvel-020 | Aliases of NUTM2G | all six | **Dataset**: gold is NCBI Gene's alias list ("NUTMG, FAM22G"); HGNC has only previous symbol FAM22G. Tools faithful to HGNC. Secondary: coverage gap | HGNC and NCBI queried directly | hgnc-link #125, PR #126 |
| marrvel-015 | MAP3K1–HRAS in STRING? | gpt-oss 20B (wrong "no"); Gemma 31B (loop, 2 of 3 runs) | **Tools** usability: partner list capped at 10 read as absence; pair tool exists but descriptions are raw docstrings. Gemma 31B: **model** loop after the pair was already returned | pair tool returns score 0.945 | stringdb-link #121 |
| marrvel-009 | HPO terms for "hemolytic anemia" | Gemma 12B, Gemma 31B, gpt-oss 20B | **Dataset + tools**: gold is three hits of MARRVEL's own search; fleet's pinned resolver returns one term with no pointer to search | resolver returns HP:0001878 only | hpo-link #118 |
| marrvel-013 | Number of tables in PMID 23248578 | Gemma 31B (answered 4), gpt-oss 20B (abstained) | **Tools** coverage: TABLE passages unavailable, contradictory reason fields; tool search returns nothing. Gemma: **model** fabrication. gpt-oss abstained correctly but is scored wrong: **scorer** has no abstention credit | passages call reproduced | pubtator-link #263, router #292 |
| genehop 52 | Loci of distal RTA genes | (traced in probes) | **Dataset**: gold from OMIM via NCBI; fleet has no OMIM. Secondary **tools**: Orphanet group disorder returns 0 genes | ORPHA:18 → 0, ORPHA:402041 → 4 genes | orphanet-link #132 |
| genehop 51 | Locus of PFK-deficiency gene | Gemma 31B (19 calls, message limit) | **Model** loop; aggravated by **tools**: no direct disease → gene path was discovered. Gemma 12B solved it in 15 calls | trace | router #292 |
| genehop 53, 76 | Loci for PHP Ic, Siddiqi syndrome | Gemma 31B (partial) | **Model/tools**: found the gene via gnomAD (chromosome only), answered "Chromosome 20" not the cytoband; HGNC `location` never discovered. Question wording ("chromosome locations") makes the partial grade debatable | trace | router #292 |
| 5 samples | — | Gemma 12B, gpt-oss 20B, Opus 5.5, GPT-6.2 | **Infrastructure**: gateway returned a JSON-RPC error on `initialize`; three immediate retries failed | timestamps in issue | router #294 |
| marrvel-012/013/014 | Figures and tables of PMID 23248578 | Haiku 5.5 (12 failed calls in 63 samples) | **Tools** bug: `max_chars=60000` (the schema maximum) returns an opaque `invalid_input`; 50000 works. Model kept the argument and varied the others | reproduced 2026-11-19 | pubtator-link #267 |
| 7 calls | — | Haiku 5.5 | **Tools** usability: model called unlisted tools by full name (`Tool … not found` client-side) after the gateway instructions and bare backend hints suggested it | trace | router #299 |
| 13–21 of 63 samples per model | — | all v3 runs before commit b3a44bb | **Benchmark harness**: tool list re-fetched every agent turn tripped the gateway rate limit; 85 s backoff charged to working time. Runs superseded and restarted | 0 rejections in 79 calls after the fix | router #294 (comment) |

## Counts (items, not samples)

| Cause | Items |
|---|---|
| Dataset (gold from a source the fleet does not hold, or tied to another tool's search) | 3 |
| Tools (usability, coverage, discovery) | 4 primary or secondary |
| Model (loop, fabrication, incomplete answer) | 4 primary or secondary |
| Infrastructure (gateway) | 5 samples |
| Scorer (no abstention credit) | 1 |

## What this means for the benchmark

- A wrong answer on these legacy suites is not evidence about GeneFoundry in roughly
  one third of traced items; the gold comes from NCBI Gene, OMIM or MARRVEL's own tools.
- Abstention must be scored separately from wrong answers.
- Tool-loop and fabrication failures are model properties and should be reported as
  such (limit rate, answer-not-in-trace rate), not folded into accuracy.
- Every tool-side finding has an upstream issue; fixes are re-measured on the held-out
  split, never on these traced items.
