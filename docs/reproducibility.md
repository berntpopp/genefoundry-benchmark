# How experiments are organised

The aim is that any number in a report can be traced to the question, the code, the raw
log and the decision that made it valid, and that a new experiment costs one folder.

## Where things live

| Path | Holds | In git |
|---|---|---|
| `experiments/README.md` | registry: every experiment and its status | yes |
| `experiments/<date>-<slug>/README.md` | the card: question, design, commands, runs, results, deviations, findings | yes |
| `experiments/<date>-<slug>/results/<where>_<model>/` | `samples.csv`, `summary.json`, `manifest.json` | yes |
| `logs/<run>/…/*.eval` | raw Inspect logs with full traces | no (size; contain held-out traces) |
| `logs/superseded-<reason>/` | invalidated raw logs, kept | no |
| `docs/protocols.md` | protocol definitions and validity boundaries | yes |
| logbook and early design notes | dated decisions, bugs and surprises | private archive, see [data availability](data-availability.md) |
| `data/` + `data/PROVENANCE.md` | pinned benchmark files with source, revision and hash | yes |
| `scripts/` | launchers; a card names the one it used | yes |

## Life of an experiment

1. **Design first.** Copy `experiments/TEMPLATE.md`, fill in question and design, add a
   registry row with status *planned*. This is a light preregistration: the metric,
   items and exclusions are fixed before any score is seen.
2. **Smoke.** A few dev items per arm. Check sample errors, blank answers, limit hits and
   gateway rejections before looking at accuracy.
3. **Run.** Logs go under `logs/<run>/<model>/`. Do not edit a launcher while it runs.
4. **Analyse.** `uv run python -m gfbench.analysis <log dir> --out
   experiments/<id>/results/<where>_<model>`. The manifest records, per log: SHA-256,
   task, model, task arguments, harness commit, package versions and status.
5. **Merge.** `uv run python scripts/summarise_experiment.py experiments/<id>` writes
   `RESULTS.md`, one row per run and suite, from the summaries.
6. **Record.** Fill the card's results and deviations; add a logbook entry for anything
   surprising. Set the registry status.
7. **Supersede, never delete.** When a run is invalid, move it, say why in the card and
   the logbook, and add a row to the validity table if a commit boundary is involved.

## Checks before believing a number

- Sample errors are 0, or explained and excluded as unscored (never scored as wrong).
- Blank-answer and limit rates are similar across arms, or the difference is the finding.
- The arms being compared share protocol, model identifier, items and epochs.
- Every log is at or above its validity boundary (`docs/protocols.md`).
- The difference is reported with its interval and the paired test, not accuracy alone.
- Dev and heldout are stated; nothing tuned on dev is claimed on dev.

## Practices this follows

- **Release the exact evaluation code and report uncertainty** (Biderman et al. 2024,
  "Lessons from the Trenches on Reproducible Evaluation of Language Models",
  arXiv:2405.14782): harness commit per log, bootstrap intervals, paired tests.
- **Record what a tool-using pipeline needs to be reproduced** (ReproEvalCard, ACL 2026
  short papers): prompts, judge configuration, randomness controls, retrieval snapshot,
  intermediate traces. Here: prompts and judge are in the log; temperature 0 and epochs;
  the gateway version file per experiment; full traces in the raw log.
- **Raw data read-only, a record of what was done, a README per directory** (Wilson et
  al. 2017, "Good enough practices in scientific computing", PLoS Comput Biol): raw logs
  are never edited; derived results are regenerated; cards and logbook.
- **Pin datasets and versions** (inspect_evals practice): `data/PROVENANCE.md`, `uv.lock`.
- **Held-out discipline:** fixed hash split, traces unread until tools freeze.

## Known gaps

- Cluster logs carry no harness commit (the cluster copy has no `.git`); it is in each
  run's `run-metadata*/` instead. Fix: have `sync.sh` write the commit to a file the job
  exports as an environment variable Inspect records.
- The gateway version is recorded once per experiment, not per run. A deploy in the
  middle of an experiment must start a new experiment.
- Raw logs exist only on this workstation and the cluster. They need an archive (for
  example a private Zenodo or institutional store) before publication.
- Upstream data (gnomAD, ClinVar, PubTator and the others) changes under the gateway; no
  snapshot exists. Reruns months apart are not expected to match exactly.
