import json
from pathlib import Path

import pytest
from inspect_ai.scorer import Score

from gfbench.analysis import _outcome, paired_stats, primary_score, summarize


def test_paired_stats_delta_ci_and_mcnemar() -> None:
    closed = [0.0] * 8 + [1.0] * 2
    enabled = [1.0] * 8 + [1.0, 0.0]
    stats = paired_stats(closed, enabled)
    assert stats["delta"] == pytest.approx(0.7)
    assert stats["gained"] == 8 and stats["lost"] == 1
    # exact two-sided binomial on 9 discordant pairs, 1 in the minority: 2 * 10 / 512
    assert stats["mcnemar_p"] == pytest.approx(20 / 512)
    assert stats["delta_ci_low"] < 0.7 < stats["delta_ci_high"] <= 1.0


def test_paired_stats_rejects_unpaired_input() -> None:
    with pytest.raises(ValueError):
        paired_stats([1.0], [1.0, 0.0])


def test_summarize_averages_epochs_and_keeps_errors_unscored() -> None:
    base = {
        "suite": "s", "protocol": "v1", "model": "m", "limit": "", "error": False, "blank_answer": False,
        "tool_calls": 0, "tool_errors": 0, "gateway_rejects": 0, "tokens": 10, "seconds": 1.0, "log": "x",
    }  # fmt: skip
    rows = [
        {**base, "condition": "closed_book", "item": 1, "epoch": 1, "score": 0.0},
        {**base, "condition": "genefoundry", "item": 1, "epoch": 1, "score": 1.0},
        {**base, "condition": "genefoundry", "item": 1, "epoch": 2, "score": 0.0},
        {
            **base,
            "condition": "genefoundry",
            "item": 2,
            "epoch": 1,
            "score": None,
            "error": True,
        },
    ]
    (entry,) = summarize(rows)
    assert entry["arms"]["genefoundry"]["unscored"] == 1
    assert entry["paired"]["n_items"] == 1
    assert entry["paired"]["delta"] == pytest.approx(0.5)


def test_primary_score_prefers_the_judge_and_falls_back_to_deterministic() -> None:
    judge, exact = Score(value="C"), Score(value=1.0)
    assert (
        primary_score({"genehop_exact_set": exact, "model_graded_fact": judge}) is judge
    )
    assert primary_score({"geneturing_match": exact}) is exact
    assert primary_score({"rare_gene_match": exact}) is exact
    assert primary_score({"genehop_exact_set": exact}) is None
    assert primary_score(None) is None


def test_outcome_column_and_not_attempted_rate() -> None:
    abstained = Score(value=0.0, metadata={"outcome": "not_attempted"})
    assert _outcome(abstained, 0.0) == "not_attempted"
    assert _outcome(Score(value="C"), 1.0) == "correct"
    assert _outcome(Score(value="P"), 0.5) == "incorrect"
    assert _outcome(None, None) == ""

    base = {
        "suite": "s", "protocol": "v2", "model": "m", "condition": "genefoundry", "limit": "",
        "error": False, "blank_answer": False, "tool_calls": 0, "tool_errors": 0, "gateway_rejects": 0, "tokens": 1,
        "seconds": 1.0, "log": "x", "epoch": 1,
    }  # fmt: skip
    rows = [
        {**base, "item": 1, "score": 0.0, "outcome": "not_attempted"},
        {**base, "item": 2, "score": 1.0, "outcome": "correct"},
    ]
    (entry,) = summarize(rows)
    assert entry["arms"]["genefoundry"]["not_attempted_rate"] == pytest.approx(0.5)


def test_item_split_follows_the_dataset_split_not_the_run_selection() -> None:
    from gfbench.analysis import item_split
    from gfbench.datasets import load_genehop_samples

    heldout = {str(s.id) for s in load_genehop_samples("heldout")}
    assert item_split("genehop_core", 51) == "dev"  # hand-traced, forced to dev
    assert {i for i in range(1, 101) if item_split("genehop_core", i) == "heldout"} == {
        int(i) for i in heldout
    }
    assert item_split("marrvel_core", "marrvel-009") == "dev"


def test_report_review_splits() -> None:
    from gfbench.analysis import item_split
    from gfbench.datasets import load_reportreview_samples

    dev, hard = (load_reportreview_samples(s) for s in ("dev", "dev-hard"))
    assert (len(dev), len(hard)) == (20, 12)
    # six-column key rows (the last column is tool-only / read-only) load like the others
    assert "E201" in json.loads(str(hard[0].target))
    assert all(item_split("reportreview_core", s.id) == "dev" for s in dev + hard)
    # the 28 held-out reports are withheld, but their names still label a run as held out
    names = json.loads(
        (Path(__file__).parents[1] / "data/skills/report-review/split.json").read_text()
    )
    held = names["heldout"] + names["heldout2"] + names["heldout3"]
    assert len(held) == 28
    assert all(item_split("reportreview_core", n) == "heldout" for n in held)


def test_holm_step_down() -> None:
    from gfbench.analysis import holm

    assert holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
