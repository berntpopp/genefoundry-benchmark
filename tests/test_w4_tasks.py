"""W4 loaders and tasks: development items load, sealed items need the sealed directory."""

import json

import pytest

from gfbench.conditions import Condition
from gfbench.datasets import load_w4_samples
from gfbench.scorers import w4_value
from gfbench.tasks.w4 import FAMILIES, build_w4_task


def test_clinvar_dev_targets_are_tiers() -> None:
    samples = load_w4_samples("clinvar", "dev")
    assert len(samples) == 40
    tiers = {
        "pathogenic",
        "likely pathogenic",
        "uncertain significance",
        "likely benign",
        "benign",
    }
    assert {s.target for s in samples} <= tiers


def test_riskcalc_dev_target_is_the_record() -> None:
    samples = load_w4_samples("riskcalc", "dev")
    assert len(samples) == 40
    record = json.loads(str(samples[0].target))
    assert {"answer", "metric", "tolerance"} <= set(record)


def test_sealed_split_needs_the_sealed_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GFBENCH_W4_SEALED_DIR", raising=False)
    with pytest.raises(ValueError, match="GFBENCH_W4_SEALED_DIR"):
        load_w4_samples("clinvar", "heldout")


def _ans(*xs: str) -> str:
    return json.dumps({"answers": list(xs)})


def test_w4_value_known_answers() -> None:
    lift = "chr12:102840493 G>A"
    assert w4_value("liftover", _ans(lift), lift) == 1.0
    assert w4_value("liftover", _ans("No unique mapping"), "no unique mapping") == 1.0
    assert w4_value("liftover", _ans("chr12:102840494 G>A"), lift) == 0.0
    hg = json.dumps(["NC_000012.12:g.102840493G>A", "NM_000277.3:c.1222C>T"])
    both = _ans("NM_000277.3:c.1222C>T", "NC_000012.12:g.102840493G>A")
    assert w4_value("hgvs", both, hg) == 1.0
    assert w4_value("hgvs", _ans("NM_000277.3:c.1222C>T"), hg) == 0.0
    pcr = json.dumps({"products": 1, "flaw": "variant_under_primer"})
    assert w4_value("pcr", _ans("flaw=variant_under_primer", "products=1"), pcr) == 1.0
    assert w4_value("pcr", _ans("products=2", "flaw=variant_under_primer"), pcr) == 0.0
    locus = {"chrom": "chr12", "start": 100, "end": 200, "strand": "-"}
    item = {"gene": "PAH", "trap": False, "expected_loci": [locus]}
    t = json.dumps(item)
    assert w4_value("blat", _ans("PAH|chr12:150-260|-"), t) == 1.0
    assert w4_value("blat", _ans("PAH|chr12:150-260|+"), t) == 0.0
    assert w4_value("blat", _ans("PAH|chr12:150-260|-", "PAH|chr1:5-9|-"), t) == 0.0
    copy = {"chrom": "chr12", "start": 900, "end": 1000, "strand": "+"}
    t2 = json.dumps({**item, "trap": True, "expected_loci": [locus, copy]})
    assert w4_value("blat", _ans("X|chr12:100-200|-", "Y|chr12:900-1000|+"), t2) == 1.0
    assert w4_value("blat", _ans("X|chr12:100-200|-"), t2) == 0.0
    assert w4_value("blat", "not json", t) == 0.0
    # submitted bare (tool arm) and JSON inside prose (closed book) score alike
    assert w4_value("pcr", "products=1, flaw=variant_under_primer", pcr) == 1.0
    assert w4_value("liftover", f"{lift}", lift) == 1.0
    fenced = (
        '```json\n{"answers": ["chr12:102840493 G>A"]}\n```\nchecked against the chain'
    )
    assert w4_value("liftover", fenced, lift) == 1.0
    assert w4_value("blat", "PAH|chr12:150-260|-", t) == 1.0
    assert w4_value("hgvs", "", hg) == 0.0


@pytest.mark.parametrize("family", ["clinvar", "riskcalc", "blat", "liftover"])
def test_closed_book_task_builds(family: str) -> None:
    task = build_w4_task(family, Condition.CLOSED_BOOK, "v3", "dev")
    assert task.metadata == {"condition": "closed_book", "suite": FAMILIES[family][0]}
