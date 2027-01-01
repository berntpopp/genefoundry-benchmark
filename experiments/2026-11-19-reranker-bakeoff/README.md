# 2026-11-19 reranker bake-off

**Status:** final for the models listed; open Jev-style models (OneJev, Laya) not tested.
**Subject:** alternatives to the hosted Jev reranker in the router's tool search. Not a
benchmark protocol.

## Question

Can a local or differently hosted model replace Jev 1.13 for ranking the keyword
shortlist and for rejecting out-of-scope requests?

## Design

- Same inputs as the [search and reranker profile](../2026-11-19-search-rerank-profile/README.md):
  the saved keyword shortlists (up to 20 candidates) for the router's 219 held-out tasks
  (24 out of scope) and 858 agent-written queries; candidate text is the tool name plus
  the first 300 characters of its description, as sent to Jev by router v0.12.5.
- `bake.py`: local cross-encoders, scored on GPU, timed on CPU with 4 threads.
- `hosted.py rerank`: OpenRouter `/rerank` models.
- `hosted.py choice`: a chat model sees all candidates once and answers with one tool
  number or 0 for none (temperature 0, one run).
- `evalbake.py`: top-1 and top-5 hit rate, AUC of the top score between in-scope and
  out-of-scope tasks, and the share of in-scope tasks and agent queries lost at the
  threshold that rejects 100% or 90% of out-of-scope tasks.

## Results

Scoring models (threshold chosen per model):

| Model | Top-1 | Top-5 | AUC | In-scope lost at 100% out-of-scope rejection | Time per search |
|---|---|---|---|---|---|
| Jev 1.13 (reference) | 0.851 | 0.964 | 0.999 | 0.5% | ~250 ms API |
| Voyage rerank-2.5 | 0.769 | 0.928 | 0.916 | 65% | 256 ms API |
| Voyage rerank-3-lite | 0.733 | 0.918 | 0.924 | 50% | 230 ms API |
| Cohere Rerank 5 Pro | 0.733 | 0.908 | 0.835 | 57% | 328 ms API |
| Voyage rerank-2.5-lite | 0.708 | 0.918 | 0.864 | 78% | 239 ms API |
| Cohere Rerank 5 Fast | 0.677 | 0.887 | 0.803 | 84% | 309 ms API |
| Cohere Rerank 3.5 | 0.610 | 0.887 | 0.828 | 71% | 275 ms API |
| Qwen3-Reranker-0.6B (yes/no logits) | 0.672 | 0.923 | 0.932 | 26% | 13,394 ms CPU |
| gte-reranker-modernbert-base | 0.564 | 0.862 | 0.771 | 90% | 1,771 ms CPU |
| bge-reranker-v2-m3 | 0.549 | 0.862 | 0.798 | 70% | 4,590 ms CPU |
| MiniLM-L6 (MS MARCO) | 0.523 | 0.810 | 0.813 | 69% | 191 ms CPU |
| MiniLM-L12 (MS MARCO) | 0.508 | 0.831 | 0.820 | 70% | 377 ms CPU |
| mxbai-rerank-xsmall | 0.482 | 0.795 | 0.662 | 73% | 574 ms CPU |
| bge-reranker-base | 0.462 | 0.810 | 0.740 | 82% | 1,353 ms CPU |

For reference, keyword search with expansions alone reaches about 0.72 top-1.

Single-choice judges (no threshold; Jev at its 0.3 floor shown for comparison):

| Model | Top-1 | In-scope answered "none" | Out-of-scope rejected | Agent queries answered "none" | API time |
|---|---|---|---|---|---|
| Jev 1.13 at floor 0.3 | 0.851 | 1.0% | 100% | 25.4% | ~250 ms |
| Gemma 4 26B | 0.913 | 0.0% | 100% | 8.3% | 347 ms |
| Gemini 2.5 Flash-Lite | 0.856 | 2.1% | 87.5% | 17.8% | 367 ms |
| Phi-4 | 0.810 | 2.1% | 83.3% | 14.2% | 591 ms |
| Gemma 3 4B | 0.451 | 4.1% | 33.3% | 13.4% | 819 ms |

Decision models (same API as Jev, through OpenRouter's `systemone` endpoint; router
0.12.7 candidate text with pubtator-link 7.5.2 descriptions; run with `sweep2.py` from
the profile experiment, raw scores in `results/`):

