# 2026-11-19 search and reranker profile

**Status:** final; follow-up on router 0.12.7 and pubtator-link 7.5.2 added.
**Subject:** router v0.12.5 search pipeline and catalogue snapshot (not the benchmark
protocol); Jev 1.13 through OpenRouter, `noul`, pool 20. Run with the owner's approval.

## Question

Production tool search returned an empty list for 24% of benchmark searches. Is the
reranker's 0.3 confidence floor too high, and what makes in-scope queries score low?

## Design

- Collect raw Jev scores at floor 0 for the router's 219 held-out tasks (24 out of scope)
  and for 858 distinct `search_tools` queries taken from dev-split tool-arm traces, with
  whether production returned an empty list. Every floor is then evaluated offline on
  the same scores (`rerank_sweep.py`).
- Experiment: replace only the description of `pubtator_get_publication_passages` and
  rescore the 265 full-text queries that have it in their pool (`desc_experiment.py`).

## How to run

From the router repository, with `GF_SEARCH_RERANK=systemone`, the OpenRouter System One
URL, `GF_SEARCH_RERANK_MODEL=typesafe/jev-1.13`, `GF_SEARCH_RERANK_MIN_SCORE=0` and an API
key in `GF_SEARCH_RERANK_API_KEY`:

```bash
uv run python <this dir>/rerank_sweep.py "$PWD" trace_queries.json results/sweep.jsonl
uv run python <this dir>/desc_experiment.py "$PWD" results/sweep.jsonl results/desc_out.json
```

`trace_queries.json` maps each query to `[times empty, times with hits]` in production.

## Results

Offline at 0.3 reproduces production's empty results for 98.4% of agent queries.

| Floor | Held-out hit@1 | hit@5 | In-scope emptied | Out-of-scope emptied | Agent queries emptied |
|---|---|---|---|---|---|
| 0 | 0.851 | 0.964 | 0.0% | 0% | 0.2% |
| 0.05 | 0.851 | 0.964 | 0.0% | 54% | 0.5% |
| 0.10 | 0.851 | 0.964 | 0.0% | 83% | 6.2% |
| 0.20 | 0.851 | 0.959 | 0.5% | 92% | 18.8% |
| 0.30 | 0.851 | 0.949 | 1.0% | 100% | 25.4% |
| 0.40 | 0.851 | 0.928 | 2.1% | 100% | 31.6% |

Emptied agent queries by topic (emptied / all distinct): full text, PMC, figures, tables
175 / 272; gene location 14 / 138; protein domain 10 / 40; disease–gene 7 / 246.

Description experiment, 265 full-text queries:

| | Current description | Rewritten |
|---|---|---|
| Jev score of the passages tool, median | 0.09 | 0.58 |
| Passages tool at or above 0.3 | 14% | 72% |
| Any tool served at 0.3 | 35% | 82% |

Follow-up on the released fixes (`sweep2.py`, same queries, floor 0.3, Jev 1.13):

| Pipeline | Held-out top-1 | Top-5 | In-scope emptied | Out-of-scope emptied | Agent queries emptied | Full-text queries emptied | Passages tool, median score | Rerank time p50 / p95 |
|---|---|---|---|---|---|---|---|---|
| Router 0.12.5 | 0.851 | 0.949 | 1.0% | 100% | 25.2% | 64.1% | 0.09 | not recorded |
| Router 0.12.7 (richer candidate text) | 0.913 | 0.974 | 0.0% | 100% | 15.4% | 34.8% | 0.29 | 216 / 272 ms |
| Router 0.12.7 + pubtator-link 7.5.2 descriptions | 0.897 | 0.974 | 0.0% | 100% | 11.8% | 22.6% | 0.49 | 215 / 262 ms |

No reranker fallbacks in any run. The offline catalogue snapshot stores parameter
descriptions but not enum values, so the 0.12.7 rows lack the enum part of the new
candidate text and are a lower bound. The top-1 difference between the last two rows is
three tasks.

## What we learned

- The floor is not the lever: no value keeps out-of-scope abstention and stops emptying
  real queries.
- BM25 already ranks the right tool (median rank 2). The reranker reads the tool name and
  the first 300 characters of the description; when those do not say what the tool
  returns, a correct tool is judged unable to fulfil the request.
- One description rewrite recovers most of the largest failure cluster. In the catalogue
  snapshot 105 of 285 descriptions do not say what is returned in their first 300
  characters.
- Filed: genefoundry-router #306, pubtator-link #269.

## Limits

- Measured on the v0.12.5 repository snapshot, not on the deployed 0.10.8 catalogue; the
  98.4% agreement says the difference is small for these queries.
- Agent queries have no gold tool label, so "emptied" is measured, not "wrong tool".
- The held-out set and its hit rates are the router's own.
