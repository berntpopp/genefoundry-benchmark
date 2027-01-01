# 2026-11-20 final panel (fixed fleet)

**Status:** running
**Protocol:** v3 with a 16,384-token output budget for every arm (`GFBENCH_MAX_TOKENS`) · **Harness commit (minimum valid):** the commit that adds `scripts/run_final_panel.sh` · **Gateway:** router 0.13.12 with the nine backends deployed 2026-11-20 06:56-06:58 UTC

## Question

On the fixed fleet, how much does GeneFoundry raise accuracy over no tools, and how does it
compare with two other tool servers, on development items and then once on held-out items?

## Design (written before any GeneFoundry result on the fixed fleet)

- **Fleet state:** frozen from the router 0.13.12 deploy. No backend or router change until
  the held-out run is finished. GeneFoundry-arm samples must complete after that deploy.
- **Arms:** closed book, GeneFoundry (default pins, standard schema), MARRVEL-MCP (`81a3eba`),
  ToolUniverse (pip, compact mode). Closed-book and competitor arms do not touch our fleet and
  were started before the router deploy; that is allowed by design.
- **Suites:** MARRVEL (21 dev items; no held-out half, every trace was read during debugging),
  GeneHop items 51-100 (27 dev / 23 held-out), rare disease (25 / 25), GeneTuring (175 / 175,
  1 pass, no competitor arms).
- **Models:** primary: Claude Haiku 5.5 and gpt-oss 120B (hosted through OpenRouter, because the
  cluster is unreachable), 3 passes, all arms. Secondary: GPT-6 Luna (3 passes), Claude Sonnet
  5.5, Gemini 3.8 Flash, Muse Spark Open, Mistral Large 4.0 (1 pass): closed book and
  GeneFoundry only. Cluster open models follow when the cluster is reachable.
- **Primary outcomes (per model and suite):** GeneFoundry − closed book; GeneFoundry −
  each competitor. Paired per item, bootstrap 95% CI. Reported with n, unscored, share at the
  message cap, truncated share, tool-error rate.
- **Gate before held-out:** dev results on the fixed fleet must be free of infrastructure
  artefacts (unscored ≤ 5%, no rate-limit flag, router listing shows the 33 pins). Accuracy
  itself is not a gate.
- **Held-out:** run once, `SPLIT=heldout scripts/run_final_panel.sh`, same models and arms,
  after the gate. Aggregates only; no held-out trace is opened; nothing is changed or rerun
  because of a held-out number. If an infrastructure failure invalidates samples, the affected
  arm is rerun once and both runs are reported.
- **Not pre-registered:** any analysis of the close-call flag on this panel is exploratory.

## How to run

`scripts/run_final_panel.sh MODEL EPOCHS [ARMS...]`, `SPLIT=dev` (default) or `heldout`.

## Runs

Logs: `logs/2026-11-20-final-dev/`, `logs/2026-11-20-final-heldout/`.

## Results

### Development items, fixed fleet (primary models, 3 passes)

| Model | Suite | Closed book | GeneFoundry | MARRVEL-MCP | ToolUniverse | GF − closed (95% CI) | GF − MARRVEL-MCP | GF − ToolUniverse |
|---|---|---|---|---|---|---|---|---|
| Haiku 5.5 | MARRVEL (21) | .48 | .95 | 1.00 | .97 | +.48 (.29 to .67) | −.05 (−.14 to .00) | −.02 (−.13 to +.06) |
| Haiku 5.5 | GeneHop (27) | .41 | .85 | .67 | .71 | +.43 (.26 to .61) | +.17 (.06 to .29) | +.14 (.06 to .23) |
| Haiku 5.5 | Rare (25) | .20 | .80 | .61 | .44 | +.60 (.41 to .77) | +.19 (.07 to .32) | +.36 (.21 to .52) |
| Haiku 5.5 | GeneTuring (175) | .26 | .95 | – | – | +.69 (.62 to .75) | – | – |
| gpt-oss 120B | MARRVEL (21) | .54 | .87 | .95 | .90 | +.33 (.14 to .54) | −.08 (−.19 to .00) | −.03 (−.21 to +.13) |
| gpt-oss 120B | GeneHop (27) | .40 | .87 | .57 | .54 | +.48 (.30 to .65) | +.30 (.20 to .40) | +.33 (.19 to .48) |
| gpt-oss 120B | Rare (25) | .11 | .75 | .07 | .19 | +.64 (.48 to .79) | +.68 (.53 to .81) | +.56 (.41 to .71) |
| gpt-oss 120B | GeneTuring (175) | .27 | .91 | – | – | +.63 (.55 to .71) | – | – |
| GPT-6 Luna | MARRVEL (21) | .56 | .95 | – | – | +.40 (.19 to .62) | – | – |
| GPT-6 Luna | GeneHop (27) | .62 | .85 | – | – | +.23 (.06 to .41) | – | – |
| GPT-6 Luna | Rare (25) | .43 | .87 | – | – | +.44 (.28 to .60) | – | – |
| GPT-6 Luna | GeneTuring (175) | .31 | .96 | – | – | +.65 (.57 to .72) | – | – |

