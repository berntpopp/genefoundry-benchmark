# Live benchmark snapshot — 2026-07-26

Snapshot taken at 2026-07-26T22:49:11+02:00. All values below come from
completed samples recorded by Inspect. No credential, bearer token, client
secret, or environment-file content is included in this document.

## Protocol

- Evaluated models: `ollama/gemma4:31b` and
  `openrouter/anthropic/claude-haiku-4.5`.
- MARRVEL grader: `openrouter/anthropic/claude-sonnet-5`.
- Conditions: closed book and canonical direct GeneFoundry MCP tools.
- Direct runs use the service-account flow, minting a short-lived token in
  memory at each sample's tool-discovery boundary.
- The GeneHop `sequence gene alias` group is excluded. The suite contains only
  the 50-question `SNP gene function` and 50-question `Disease gene location`
  groups.

## Completed MARRVEL results

| Model | Closed book | Direct GeneFoundry | Enabled minus disabled | Execution errors |
| --- | ---: | ---: | ---: | ---: |
| Gemma4 31B | 4/26 (15.4%) | 20/26 (76.9%) | +61.5 pp | 0 |
| Claude Haiku 4.5 | 7/26 (26.9%) | 17/26 (65.4%) | +38.5 pp | 0 |

The earlier Gemma direct attempt using a pre-minted static token is excluded:
that token expired mid-run and produced MCP 401 responses. The results above
are from the refreshed per-sample service-account path.

## GeneHop results

Closed-book runs are complete. Direct GeneFoundry runs were still active at the
snapshot time, so their values are interim and must not be treated as final
benchmark scores. Rubric accuracy gives one point for correct, half a point for
partial, and zero for incorrect answers.

| Model | Condition | Completed | Exact-set accuracy | Text F1 | Rubric accuracy |
| --- | --- | ---: | ---: | ---: | ---: |
| Gemma4 31B | Closed book | 100/100 | 0.0% | 0.0560 | 3.0% |
| Gemma4 31B | Direct GeneFoundry | 62/100 | 0.0% | 0.2031 | 49.2% |
| Claude Haiku 4.5 | Closed book | 100/100 | 0.0% | 0.0990 | 16.5% |
| Claude Haiku 4.5 | Direct GeneFoundry | 88/100 | 0.0% | 0.1006 | 26.1% |

The partial direct GeneHop grade distributions were:

| Model | Correct | Partial | Incorrect |
| --- | ---: | ---: | ---: |
| Gemma4 31B (62 samples) | 22 | 17 | 23 |
| Claude Haiku 4.5 (88 samples) | 16 | 14 | 58 |

Both active direct GeneHop runs had zero execution and authentication errors at
the snapshot time.

## Known MARRVEL failure pattern

Haiku's three additional MARRVEL misses versus Gemma were blank final answers
on `marrvel-011`, `marrvel-014`, and `marrvel-018`. Their traces repeatedly
called raw MCP tools until the agent turn limit, without emitting the required
JSON answer. This is a model tool-loop/termination behavior, not an MCP
authentication or transport failure. Any prompt-policy mitigation should be
evaluated as a separately versioned protocol rather than mixed into these
results.

## Inspect logs

- `logs/full-direct-gemma4/` — completed closed-book runs and excluded expired-token attempt.
- `logs/full-direct-gemma4-refresh/` — refreshed-token Gemma direct runs.
- `logs/full-direct-haiku4/` — refreshed-token Haiku runs.

