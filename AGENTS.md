# Rules for agents

This repository is public or about to be. A pushed commit cannot be taken back.

## Never commit, print or upload

- Credentials. Do not open or print `.env`; report a suspected secret by file, line and type,
  tell the owner at once, and have it revoked. Deleting it from the file is not enough.
- Raw logs (`logs/`, `*.eval`). They hold held-out traces. They are zstd-compressed zips that
  gitleaks and grep skip without a warning, so "no leaks found" says nothing about them.
- Held-out or sealed items, answer keys, seeds (see `docs/data-availability.md`). Mixed files count too:
  a key or `all.jsonl` that holds development and held-out rows is a held-out file.
- Patient-level text, case-report texts, licensed full texts.
- Home or cluster paths, internal hosts, accounts, private email addresses. Use relative paths
  or the variables in `docs/cluster.md`. Commit with a GitHub noreply address.

Do not weaken `.gitignore` or `tests/test_public_tree.py`, and do not use `git add -f`.

## Results

- Never edit a score, a file under `results/`, or a frozen text in `docs/prereg/`. Check with
  `cd docs/prereg && sha256sum -c frozen_texts.sha256`.
- Use development items for debugging and decisions. Held-out runs happen once on a frozen
  system, announced first, reported as totals; do not open their traces.
- Numbers come from `python -m gfbench.analysis`, never from hand or memory.
- No paid API run without the owner's explicit yes.

## README and config

`README.md` and `docs/figures/` are generated. Never edit them.

| To change | Edit |
|---|---|
| Models, question sets, tool servers, limits, versions, links | `benchmark.toml` |
| Wording, table layout | `docs/README.template.md` |
| Scores | nothing by hand: run the evaluation, then `python -m gfbench.analysis` |
| How data is loaded, figure drawing | `scripts/benchmark.py` |

- Put a new setting in `benchmark.toml`, not in the script or a second config file. No model, suite or
  other server by name in the script.
- Type no score in the template. Use a value from the data; an unknown name stops the build.
- A claim in words ("every model improved") needs a check in `tests/test_benchmark_config.py`. If new
  results break it, change the wording, not the test.
- New model: add a `[[models]]` entry and its results folder. Until results exist it shows as a dash.
- Style: result first, then the number. Short, plain sentences. No filler, no apologies, no hype.
  Show results where another server is level or ahead just as plainly.
- Preview with `uv run python scripts/benchmark.py report`. On `main` the Results workflow rebuilds and
  commits the files, so run `git pull` after a push.
- Release: raise the version in `pyproject.toml` and `CITATION.cff`, add a `CHANGELOG.md` section (it
  becomes the release notes), then tag `v<version>`. Ask the owner
  first. Workflows never call a model, load a secret or start an evaluation.

## Before a commit

    uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run mypy src tests
    uv run inspect list tasks src/gfbench/tasks
    gitleaks dir --redact=100 --max-archive-depth 4 .

Ask the owner before force pushes, history rewrites, deletions, releases or visibility changes.
New data needs an entry in `data/PROVENANCE.md` with source, revision, sha256 and licence.
