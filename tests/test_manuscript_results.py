"""The curated numbers file for the manuscript: schema, and agreement with the analysis output."""

import json
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

EXPERIMENT = Path(__file__).parents[1] / "experiments/2026-11-20-final"
ARMS = {
    "closed_book": "closed",
    "genefoundry": "gf",
    "competitor_marrvel_mcp": "marrvel_mcp",
    "competitor_tooluniverse": "tooluniverse",
    "competitor_biomcp": "biomcp",
}
PAIRS = {
    "paired": "diff_gf_closed",
    "genefoundry_vs_competitor_marrvel_mcp": "diff_gf_marrvel_mcp",
    "genefoundry_vs_competitor_tooluniverse": "diff_gf_tooluniverse",
    "genefoundry_vs_competitor_biomcp": "diff_gf_biomcp",
}
# per-arm effort of the tool-server arms: checked where an entry carries them (Haiku so far)
OPTIONAL = ("_calls", "_tokens_k", "_limit_pct", "_failed_calls_pct")


def summary_values(row: dict[str, Any]) -> dict[str, float | int]:
    """The values an analysis-backed entry carries, from one suite row of summary.json."""
    values: dict[str, float | int] = {}
    for arm, name in ARMS.items():
        if arm in row["arms"]:
            values[name] = round(row["arms"][arm]["accuracy"], 4)
    for pair, name in PAIRS.items():
        if pair in row:
            values[name] = round(row[pair]["delta"], 4)
            values[f"{name}_lo"] = round(row[pair]["delta_ci_low"], 4)
            values[f"{name}_hi"] = round(row[pair]["delta_ci_high"], 4)
    gf = row["arms"]["genefoundry"]
    values["n"] = (
        row["paired"]["n_items"] if "paired" in row else gf["samples"] // gf["epochs"]
    )
    values["gf_limit_pct"] = round(100 * gf["limit_rate"], 1)
    values["gf_failed_calls_pct"] = round(100 * gf["tool_error_rate"], 1)
    values["gf_calls"] = round(gf["tool_calls_mean"], 1)
    values["gf_tokens_k"] = round(gf["tokens_mean"] / 1000)
    for arm, name in ARMS.items():
        if arm.startswith("competitor_") and arm in row["arms"]:
            a = row["arms"][arm]
            values[f"{name}_calls"] = round(a["tool_calls_mean"], 1)
            values[f"{name}_limit_pct"] = round(100 * a["limit_rate"], 1)
            values[f"{name}_failed_calls_pct"] = round(100 * a["tool_error_rate"], 1)
            values[f"{name}_tokens_k"] = round(a["tokens_mean"] / 1000)
    return values


def _entries() -> list[dict[str, Any]]:
    data = yaml.safe_load((EXPERIMENT / "manuscript_results.yml").read_text())
    assert data["schema"] == 1 and set(data["tool_servers"]) == {
        "marrvel_mcp",
        "tooluniverse",
        "biomcp",
    }
    entries: list[dict[str, Any]] = data["entries"]
    return entries


def test_every_entry_has_the_fields_the_manuscript_reads() -> None:
    entries = _entries()
    ids = [e["id"] for e in entries]
    assert len(ids) == len(set(ids))
    for entry in entries:
        assert {"id", "group", "split", "source", "values"} <= set(entry), entry["id"]
        assert entry["split"] in ("dev", "heldout", "none"), entry["id"]
        assert entry["values"], entry["id"]
        for name, value in entry["values"].items():
            assert isinstance(value, int | float | str), (entry["id"], name)
            if name.endswith("_lo"):
                assert value <= entry["values"][name[:-3] + "_hi"], (entry["id"], name)


def test_analysis_backed_entries_match_summary_json() -> None:
    backed = [e for e in _entries() if "summary" in e]
    assert len(backed) >= 30
    for entry in backed:
        rows = json.loads((EXPERIMENT / entry["summary"] / "summary.json").read_text())
        row = next(r for r in rows if r["suite"] == entry["summary_suite"])
        for name, value in summary_values(row).items():
            optional = name.startswith(("marrvel_mcp", "tooluniverse", "biomcp"))
            if optional and name.endswith(OPTIONAL) and name not in entry["values"]:
                continue
            assert entry["values"][name] == pytest.approx(value, abs=5e-4), (
                entry["id"],
                name,
            )
