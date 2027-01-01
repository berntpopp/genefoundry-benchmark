SYNTHETIC TEST FIXTURE SET

# Report-review fixtures (development part)

Invented genetic laboratory reports with planted errors, for grading a report-review workflow.
No real patient, laboratory or institution. Variants, coordinates and citations are real public
records; people, dates, coverage figures and clinical findings are made up.

| File | Content |
|---|---|
| `rr-NN-<type>-<gene>.md` | the 32 development reports (20 `dev`, 12 `dev-hard`) |
| `answer-key.md`, `answer-key-dev-hard.md` | planted errors of the development reports |
| `truth-dev-hard.md` | checked facts behind the `dev-hard` reports |
| `split.json` | names of every split, held-out ones included |
| `score.py` | scorer: `python score.py FINDINGS.md answer-key.md rr-04-germline-mecp2` |

The 28 held-out reports, their keys and truth tables are withheld, see
[data availability](../../../docs/data-availability.md).