| Model | Top-1 | Top-5 | AUC | Highest out-of-scope score | At floor 0.3: out-of-scope rejected / in-scope emptied / agent queries emptied | Lowest floor rejecting all out-of-scope: agent queries emptied | Rerank time p50 / p95 |
|---|---|---|---|---|---|---|---|
| Jev 1.13 | 0.897 | 0.974 | 1.000 | 0.17 | 100% / 0.0% / 11.8% | 3.7% (floor 0.17) | 215 / 262 ms |
| Google Gemini Decision 1 | 0.923 | 0.974 | 1.000 | 0.08 | 100% / 1.0% / 5.5% | 0.6% (floor 0.08) | 362 / 594 ms |
| Microsoft-Decision-1 | 0.887 | 0.974 | 0.998 | 0.41 | 95.8% / 2.6% / 18.8% | 25.1% (floor 0.41) | 466 / 581 ms |

Re-run on router 0.12.8 (parameter choices now in the candidate text; 64 out-of-scope
tasks instead of 24; pubtator-link 7.5.2 descriptions; `results/v0128_*.jsonl`):

| Floor | Jev 1.13: out-of-scope rejected / in-scope emptied / agent queries emptied | Gemini Decision 1: same |
|---|---|---|
| 0.10 | 93.8% / 0.0% / 0.4% | 96.9% / 0.0% / 0.8% |
| 0.15 | 95.3% / 0.0% / 2.7% | 98.4% / 0.5% / 1.5% |
| 0.20 | 100% / 0.0% / 4.9% | 100% / 0.5% / 2.6% |
| 0.25 | 100% / 0.0% / 7.8% | 100% / 0.5% / 3.6% |
| 0.30 | 100% / 0.0% / 11.3% | 100% / 1.0% / 4.1% |

Top-1 hit rate: Jev 0.913, Gemini Decision 1 0.897. Rerank time p50 / p95: Jev 216 / 274
ms, Gemini 356 / 673 ms. No fallbacks.

After the description-lead rollout (router main `ecf9d7c`: all 22 backends at their
current releases, regenerated expansions; Jev 1.13; `results/d1_main_ecf9d7c_*.jsonl`):

| Pipeline | Top-1 | Top-5 | Floor 0.20: out-of-scope rejected / in-scope emptied / agent emptied / full-text emptied | Floor 0.30: same |
|---|---|---|---|---|
| Router 0.12.8 baseline | 0.913 | 0.974 | 100% / 0.0% / 4.9% / 10.0% | 100% / 0.0% / 11.3% / 21.9% |
| Main after rollout | 0.897 | 0.969 | 98.4% / 0.5% / 3.7% / 6.3% | 100% / 1.0% / 9.9% / 15.9% |

Roughly neutral: fewer emptied agent queries, three fewer top-1 hits, and one
out-of-scope query now scores 0.27. Expected tool ranked better on 3 held-out tasks and
worse on 8; the largest is a German query for variant frequency whose expected gnomAD
tool is no longer in the keyword shortlist.

## What we learned

- Relevance rerankers, local or hosted, do not do this job: all rank below or near plain
  keyword search and none can separate in-scope from out-of-scope requests.
- A mid-sized general model asked to pick one tool or none matches or beats Jev on this
  set. Gemma 4 26B is open-weight, so it can be self-hosted on a GPU.
- Nothing small enough for CPU came close.

- Qwen3-Reranker-0.6B, which answers yes or no like Jev, is the best local scorer at
  telling in-scope from out-of-scope, but takes 13 s per search on 4 CPU threads.
- With router 0.12.7's richer candidate text, Jev itself reaches 0.913 top-1 (see the
  profile experiment), level with Gemma 4 26B on the older text. The judges have not
  been rerun on the richer text.

- Among decision models, Gemini Decision 1 is slightly ahead of Jev on ranking and
  leaves a wider gap between in-scope and out-of-scope scores, at about 150 ms more per
  search through OpenRouter. Microsoft-Decision-1 is behind Jev on every measure here.
- With the richer candidate text, Jev's out-of-scope scores top out at 0.17, so its floor
  could drop from 0.3 towards 0.2 and empty about 4% of agent queries instead of 12%.
  This rests on 24 out-of-scope tasks.

- With 64 out-of-scope tasks both models need a floor of 0.20 to reject all of them; the
  earlier "about 0.1" for Gemini Decision 1 came from too few negatives and was wrong.
  At 0.20 Jev empties 4.9% of agent queries and Gemini 2.6%; Jev is ahead on top-1 in
  this run, so the earlier top-1 edge for Gemini was noise.

## Limits

- The decision models were not known to me when the first comparison was run; they were added after the owner pointed them out. OpenAI's Decisions API is not tested (no model id found on OpenRouter).
- Only 24 out-of-scope tasks, so rejection rates move in steps of about 4 points.
- Single-choice judges return one tool, not a ranked list; the router serves five.
- Agent queries have no gold label: "answered none" may be a correct refusal.
- One prompt, one run, not tuned; hosted latency measured from one workstation.
