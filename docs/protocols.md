# Protocols and validity boundaries

A protocol fixes how a question is posed and how an answer ends. Results from different
protocols are never pooled. Within a protocol, a harness bug can still invalidate runs;
the second table lists the commit from which each kind of result is valid.

## Protocols

| Protocol | Since | Tool arm | Closed-book arm | Limits | Use |
|---|---|---|---|---|---|
| v1 | 2026-07 | generate loop, provider-enforced JSON answer schema | same, no tools | 10 turns, 20 messages, 120 s wall clock | historical only |
| v2 | 2026-11-18 | ReAct agent, answer through a `submit` tool | same agent with only `submit` | 40 messages, 300 s working time | superseded: models invented tools in the closed-book arm |
| v3 | 2026-11-19 | as v2 | one plain generation, no tools, prompt says none exist | as v2 | **current** |

v3 also has a `web_search` arm: one plain generation with OpenRouter's web plugin and a
prompt that says search results are provided.

Select with `-T protocol=v3`. OpenAI models through OpenRouter need
`-M strict_tools=false` while production runs router 0.10.8.

## Validity boundaries inside v3

| Result | Valid from commit | Why earlier runs are invalid |
|---|---|---|
| Tool arm | `9f91cca` | before `b3a44bb` the tool list was re-fetched every turn and the rate-limit backoff counted as working time; before `9f91cca` a rate-limited tool call errored the sample |
| Closed-book arm | `cd129c4` | the prompt told models to use tools they did not have; Gemma 4 returned blank answers |
| GeneTuring and rare-disease scores; GeneHop exact-set and F1 | `d5a330b` | fenced JSON answers were scored wrong |
| Dev/heldout selection for GeneHop | `4d06c7a` | unstable sample ids; two hand-traced items sat in heldout |

`manifest.json` next to every result lists the harness commit of each log. A log below
its boundary must not be analysed with newer logs; move it to `logs/superseded-<reason>/`.

## Changing a protocol

1. If the change alters what the model sees or when a sample ends, add a new protocol
   name. Fixing a bug so that the documented protocol is actually what runs keeps the
   name and adds a row to the boundary table.
2. Add a dated entry to the logbook (kept in the private archive, see [data availability](data-availability.md)).
3. Rerun the affected arm for every model already reported, or mark those rows
   superseded in the experiment card.