GeneFoundry arms: 0 unscored, 0 truncated, at most 1% at the message cap. All arms at the
16,384-token budget. Haiku closed book on the rare suite is .20 here (3 passes) against .32 in
the earlier 1-pass run. Correction: the Haiku rare ToolUniverse cell first read .54 (+.26);
the complete arm gives .44 (+.36). Competitor arms at the message cap on the rare suite,
gpt-oss 120B: MARRVEL-MCP 85%, ToolUniverse 33%.

### Development items, fixed fleet (secondary hosted models, 1 pass)

Closed book → GeneFoundry, with the paired difference and its 95% CI.

| Model | MARRVEL (21) | GeneHop (27) | Rare (25) | GeneTuring (175) |
|---|---|---|---|---|
| Sonnet 5.5 | .57 → 1.00, +.43 (.24 to .62) | .72 → .85, +.13 (−.04 to .30) | .72 → .80, +.08 (−.12 to .28) | .16 → .96, +.79 (.73 to .85) |
| Gemini 3.8 Flash | .62 → 1.00, +.38 (.19 to .57) | .69 → **.56**, −.13 (−.33 to .09) | .44 → .80, +.36 (.16 to .56) | .41 → .87, +.47 (.37 to .56) |
| Muse Spark Open | .48 → .95, +.48 (.29 to .67) | .69 → .78, +.09 (−.09 to .30) | .28 → .76, +.48 (.28 to .68) | .40 → .93, +.53 (.45 to .61) |
| Mistral Large | .43 → .95, +.52 (.33 to .71) | .50 → .78, +.28 (.13 to .43) | .04 → .44, +.40 (.20 to .60) | .32 → .91, +.59 (.50 to .68) |

0 unscored in every arm. Data-quality notes, GeneFoundry arm unless stated:

| Model | At the message cap | Other |
|---|---|---|
| Sonnet 5.5 | GeneHop 7% | – |
| Gemini 3.8 Flash | GeneHop 48%, rare 16%, GeneTuring 13% | – |
| Muse Spark Open | GeneHop 15%, rare 20%, GeneTuring 6% | rare closed book 56% truncated at 16k: baseline understated |
| Mistral Large | rare 56%, GeneHop 11%, GeneTuring 9%, MARRVEL 5% | rare closed book 96% blank (52% truncated): baseline invalid, read the rare difference as an upper bound |

Gemini on GeneHop: 13 of 27 questions reach the 40-message cap without an answer (no
repeated calls, 10 errors in about 370 calls; it keeps cross-checking across disease
resources). Every question it answered stayed under the cap. With one pass and 21-27 items
the three GeneHop and rare intervals that include zero cannot separate "no gain" from "small
gain".

### Development items, fixed fleet (open-weight models on the cluster and the local GPU, 3 passes)

GeneFoundry arm; 0 unscored and 0 truncated everywhere. "Limit" is the share of samples at
the 40-message cap or the 300-second working limit. The working limit depends on GPU speed,
so do not rank models across different GPUs. Rows are added as runs finish.

| Model (where) | MARRVEL | GeneHop | GeneTuring | Rare | Limit (M / GH / GT / rare) | Rare before the fixes |
|---|---|---|---|---|---|---|
| gpt-oss 120B (cluster, H200) | .86 | .86 | .90 | .77 | 0 / 4 / 1 / 0% | .20 (hosted) |
| Gemma 4 31B (cluster, L40) | 1.00 | .83 | .86 | .69 | 5 / 2 / 7 / 17% | .00 to .01 |
| Gemma 4 26B (cluster, V100) | .97 | .75 | .88 | .75 | 3 / 22 / 11 / 23% | .00 to .01 |
| Gemma 4 12B (cluster, V100) | .94 | .69 | .89 | .45 | 8 / 23 / 11 / 58% | not looked up |
| Qwen 3.5 122B (cluster, H200) | .86 | .76 | .84 | .77 | 0 / 20 / 5 / 4% | no complete run |
| Gemma 4 31B (local RTX 5090, 64k context) | 1.00 | .81 | not run | .67 | 0 / 7 / – / 12% | .00 to .01 |
| Nemotron 120B (cluster, H200) ‡ | .87 | .70 | rerun pending | .84 (new fleet) | 8 / 21 / – / 5% | not looked up |
| Gemma 4 31B Q8 (cluster, L40) ‡ | .95 | .80 | rerun pending | .76 (new fleet) | 5 / 12 / – / 29% | not looked up |

‡ These two runs crossed the fleet change of 2026-11-20 21:12 to 21:46 UTC: MARRVEL and GeneHop
ran on the fixed fleet, rare on router 0.13.14, and GeneTuring straddled the change (only 47 and
59 of 175 items on the fixed fleet: .81 and .83), so its tool arm is being rerun.

- Paired differences against closed book. gpt-oss 120B now rests on untruncated closed-book
  baselines for all four suites (rare rerun at the 16k budget on 2026-11-21: .093, 0%
  truncated; it was .067 at 4,096 with 21% truncated): MARRVEL +.35, GeneHop +.50, GeneTuring
  +.63, rare +.68 [+.52, +.83], every interval excluding zero. Gemma 31B is still provisional
  (closed book at 4,096 tokens, 11 to 71% truncated): +.52 / +.71 / +.66 / +.68; recompute
  after its 16k rerun.
