"""benchmark.toml drives the README tables and the run commands."""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import benchmark  # type: ignore[import-not-found]

CONFIG = benchmark.load_config()


def _entry(kind: str, wanted: str) -> dict:
    return next(e for e in CONFIG[kind] if e["id"] == wanted)


def test_a_model_without_results_shows_as_a_dash() -> None:
    new = {"id": "provider/new", "name": "New model"}
    config = CONFIG | {"models": [*CONFIG["models"], new]}
    data = benchmark.load(config)
    text = benchmark.render(data)
    assert "| Gene facts | New model | – | – | – | – |" in text
    assert "four models answered" in text
    assert all(
        "New model" in svg
        for p, svg in benchmark.figures(config, data).items()
        if "lookup" in p.name
    )


def test_template_holds_no_typed_score() -> None:
    template = (benchmark.ROOT / "docs/README.template.md").read_text()
    assert not re.search(
        r"\d%(?!22)", template.replace('width="100%"', "").replace("95% ", "")
    )


def test_summaries_match_the_item_scores() -> None:
    checked = 0
    for model in CONFIG["models"]:
        folder = f"{CONFIG['report']['split']}_{model['id'].replace('/', '_')}"
        with (
            benchmark.ROOT / CONFIG["report"]["results"] / folder / "samples.csv"
        ).open() as fh:
            rows = [r for r in csv.DictReader(fh) if r["score"]]
        for suite, entry in benchmark.load_summary(CONFIG, folder).items():
            for arm, stats in entry["arms"].items():
                by_item = defaultdict(
                    list
                )  # mean per question first, as the analysis does
                for r in rows:
                    if (r["suite"], r["condition"]) == (suite, arm):
                        by_item[r["item"]].append(float(r["score"]))
                assert mean(map(mean, by_item.values())) == pytest.approx(
                    stats["accuracy"]
                )
                checked += 1
    assert checked


def test_run_commands_follow_the_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MARRVEL_MCP_DIR", "/opt/marrvel")
    model = _entry("models", "openai/gpt-oss-120b")
    suite = _entry("suites", "genehop_core")
    env, args = benchmark.command(
        CONFIG, model, suite, _entry("arms", "competitor_marrvel_mcp"), "dev"
    )
    assert "src/gfbench/tasks/genehop.py@genehop_competitor" in args
    assert env["GFBENCH_COMPETITOR_COMMAND"].startswith("/opt/marrvel/")
    ids = args[args.index("--sample-id") + 1].split(",")
    assert len(ids) == 27 and all(51 <= int(i) <= 100 for i in ids)
    assert len(benchmark.item_ids(suite, "heldout").split(",")) == 23
    lookup = _entry("suites", "marrvel_core")
    _, args = benchmark.command(
        CONFIG, model, lookup, _entry("arms", "genefoundry"), "dev"
    )
    assert "split=all" in args
    assert len(args[args.index("--sample-id") + 1].split(",")) == 21


def test_run_starts_nothing_without_execute(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(benchmark.subprocess, "run", lambda *a, **k: pytest.fail("ran"))
    monkeypatch.setattr(sys, "argv", ["benchmark.py", "run", "--model", "luna"])
    assert benchmark.main() == 0
    assert "Nothing was started" in capsys.readouterr().out


def test_execute_refuses_an_unset_server_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MARRVEL_MCP_DIR", raising=False)
    monkeypatch.setattr(benchmark.subprocess, "run", lambda *a, **k: pytest.fail("ran"))
    argv = ["benchmark.py", "run", "--arm", "competitor_marrvel", "--execute"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit, match="set the variable"):
        benchmark.main()


def test_wording_of_the_template_still_holds() -> None:
    """Claims made in words, not numbers; if one fails, reword docs/README.template.md."""
    data = benchmark.load(CONFIG)
    hard = {s["id"] for s in data["suites"] if s.get("hard")}
    for (_, suite), row in data["results"].items():
        assert row["paired"]["delta_ci_low"] > 0  # every model improved on every set
        if suite in hard:  # GeneFoundry leads
            arms = {k: v["accuracy"] for k, v in row["arms"].items()}
            assert max(arms, key=lambda a: arms[a]) == "genefoundry"
        else:  # level with ToolUniverse
            duel = row["genefoundry_vs_competitor_tooluniverse"]
            assert duel["delta_ci_low"] <= 0 <= duel["delta_ci_high"]
    for model in data["models"]:  # the ranking tool helps both servers
        key = model["curated_key"]
        assert data["curated"][f"ablation.rank.heldout.{key}"]["diff_lo"] > 0
        added = data["curated"][f"transplant.heldout.{key}"]
        assert added["diff_transplant_marrvel_mcp_lo"] > 0
