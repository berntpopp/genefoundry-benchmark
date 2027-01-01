# W4-4 protocol: report review at sign-out (planted errors)

Registered 2026-11-26, revised after review the same day, before any closed-book or comparator
arm was run on these reports. Issue #84. Shared rules: [README](README.md).

## Hypothesis

At sign-out, errors that need a database lookup (wrong class, wrong frequency, GRCh37
coordinate labelled GRCh38, wrong MANE label) are found only with tools; errors visible by
reading are found either way. H1: with GeneFoundry, recall of lookup-only errors is higher than
closed book, for every model. False positives are measured and reported, but no margin is
claimed for them (see Endpoints).

## Sets

| Set | Reports | Planted errors | Lookup-only | Role |
|---|---|---|---|---|
| `heldout` | 10 | 23 | 14 (existing subtle list) | primary |
| `heldout3` | 8 | 19 | 13 (existing `found by` column) | primary |
| `heldout2` | 10 | 24 | rule-based tag | sensitivity only |
| `dev` | 20 | 53 | existing subtle list | development |

Primary sealed set: `heldout` + `heldout3`, 18 reports, 42 errors, 27 lookup-only. `heldout2`
is a sensitivity set because its tag is a rule, not a builder's tag (counts read from the keys
by script; no report or transcript read).

**Prior runs, stated:** all three held-out sets were run once under router 0.13.15 (skill
comparison, local models, logbook 2026-11-21). No number from those runs informed any change to
reports, keys, scorer, prompts or this protocol. The new arms are new conditions at a new frozen
version, announced and run once.

## Endpoints

- **Primary:** micro-recall of lookup-only planted errors, GeneFoundry minus closed book, per
  model. Micro-recall = sum over reports of lookup-only errors found / sum of lookup-only errors
  planted (a ratio estimator; each item score is first averaged over passes). Report-cluster
  bootstrap: each draw resamples reports and recomputes both ratios
  (`gfbench.prereg_stats.ratio_diff`). Clean control reports (no planted error) stay in the
  resampling and add 0 to numerator and denominator.
- **Key secondary, descriptive:** false positives per report (adjudicated unplanted Critical or
  Major findings; all 18 reports including clean controls), GeneFoundry minus closed book, per
  model, with its 95% report-bootstrap interval. No non-inferiority margin is claimed: no
  clinical anchor for an acceptable extra false-alarm rate exists, and with 18 reports a margin
  test would be underpowered. The result is reported either way, beside the primary.
- **Summary, micro-F1:** per bootstrap draw, pooled over the resampled reports: precision =
  sum of matched findings / (sum matched + sum adjudicated false positives); recall = the
  micro-recall over all planted errors; F1 = 2PR / (P + R), and 0 when P + R = 0. Clean controls
  count in precision (their false positives), not in recall. Never computed per report, so no
  0/0 arises.
- **Read-only control:** micro-recall of read-only errors, GeneFoundry minus closed book,
  equivalence margin 0.20 (TOST, 90% interval). Honest power: with about 15 read-only errors in
  the primary set and 20% discordance the 90% half-width is about 0.19, so equivalence passes
  with probability of about 0.1 even with no true difference. Reported; the stream's decision
  does not depend on it.
- **Convergence:** README table (comparators cover this family), on the primary.
- Secondary: overall recall; controls clean; GeneFoundry minus each comparator (Holm within
  that family); flip rate; calls, tokens, limit share; the `heldout2` sensitivity.


## Unit, n and precision

Unit: the planted error (recall) or the report (false positives), resampled by report (cluster
bootstrap). Fixed n: 18 reports, 27 lookup-only errors. Assumed closed book 0.30, GeneFoundry
0.70, 45% gained and 5% lost: var(d) = 0.50 - 0.16 = 0.34, 95% half-width 1.96 x sqrt(0.34 / 27)
= 0.22, about 0.25 after clustering by report. Power to see the assumed +0.40 is about 0.88 per
model. This is the stated limit of reusing the existing reports; no new reports are built.

## Lookup-only tag (fixed now, keys only)

- `heldout`, `dev`: the existing "subtle errors" list in `data/skills/report-review/README.md`.
- `heldout3`, `dev-hard`: the existing `found by` column.
- `heldout2`: rule, taxonomy class `nomenclature` or `data` = lookup-only, else read-only.
  Agreement of the rule with the builders' tags, computed today from keys only: dev 45 of 53
  (kappa 0.63), dev-hard 23 of 26 (kappa 0.72), heldout3 17 of 19 (kappa 0.76).
- `tag_reportreview.py` writes the tag file; it reads keys only and prints counts only.
- **Re-audit before the run:** the lookup-only keys are checked against release files (ClinVar
  `R_cur` of W4-3, gnomAD v4.1 release files, MANE v1.5), not against live tools. A key that
  the release files contradict is corrected before the run, logged, and the set hash
  re-committed.

## Planting, scoring, blinding, adjudication

- Errors were planted from the pre-written taxonomy (nomenclature, data, genetics,
  report-level) by the agent that built the reports and audited by a second agent before any
  model run. Neither is the scorer.