- The cluster and hosted runs of gpt-oss 120B agree (.86/.86/.90/.77 against .87/.87/.91/.75),
  and the cluster and local runs of Gemma 31B agree.
- VEP HTTP 403 on GeneTuring: Gemma 31B 6 of 175 samples, Qwen 11 of 175, Gemma 26B 5 of 175.
- Gemma 26B on a V100: 19% of rare and 11% of GeneHop samples end at the 300-second working
  limit, so its scores there are capped by GPU speed. Closed-book baselines at 4,096 tokens
  are 52 to 100% truncated; no difference is reported until the 16k rerun.
- Gemma 12B on a V100: 47% of rare and 21% of GeneHop samples end at the 300-second working
  limit, so .45 on rare is a lower bound set by GPU speed, not a tool result. Closed-book
  baselines at 4,096 tokens are 47 to 100% truncated; no difference is reported until the
  16k rerun. VEP HTTP 403 in 3 of 175 GeneTuring samples.
- Nemotron 120B has a closed-book arm at the 16k budget from the same run: MARRVEL .43, GeneHop
  .34, GeneTuring .27 (2% truncated). Paired GeneFoundry minus closed book: MARRVEL +.44
  [+.21, +.68], GeneHop +.36 [+.14, +.57], GeneTuring fixed-fleet part +.48 [+.30, +.66] (47
  items). Its rare closed-book arm is not usable: 72% of samples end at the 300-second working
  limit (.04), so no rare difference is reported. Tool-call failure share 14 to 29%, the
  highest in this table.
- Gemma 31B Q8: no closed-book baseline at 16k yet. Rare hits the working limit in 29% of
  samples on the L40.
- Qwen: no usable closed-book baseline yet (4,096-token runs truncated in 33 to 93% of
  samples, none for rare). Weak categories on GeneTuring: gene-disease association .56 (267k
  tokens per sample, the disease-lookup loop also seen in the GeneHop cap share) and SNP
  location .72.

### All four arms on one open-weight model (Gemma 4 31B, local RTX 5090, development, 3 passes)

Every tool arm ended before the fleet change of 2026-11-20 21:12 UTC. 0 unscored.

| Suite (items) | Closed book | GeneFoundry | MARRVEL-MCP | ToolUniverse | GF − MARRVEL-MCP (95% CI) | GF − ToolUniverse (95% CI) |
|---|---|---|---|---|---|---|
| MARRVEL (21) | .51 | 1.00 | 1.00 | 1.00 | .00 | .00 |
| GeneHop (27) | .10 | .81 | .44 | .67 | +.37 (+.24 to +.48) | +.14 (+.04 to +.25) |
| Rare (25) | .15 | .67 | .07 | .13 | +.60 (+.43 to +.77) | +.53 (+.37 to +.69) |

- Share at the message cap or working limit (GeneFoundry / MARRVEL-MCP / ToolUniverse):
  GeneHop 7 / 9 / 23%, rare 12 / 85 / 64%. On rare the two other servers mostly do not reach
  an answer in 40 messages; neither beats closed book there (−.08 and −.01, intervals include 0).
- Closed book is truncated in 13 to 19% of samples (thinking exhausts the output budget), so
  the tool-versus-closed differences are upper bounds; the between-server differences are not affected.
- MARRVEL is at ceiling for all three servers with this model and cannot separate them.
- Mean total tokens per sample, rare: GeneFoundry 221k, MARRVEL-MCP 86k, ToolUniverse 296k.
- GeneTuring not run locally (time).

### Fleet change check and skill tests (router 0.13.14, development items, 2026-11-21)

The fleet changed on 2026-11-20 21:12 to 21:46 UTC (see logbook). Everything below ran
after that on router 0.13.14 and is paired with a no-skill GeneFoundry arm on the same fleet.
A skill is a text put in front of the unchanged task system prompt (`GFBENCH_SKILL_FILE`);
the exact texts are in `skills/`, named by their sha256 prefix. Results: `results/dev-fleetb_*`.

Fleet check, Gemma 4 31B local, GeneFoundry arm, old to new fleet: MARRVEL 1.00 to 1.00,
GeneHop .81 to .83 (3 passes each). The deploy did not move scores.

| Suite, model | Arm | Passes | Accuracy | Calls | Failed calls | Tokens | At a limit |
|---|---|---|---|---|---|---|---|
| Rare, Gemma 31B | no skill | 3 | .667 | 8.2 | 5% | 272k | 20% |
| | phenotype skill 35ad8979 | 3 | .800 | 3.4 | 3% | 115k | 4% |
| | phenotype skill 0bac2ea8 (kept) | 3 | .827 | 3.7 | 3% | 119k | 5% |
| Rare, gpt-oss 120B | no skill | 1 | .80 | 4.8 | 17% | 93k | 0% |
| | phenotype skill f2dcdec0 | 1 | .80 | 3.6 | 1% | 80k | 0% |
| GeneHop, Gemma 31B | no skill | 3 | .827 | 8.5 | 7% | 172k | 6% |
| | identifier skill v1 c29b8517 | 1 | .852 | 9.4 | 19% | 211k | 11% |
| | identifier skill v3 c773e72e | 3 | .846 | 7.4 | 5% | 176k | 7% |
| GeneHop, gpt-oss 120B | no skill | 1 | .815 | 5.3 | 7% | 88k | 0% |
| | identifier skill v3 | 1 | .796 | 3.9 | 9% | 75k | 4% |

- Phenotype skill, Gemma 31B, paired over 25 cases, 3 passes per arm: 35ad8979 +.133, 95% CI
  [+.013, +.267]; the kept version 0bac2ea8 +.160 [+.053, +.280], 4 cases gained and none lost.
  The cases that improve share one pattern (13 to 19 calls and the message cap without the
  skill, 3 to 4 calls with it). 35ad8979 lost one case in 3 of 3 passes (the truth gene was
  among the three checked for curation, the model answered another gene); 0bac2ea8 adds a
  tie-break by phenotype fit and gets it right.
- Identifier skill v3, Gemma 31B, paired over 27 questions: +.019 [-.056, +.105]. Harmless,
  no token saving. v1 cost more because it made the model call unlisted tools by name
  ("Tool not found", 1.26 per case against 0.25; router #354).
- New tasks (`classification_*`, `reportreview_*`; data in `data/skills/`, development part
  only). gpt-oss 120B, 1 pass. Report review, 9 synthetic reports, recall of planted errors:
  no skill .507, skill 9d9c5c6c with all references .517, at 4.5 times the tokens (178k against
  39k). These two values are rescored from the stored answers after a matcher fix (bold inside
  a quote, `f3467d0`); the logs still hold .470 and .369. Classification, 70 expert-panel
  variants with ClinVar-type tools withheld, no skill: exact tier .329, within one tier 86%.
  One of the 70 samples received ClinVar's class through VEP; without it .319.

### Report-review skill: development rounds and the held-out run (Gemma 4 31B local, 2026-11-21)

Test set: 30 synthetic lab reports with 76 planted errors and 6 controls
(`data/skills/report-review/`), 20 development and 10 held out. Score per report: recall of
planted errors by quote (a clean report scores 1 only with no Critical/Major finding).
Development arms, 1 pass each, 53 planted errors, rescored with the final key:

| Arm | Mean | Missed | Unplanted Critical/Major | Calls | vs no skill (95% CI) |
|---|---|---|---|---|---|
| no skill | .782 | 11 | 3 | 4.5 | |
| v1 4ae14c59, matched reference | .873 | 5 | 2 | 5.2 | +.092 [+.008, +.175] |
| v2 abc00666 | .873 | 5 | 2 | 4.3 | +.092 [+.033, +.167] |
| v3 d2b7b139 | .890 | 4 | 1 | 4.8 | +.108 [+.033, +.183] |
| v4 e66f9e29 | .923 | 2 | 2 | 4.8 | +.142 [+.058, +.233] |

Held-out, run once on the version named final (05aafb48 = v4 plus two one-line changes that
no development arm tested), 10 reports, 23 planted errors, 3 controls, announced in the
logbook before the first sample:

| Arm | Mean | Missed | Unplanted | Controls passed | Calls | Failed calls | Tokens | At a limit |
|---|---|---|---|---|---|---|---|---|
| no skill | .883 | 4 | 0 | 3 of 3 | 5.6 | 4% | 128k | 1 of 10 |
| final skill | .825 | 6 | 0 | 3 of 3 | 5.0 | 22% | 210k | 1 of 10 |

Paired difference, skill minus no skill: -.058, 95% CI [-.225, +.075]; one report worse, none
better. **The development gain did not transfer.** On reports the skill author never saw,
the skill neither helps nor measurably hurts recall, and it costs 64% more tokens. Versions
v2 to v4 were written against named development errors, so the development column measures
fit as much as benefit; +.09 for v1 (written before any result) is the least fitted estimate
and is itself one pass on 20 reports. No held-out transcript was opened and nothing was
changed because of this result. Three scorer faults were found and fixed during the
development rounds (bold inside a quote, one quote per error, tier parsing), each of which had
made a skill arm look worse than it was; held-out was scored after those fixes.

On gpt-oss 120B (cluster, first 9 development reports, 1 pass, rescored with the final key):
no skill .507 (11 missed, 3 unplanted, 39k tokens); v1 with all references .539, +.031
[-.107, +.170], 178k tokens; v1 with the matching reference .678, +.170 [+.074, +.281],
263k tokens; v2 with the matching reference .656, +.148 [-.037, +.407], 183k tokens. Unlike
on Gemma, loading only the matching reference matters here. Development reports only.

Limit of this test set, found by the skill author's own runs on hosted models: with working
tools strong models reach recall 1.0 on these reports with and without a skill, and one
reached .98 without any tool, so the set mostly measures reading. A harder batch whose
errors need a lookup is being built (with its own hidden part); skill claims wait for it.

### Charité cluster round (router 0.13.15, 2026-11-21 and 22, 1 pass unless stated)

Source: `docs/LOGBOOK.md`, entries of 2026-11-21 and 22; all from `gfbench.analysis`. Development items unless marked held-out. Skill arms on development items are tuned on (the skill author saw these items) and are not claims.

Open-weight models, closed book -> GeneFoundry:

| Model | MARRVEL | GeneHop | GeneTuring | Rare |
|---|---|---|---|---|
| Gemma 4 31B | .524 -> 1.000 | .093 -> .815 | .210 -> .891 | .080 -> .600 |
| Qwen 3.8 27B | .333 -> 1.000 | .185 -> .759 | .229 -> .960 | .000 -> .800 |
| Ornith 1.5 122B | .429 -> .952 | .204 -> .852 | .223 -> .966 | .000 -> .760 |
| Nemotron 3.5 Super 120B | .333 -> .952 | .352 -> .778 | .269 -> .869 | .000 -> .800 |

Limits: the rare closed-book .000 of Ornith 122B and Nemotron is a time-out (64% and 68% of cases at the limit), so their rare gain is not quotable. Nemotron GeneTuring with tools ran while every outside connection cost 5 s extra (20 of 175 cases at the 300 s limit). Ornith 35B, Nanbeige 4.3 33B, Muse Glimmer 30B, Mistral Small 3.2 24B, Granite 4.2 30B and gpt-oss 20B are incomplete.

Held-out, frozen skills, run once, totals only:

| Skill | Model | Without | With | Difference (95% CI) |
|---|---|---|---|---|
| Phenotype 0bac2ea8, rare (25 x 3) | Gemma 4 31B | .573 | .813 | +.240 (+.080 to +.400) |
| Report review 3c845092, set 2 (per-report score) | Gemma 4 31B | | | -.042 (-.142 to +.050) |
| Report review 3c845092, set 3 | Gemma 4 31B | | | +.108 (+.000 to +.208) |
| Report review 3c845092, set 2 | gpt-oss 120B | | | +.042 (-.167 to +.250) |
| Report review 3c845092, set 3 | gpt-oss 120B | | | -.179 (-.492 to +.100) |

The phenotype skill is confirmed. The report-review skill has no supported benefit.

Skill arms on development items (tuned on):

| Task | Model | No skill | Skill | Note |
|---|---|---|---|---|
| Somatic, 18bcdac8 | gpt-oss 120B | .676 | .941 | closed book .676 |
| Somatic, 18bcdac8 | Gemma 4 31B | .941 | .853 | 6 of 34 cases at the time limit |
| Literature, 08aafc18 | Gemma 4 31B | .894 | .957 | closed book .447 |
| Literature, 08aafc18 | gpt-oss 120B | .681 | .766 | closed book .468 |
| Classification, 83f1d53f and 50ddd110, all tools | both | .871 / .814 | 1.000 | under 3.5 calls: the panel class is looked up |
| Classification, ten tool groups withheld | Gemma 4 31B | .500 | .26 to .39 | every version; half of the cases end without a class |
| Lay summary, d301c361 | Gemma / gpt-oss | .942 / .881 | .975 / .947 | 16 items, near ceiling |

### BIH cluster round (router 0.13.17 to 0.14.5, 2026-11-22 and 23, development items, 1 pass unless stated)

Source: `docs/LOGBOOK.md`, entries of 2026-11-22 and 23. Accuracies from `gfbench.analysis`; paired differences marked "hand" are a bootstrap over items from a scratchpad script, because the analysis tool does not pair these arm labels.

Open-weight models, closed book -> GeneFoundry (tool arms ran while the router moved from 0.13.17 to 0.14.5):

| Model | MARRVEL | GeneHop | GeneTuring | Rare |
|---|---|---|---|---|
| Mistral Small 3.2 24B | .381 -> .381 | .167 -> .111 | .220 -> .491 | .120 -> .720 |
| gpt-oss 20B | .429 -> .810 | .278 -> .741 | .230 -> .850 | .160 -> .600 |
| Muse Glimmer 30B | .476 -> .952 | .259 -> .759 | .267 -> .891 | .000 -> .800 |
| Granite 4.2 30B | .286 -> .667 | .056 -> .704 | .151 -> .873 | .000 -> .720 |
| Ornith 1.5 35B | | | -> .924 | |
| Nanbeige 4.3 33B | .238 -> .857 | .056 -> .852 | .177 -> .920 | .080 -> .680 |

Limits: closed-book rare is a broken baseline for Muse Glimmer (76% of cases at the limit) and Granite (40% no answer), and gpt-oss 20B gives no answer in 32% of closed-book rare and GeneTuring cases, so these gains are not quotable. Mistral Small fails 54% of its GeneTuring calls; its `call_tool` errors are argument-schema rejections in the client, which the router never sees. gpt-oss 20B called unlisted tools directly in 116 of 1,067 calls; the client rejects these. Nanbeige's closed-book rare ends at the limit in 88% of cases (not quotable); its GeneTuring tool arm ran on router 0.14.9.

How a skill reaches the model: classification, 70 variants, router 0.14.5. "Loaded" = cases in which the model opened the skill. Differences are against "skills off" (Gemma) or "as is" (gpt-oss), hand bootstrap.

| Arm | Gemma 4 31B | Loaded | Difference (95% CI) | gpt-oss 120B | Loaded | Difference (95% CI) |
|---|---|---|---|---|---|---|
| Skills off / as is | .829 | | | .857 | | |
| A: pointer in tool descriptions (router 0.14.5) | .871 | 0/70 | +.043 (-.043 to +.129) | | | |
| B: server instructions in the prompt | .886 | 0/70 | +.057 (-.043 to +.171) | | | |
| L: seven listed skill tools | .943 | 0/70 | +.114 (+.029 to +.200) | .886 | 1/70 | |
| S: one skill tool, short description | .800 | 5/70 | -.029 | .929 | 8/70 | +.071 (.000 to +.157) |
| S2: one skill tool, longer description | 1.000 | 70/70 | +.171 (+.086 to +.257) | .929 | 30/70 | +.071 (-.029 to +.171) |
| S3: one skill tool, host-style description | 1.000 | 70/70 | +.171 (+.086 to +.257) | .971 | 44/70 | +.114 (+.043 to +.186) |
| H: the host's own skill tool | 1.000 | 70/70 | +.171 (+.086 to +.257) | | | |
| P1: skill text pushed into a tool result (upper bound, not a ship candidate) | 1.000 | | | .914 | | +.057 (-.043 to +.157) |

Reading: a pointer in descriptions or instructions is never followed (0 of 70). One tool named `skill` with a host-style description is opened in every case by Gemma and in 44 of 70 by gpt-oss, and brings Gemma to 1.000 with half the calls (4.1 vs 9.0) and half the tokens (106k vs 195k). The L gain with zero loads is pass-to-pass noise. S3 was selected (router 0.14.9). These are development items the skill was tuned on.

The same S3 tool on rare (25 cases x 3 passes), against skills off:

| Model | Skills off | S3 | Loaded | Difference (95% CI) |
|---|---|---|---|---|
| gpt-oss 120B | .733 | .787 | 0/75 | +.053 (-.013 to +.133) |
| Gemma 4 31B | .667 | .560 | 2/75 | -.107 (-.240 to +.013) |

Limit: on rare the skill tool is almost never opened, because a pinned tool already matches the task. On Gemma the point estimate is negative (more per-gene lookups, more cases at the message limit); the interval includes zero, so this is a risk, not a finding. One sentence added to the description of `hpo_score_genes_for_phenotypes` (S3+D) raised loading only to 7 of 75 (gpt-oss) and 4 of 75 (Gemma) and does not ship. The Gemma S3+D accuracy (.533) is invalid: that job ran on a node that generated at half speed (22.7 vs 44.3 output tokens per second), and all 25 of its limit hits are the 300 s working-time limit.

Why closed-book rare fails for reasoning models: the single generation call runs past the 300 s limit and is cut (Nanbeige 22 of 25, Muse Glimmer 19, gpt-oss 20B 8, Granite 2). Sensitivity run with a 1,200 s limit, closed book, one pass: gpt-oss 20B .040 (0 cut; .160 at 300 s), Muse Glimmer .120 (0 cut; .000 at 300 s). So the true closed-book level of these models on rare is about .04 to .12, and the gains with tools stay large (Muse Glimmer .120 -> .800 rather than .000 -> .800). Nanbeige was still cut in 20 of 25 cases at 1,200 s (.000), so its closed-book level on rare is not measurable on this hardware.

Harness limit found here: the 300 s working-time limit makes accuracy depend on node speed. Paired arms now report output tokens per second, and a difference is invalid if speeds differ by more than 20%.

Live router 0.14.9 (skill tool as released, 2026-11-23), Gemma 4 31B, same node, skills off vs live:

| Suite | Skills off | Live | Loaded | Difference (95% CI) |
|---|---|---|---|---|
| Classification (70, 1 pass) | .900 | 1.000 | 70/70 | +.100 (+.029 to +.171) |
| Rare (25 x 3) | .720 | .640 | 55/75 | -.080 (-.173 to .000) |

The stand-in rare result above (2 of 75 loaded) was confounded: on router 0.14.5 the description of `hpo_score_genes_for_phenotypes` still carried the old skill pointer, which suppressed loading. Live, the phenotype skill is loaded and costs accuracy: .709 against .758 with skills off on the same cases; the tools alone now reach .72 (the skill's held-out gain of +.240 was measured on router 0.13.15 with a baseline of .573). Two fixes were tested against the same skills-off run (25 x 3, same node): the tool without the phenotype skill .680, -.040 (-.133 to +.040), never loaded; a revised, shorter phenotype skill .640, -.080 (-.213 to +.040), loaded 57/75. Neither reached the logged bar (difference at least 0), so nothing changed and no held-out run followed. Known limit: on router 0.14.9 the phenotype skill gives Gemma no gain on development rare; a loss of .04 to .08 cannot be separated from noise with 25 cases. Other reruns on 0.14.9: gpt-oss 20B GeneTuring .850 -> .861, GeneHop with the skill tool on vs off .605 vs .630 (27 x 3, -.025, -.130 to +.074, never loaded); Mistral Small 3.2 GeneTuring .491 -> .429, because it calls `call_tool` without a tool name (261 calls) and does not recover: a model limit.

### Held-out additions of 2026-11-23 (router 0.14.9, one pass, totals only)

GeneTuring held-out (175), GeneFoundry arm rerun on the new router, next to the old numbers:

| Model | Router 0.13.12 | Router 0.14.9 | New minus old | New GF − MARRVEL-MCP | New GF − ToolUniverse |
|---|---|---|---|---|---|
| Haiku 5.5 | .903 | .914 | +.011 (-.020 to +.043) | +.068 (+.007 to +.131) | +.059 (+.007 to +.114) |
| GPT-6 Luna | .923 | .927 | +.004 (-.028 to +.034) | +.086 (+.034 to +.137) | -.020 (-.051 to +.011) |
| gpt-oss 120B | .851 | .882 | +.030 (-.010 to +.072) | +.063 (+.003 to +.126) | -.010 (-.054 to +.034) |

Opus 5.5 through a subscription client (`claude -p`, only the GeneFoundry tools; a separate condition, not pooled with any other arm):

| Held-out set | No skill | Frozen skill | Difference (95% CI) |
|---|---|---|---|
| Patient gene detection (25), phenotype skill 0bac2ea8 | .720 | .920 | +.200 (+.080 to +.360) |
| Somatic (16), somatic skill f3d19e6d | 1.000 | 1.000 | .000 |

Without the skill Opus answered 15 of 25 patient cases without calling a tool; with it, it always used the tools. Somatic is at the ceiling.

### Held-out items, frozen fleet (run once, 3 passes, aggregates only)

| Model | Suite | Closed book | GeneFoundry | MARRVEL-MCP | ToolUniverse | GF − closed (95% CI) | GF − MARRVEL-MCP | GF − ToolUniverse |
|---|---|---|---|---|---|---|---|---|
| Haiku 5.5 | GeneHop (23) | .54 | .95 | .79 | .67 | +.41 (.21 to .59) | +.16 (.04 to .29) | +.28 (.14 to .41) |
| Haiku 5.5 | Rare (25) | .05 | .87 | .45 | .51 | +.81 (.67 to .95) | +.41 (.23 to .60) | +.36 (.20 to .51) |
| Haiku 5.5 | GeneTuring (175) | .31 | .90 | – | – | +.59 (.51 to .66) | – | – |
| gpt-oss 120B | GeneHop (23) | .38 | .86 | .61 | .56 | +.48 (.32 to .65) | +.25 (.14 to .37) | +.30 (.17 to .44) |
| gpt-oss 120B | Rare (25) | .04 | .80 | .05 | .15 | +.76 (.61 to .89) | +.75 (.56 to .89) | +.65 (.47 to .81) |
| gpt-oss 120B | GeneTuring (175) | .28 | .85 | – | – | +.57 (.50 to .65) | – | – |
| GPT-6 Luna | GeneHop (23) | .59 | .92 | – | – | +.33 (.17 to .50) | – | – |
| GPT-6 Luna | Rare (25) | .16 | .85 | – | – | +.69 (.47 to .89) | – | – |
| GPT-6 Luna | GeneTuring (175) | .32 | .92 | – | – | +.60 (.52 to .67) | – | – |

GeneFoundry arms: 0 unscored, 0 truncated, at the message cap 0-3%. One unscored sample in
one competitor arm (gpt-oss 120B GeneHop MARRVEL-MCP). Competitor arms at the cap on the rare
suite, gpt-oss 120B: MARRVEL-MCP 87%, ToolUniverse 36%. No arm was rerun. MARRVEL has no
held-out items.

Share of GeneTuring GeneFoundry samples with a `rate_limited` or `upstream_unavailable` tool
error (`scripts/rate_limited_share.py`; 0-1% on all other suites):

| Model | Dev | Held-out |
|---|---|---|
| Haiku 5.5 | 9% | 15% |
| gpt-oss 120B | 14% | 18% |
| GPT-6 Luna | 9% | 6% |
| Sonnet 5.5 / Gemini 3.8 Flash / Muse Spark Open / Mistral Large | 15% / 10% / 5% / 3% | not run |

### Gate before held-out (decided 2026-11-20 08:3x UTC, before any held-out sample)

- Unscored ≤ 5%: pass (0 in every GeneFoundry arm; 2 of 63 in one competitor arm).
- Listing: pass (33 entries with both new pins, verified live and in the first sample).
- Rate-limit flag: **fails on GeneTuring only.** 5-14% of GeneTuring GeneFoundry samples carry
  a `rate_limited` tool error, all from gnomAD tools (`gnomad_resolve_variant_id` mostly);
  0-1% on the other suites. gnomad-link 9.3.1 paces itself at 20 requests/min and several
  benchmark runs share it. Accuracy does not differ between affected and clean samples
  (Haiku .94 vs .95; gpt-oss 120B .92 vs .90), so the flag does not distort the estimate.
  Decision: proceed, report the rate-limited share with every GeneTuring number. The fleet
  stays frozen; no pacing change before held-out.

### Summary across hosted models (closed 2026-11-20; no further paid API runs)

GeneFoundry accuracy by suite, seven hosted models, development items:

| Suite | Range with GeneFoundry | Range closed book | Models with a CI excluding zero |
|---|---|---|---|
| MARRVEL | .87 to 1.00 | .43 to .62 | 7 of 7 |
| GeneTuring | .87 to .96 | .16 to .41 | 7 of 7 |
| Rare | .44 to .87 | .04 to .72 | 6 of 7 (not Sonnet) |
| GeneHop | .56 to .87 | .40 to .72 | 4 of 7 (not Sonnet, Gemini, Muse Spark Open) |

- Claims that hold on held-out items (3 models, 2 with competitor arms): GeneFoundry beats
  closed book on GeneHop, rare and GeneTuring, and beats both competitors on GeneHop and rare.
- Claims on development items only: lookup parity with both competitors (MARRVEL); the
  secondary-model rows (1 pass).
- Not supported: a general GeneHop gain for models whose closed-book GeneHop accuracy is
  already about .70.
- Cost: about 60k to 190k total tokens per question with GeneFoundry against under 5k
  closed book; the models that hit the cap most use the most tokens.
- Spend: about $170 of the $200 OpenRouter limit.

### What the rare suite measures (development cases only, 2026-11-20)

`rare_annotation_overlap.py DIR` (DIR holds the public `genes_to_phenotype.txt`, `hp.obo` and
`hgnc_complete_set.txt`; no model, no fleet) compares each patient's HPO terms with the HPO
gene annotations of every candidate.

| Measure, 25 development cases | Value |
|---|---|
| Patient terms that are annotated to the gold gene, exact | mean 41%, no case at 100% |
| Same, counting ancestors of annotated terms | mean 49% |
| Gold gene ranked first by a plain overlap count | 21 of 25 (.84) |

- The cases are not a copy of the annotation table (about half of each patient's terms are
  not annotations of the gold gene), so the suite is not a pure lookup.
- A model-free overlap count already scores .84, which is the level the GeneFoundry arms
  reach (.75 to .87). The suite therefore measures whether a model reaches and applies the
  annotation data, not diagnostic reasoning beyond it. State this in the manuscript and do
  not call the suite a diagnosis benchmark.
- The check used the current HPO release, not the one the cases were built from.

### Failure triage: items that fail with GeneFoundry in at least 5 of 7 hosted models (development)

16 of 248 development items. Traces of 4 to 7 models read per item.

| Cause | Items | Which |
|---|---|---|
| Gold or question at fault | 5 | GeneTuring gene-disease-000 and GeneHop 51 (legacy OMIM gene-map entry PFKL; every curated source gives PFKM), GeneHop 85 and 83 (truncated or malformed disease title), rare 306 (two candidates curated for the same phenotype, scores .407 vs .394) |
| Tool gap | 6 | gene-location-025 and -040, protein-coding-006 (no lookup for NCBI LOC ids, legacy clone names, non-standard Ensembl ids), gene-snp-017 and -038 (no dbSNP/RefSeq gene for an rsID; GRCh38 VEP refused), GeneHop 57 (OMIM allelic-phenotype title not resolvable) |
| Annotation data limit | 2 | rare 492, 013 (gold gene has almost no overlap with the patient terms) |
| Discovery | 1 | gene-disease-044 (a four-call route exists; one model walked it) |
| Model error after a flagged close call | 2 | rare 190, 345 |
| Scorer too strict | 0 | – |

- About a third of the universal failures are benchmark defects; a ceiling of 1.00 is not
  reachable on GeneHop and GeneTuring as published.
- Contamination: one literature search returned a passage that quotes a benchmark question
  with its answer (GeneHop 51; one model's pass rests on it). A literature tool can leak
  published benchmark items; note as a limitation.

### VEP on GRCh38 was refused upstream during the whole panel

Ensembl answered the production server's GRCh38 requests with HTTP 403 (vep-link #129). In
GeneTuring GeneFoundry arms 40 to 55% of VEP calls failed this way, on development and
held-out alike (samples with at least one such error: development 6 to 35 of 175 per model,
held-out 8 to 20 of 175). Development accuracy is not lower in affected samples (.94, n=128)
than in clean ones (.92, n=1,097): models reach the answer through other tools. The numbers
stand; report the degraded backend. No arm is rerun for it.

## Deviations and superseded runs

- `gfbench.analysis` crashed on a sample without model output (Mistral Large); the truncated
  field now treats such a sample as not truncated. No earlier result changes.
- Gate: the rate-limit criterion failed on GeneTuring and was waived with the evidence above,
  recorded before the held-out run started.

## What we learned

- The development results hold on held-out items: every GeneFoundry − closed-book and every
  GeneFoundry − competitor interval on GeneHop and the rare suite excludes zero, for both
  models with competitor arms. No held-out GeneFoundry accuracy is below .80.
- GeneTuring is 4 to 6 points lower on held-out than on dev (.90/.85/.92 against .95/.91/.96)
  with a higher rate-limited share for two of three models. Not investigated (held-out traces
  are not opened); the gnomAD pacing follow-up is the place to reproduce it on dev items.
- On lookup (MARRVEL, dev only) GeneFoundry is level with or slightly below both competitors.
- Strong closed-book models gain less on the rare suite (Sonnet .72 → .80, 1 pass).
- One model (Gemini 3.8 Flash) loses accuracy on GeneHop with tools because it does not stop
  before the message cap.