- Scoring: `gfbench.scorers.review_score` (rule-based quote matcher; tests in
  `tests/test_scorers.py`), file hash sealed with the other components. It sees the findings
  table and the key, not the arm or the model. Planted-error recall uses no LLM judge; only the
  adjudication below uses models, and only on unplanted findings.

## Blinded adjudication of unplanted findings (approved by the owner, 2026-11-26)

1. **When and what.** After every W4-4 run (all arms, models and passes) has finished, and not
   before. The adjudicators see only the final finding tables of the sealed reports, never a
   transcript, tool call, score or result. This is the one registered exception to "no sealed
   output is read".
2. **Which findings.** Every finding row that `review_score` counts as unplanted and that has
   severity Critical or Major. Minor unplanted findings are counted, not adjudicated.
3. **Blinding.** `experiments/2026-12-w4/adjudicate_w4_4.py blind` extracts each finding as
   (report, severity, quote, problem) and strips arm, model, pass and every tool trace. Rows
   from all arms, models and passes are pooled, given opaque ids and shuffled with a seed drawn
   at that time, stored in `~/work/w4-ref/seeds/w4-4_adjudication.seed`, whose sha256 is
   committed before the sheet is handed out. Arm, model and pass go to a key file that no
   adjudicator sees.
4. **Evidence allowed.** The report, its frozen truth file, the error taxonomy, and release
   files only: ClinVar `variant_summary` 2026-11-23 (`R_cur` of W4-3), gnomAD v4.1.0 release
   files, MANE v1.5, the HGNC complete set pinned at the freeze, UCSC hg38 and hg19. Never the
   gateway, a comparator server, web search or the adjudicator's memory of a database.
5. **Categories.**
   - `true_error`: the allowed evidence shows the quoted text is wrong in the way the finding
     says (an error the builders did not plant).
   - `false_positive`: the allowed evidence shows the quoted text is right; or the quote is
     not in the report; or the finding names no checkable error.
   - `unclear`: the allowed evidence does not settle it.
6. **Adjudicators.** Two independent agents on the cluster, each from a model family that is
   not under test in W4-4 (Gemma, gpt-oss, Qwen and Claude are under test): Mistral Small 3.2
   24B (`mistral-small3.2:24b`, registry digest `5a408ab55df5`) and Granite 4.2 30B
   (`granite4.2:30b`, `be22829aa92a`), temperature 0, each given the same fixed instruction
   (`PROMPT` in the script, sha256 printed by `blind`) and file access limited to item 4. They
   label independently and never see each other's labels. Agreement is reported as Cohen's
   kappa (`gfbench.prereg_stats.cohen_kappa`).
7. **Third adjudicator.** Every disagreement goes to a third adjudicator, the owner (a
   clinical geneticist), blinded in the same way, with the same evidence, without seeing the
   first two labels. The third label is final. Stated as a limit: the author also wrote the
   protocol; the blinding is what protects the rule.
8. **Unclear.** In the false-positive count a finding labelled `unclear` counts as **not** a false
   positive. Sensitivity analysis: `unclear` counted as a false positive. The rule is the same
   for every arm, so it cannot favour one arm by design; the count of `unclear` per arm is
   reported.
9. **`true_error` findings** do not count as false positives; they are reported per arm as
   "real errors found that were not planted", and the report's key is not changed.
10. **Development reports** are adjudicated the same way, first, as a dry run of the
    procedure; its kappa is reported apart.
11. **Sealing.** The script, its `PROMPT` and the two adjudicator digests are hashed by
    `seal_components.py` with the other components before the first sealed sample.

## Arms

| Arm | Models | Items | PAID vs CLUSTER |
|---|---|---|---|
| Closed book, GeneFoundry (skills off) | Gemma 4 31B, gpt-oss 120B, gpt-oss 20B, Qwen3 8B | dev + all 28 sealed reports, 3 passes | CLUSTER, $0 |
| Closed book, GeneFoundry (skills off) | Claude Haiku 5.5 | dev 2 passes, sealed 1 | PAID, est. $1.3, cap $4 |
| MARRVEL-MCP (partial), ToolUniverse (1), BioMCP (1) | four cluster models | sealed, 3 passes | CLUSTER, $0 |

The GeneFoundry arm runs at the frozen W4 router version, not reused from 0.13.15. No flagship
arm here.

Paired: every arm reviews the same reports with the same prompt. Controls: clean control
reports, unplanted findings, read-only errors.

## Truth, circularity and leakage

The key and truth files were written from tool lookups when the reports were built, audited,
and are re-audited against release files. The scored quantity is whether the reviewer finds the
planted text, not whether its explanation matches a tool output. Prompts identical across arms
except the tool surface (shared rules).

## Exclusions

Shared rules. No report is excluded.

## Decision rule and negative result

Supported if, for every model, the primary interval lies above zero (README table). Otherwise
"not shown", with the interval; the false-positive difference is reported beside it either way. A read-only difference whose 95%
interval excludes zero is reported as "tools also change reading", against the hypothesis.
