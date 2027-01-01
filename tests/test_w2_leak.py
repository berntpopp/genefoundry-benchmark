"""W2 leak filter: full-tree source matching, block list, date cut, run-time re-search (synthetic outputs)."""

import asyncio
import json
from typing import Any

import pytest
from inspect_ai.tool import ToolDef

from gfbench import conditions

SRC = {
    "pmid": "43000001",
    "pmcid": "PMC13000001",
    "doi": "10.1000/Case.1",
    "title": "A novel KCNQ2 variant in a boy with neonatal seizures: a case report",
    "block": "PMID:555;PPR:123456;DOI:10.1101/2026.01.01.000001",
}
CUT: dict[str, Any] = {
    "date_cut": "2026-07-01",
    "date_cut_namespaces": ["pubtator", "litvar", "genereviews", "clinvar"],
}


def test_pubtator_search_source_and_date_cut() -> None:
    result = {
        "results": [
            {"pmid": "43000001", "title": "x", "date": "2026-07-03"},
            {"pmid": "1", "title": "old paper", "date": "2020-01-01"},
            {"pmid": "2", "title": "new paper", "date": "2026-07-15T00:00:00Z"},
            {"pmid": "3", "title": "undated paper"},
        ]
    }
    log: list[dict[str, str]] = []
    cleaned, n = conditions.scrub(result, CUT, "pubtator", SRC, log=log)
    assert [r["pmid"] for r in cleaned["results"]] == ["1", "3"]
    assert n == 2 and sorted(e["rule"] for e in log) == ["date_cut", "source"]
    # no date cut outside the listed namespaces
    cleaned, n = conditions.scrub(result, CUT, "gnomad", SRC)
    assert [r["pmid"] for r in cleaned["results"]] == ["1", "2", "3"] and n == 1


def test_litvar_pmid_lists_lose_blocked_entries() -> None:
    result = {
        "rsid": "rs1",
        "pmids": [43000001, 123, 555],
        "pmcids": ["PMC13000001", "PMC9"],
    }
    cleaned, n = conditions.scrub(result, {}, "litvar", SRC)
    assert cleaned["pmids"] == [123] and cleaned["pmcids"] == ["PMC9"] and n == 3


def test_genereviews_passages_and_chapter_dates() -> None:
    result = {
        "chapter": {"title": "KCNQ2-related disorders", "last_update": "2026-09-10"},
        "passages": [
            {"text": "One boy was reported recently (PMID: 43000001)."},
            {"text": "A preprint (PPR123456) described the same child."},
            {"text": "Seizures start in the first week of life."},
        ],
    }
    cleaned, n = conditions.scrub(result, CUT, "genereviews", SRC)
    assert cleaned["chapter"] is None
    assert cleaned["passages"] == [
        {"text": "Seizures start in the first week of life."}
    ]
    assert n == 3


def test_clinvar_submissions_citations_and_dates() -> None:
    result = {
        "variant": {
            "submissions": [
                {
                    "submitter": "A",
                    "date_last_evaluated": "2026-08-01",
                    "citations": ["PMID:99"],
                },
                {
                    "submitter": "B",
                    "date_last_evaluated": "2024-01-01",
                    "citations": ["PMID:43000001", "PMID:98"],
                },
            ]
        }
    }
    cleaned, _ = conditions.scrub(result, CUT, "clinvar", SRC)
    subs = cleaned["variant"]["submissions"]
    assert [s["submitter"] for s in subs] == ["B"] and subs[0]["citations"] == [
        "PMID:98"
    ]


def test_id_forms_and_no_cross_kind_match() -> None:
    records = [
        {"DOI": "HTTPS://DOI.ORG/10.1000/case.1"},
        {"pmcid": "13000001"},
        {"articleIds": "pmid:43000001"},
        {"ppr_id": "PPR123456"},
        {"doi": "doi:10.1101/2026.01.01.000001"},
        {"pmid": "555"},
    ]
    assert all(conditions.source_matches(r, SRC) for r in records)
    # a PMID equal to the PMCID number is a different paper; bare numbers elsewhere are not ids
    assert not conditions.source_matches({"pmid": "13000001"}, SRC)
    cleaned, n = conditions.scrub(
        {"positions": [43000001], "note": "chr1:43000001"}, {}, "ucsc", SRC
    )
    assert cleaned == {"positions": [43000001], "note": "chr1:43000001"} and n == 0


def test_record_dates() -> None:
    assert conditions.record_date({"pubdate": "2026 Jul 3"}) == "2026-07-03"
    assert conditions.record_date({"published": "2026/06/30"}) == "2026-06-30"
    assert (
        conditions.record_date({"year": 2026}) == "2026-12-31"
    )  # year only: latest possible day
    assert (
        conditions.record_date({"year": "2025", "created": "2026-02"}) == "2026-02-31"
    )
    assert conditions.record_date({"title": "x"}) == ""
    # PubTator shape: the exact date wins over the bare year
    pt = {"pub_year": 2026, "pub_date": "2026 Apr 29", "date": "2026-04-29T00:00:00Z"}
    assert conditions.record_date(pt) == "2026-04-29"


def test_envelope_dates_do_not_drop_the_whole_result() -> None:
    """Real PubTator search shape: the envelope's corpus_snapshot_date is not a record date."""
    result = {
        "query": "x",
        "corpus_snapshot_date": "2026-11-26",
        "results": [
            {"pmid": "1", "pub_year": 2026, "pub_date": "2026 Apr 29"},
            {"pmid": "2", "pub_year": 2026, "pub_date": "2026 Aug 2"},
        ],
    }
    out, n = conditions._scrub_text(json.dumps(result), CUT, "pubtator", {}, (), False)
    assert n == 1 and [r["pmid"] for r in json.loads(out)["results"]] == ["1"]
    assert (
        conditions.record_date({"year": 2025})
        < CUT["date_cut"]
        <= conditions.record_date({"year": 2026})
    )


def test_research_block_by_authors_and_variant() -> None:
    calls: list[tuple[str, dict[str, Any]]] = []

    def fake(url: str, params: dict[str, Any]) -> Any:
        calls.append((url, params))
        if "esearch.fcgi" in url and "[1au]" in params["term"]:
            return {"esearchresult": {"idlist": ["43000001", "700"]}}
        if "esearch.fcgi" in url:  # every paper by either author
            return {"esearchresult": {"idlist": ["800", "900"]}}
        if "autocomplete" in url:
            return [{"rsid": "rs42", "name": "p.R213W"}]
        return {"pmids": [800, 801]}

    meta = {
        "source_pmid": "43000001",
        "source_first_author": "Doe J",
        "source_last_author": "Roe K",
        "source_gene": "KCNQ2",
        "source_variant_hgvs": "p.R213W",
    }
    assert conditions.research_block(meta, fake) == {"PMID:700", "PMID:800"}
    assert (
        '"Doe J"[1au]' in calls[0][1]["term"]
        and '"Roe K"[lastau]' in calls[0][1]["term"]
    )


class _Store(dict):
    def set(self, k: str, v: Any) -> None:
        self[k] = v


def test_filter_result_logs_and_uses_block_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = _Store()
    monkeypatch.setattr(conditions, "_case_source", lambda: SRC)
    monkeypatch.setattr(conditions, "store", lambda: state)
    text = json.dumps(
        {
            "results": [
                {"pmid": "555", "title": "same patient, earlier"},
                {"pmid": "9", "title": "other"},
            ]
        }
    )
    out = conditions._filter_result(text, "pubtator_search_literature", (), CUT)
    assert json.loads(out) == {"results": [{"pmid": "9", "title": "other"}]}
    assert state["gfbench_dropped_records"] == 1
    assert state["gfbench_dropped_log"][0]["tool"] == "pubtator_search_literature"
    late = conditions._filter_result(
        json.dumps({"pmid": "9", "date": "2026-10-01"}), "litvar_get", (), CUT
    )
    assert late.startswith("[record removed")
    assert conditions._filter_result("See PPR123456.", "pubtator_x", (), {}).startswith(
        "[record removed"
    )


def test_w2_keeps_clinvar_classes_when_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    async def call_tool(name: str, arguments: dict[str, Any]) -> str:
        """Call a tool.

        Args:
           name: tool name
           arguments: arguments
        """
        return json.dumps({"id": "rs1", "clin_sig": ["pathogenic"]})

    tool = ToolDef(call_tool, name="call_tool").as_tool()
    monkeypatch.setattr(conditions, "_case_source", lambda: SRC)
    monkeypatch.setattr(conditions, "store", lambda: _Store())
    wrapped = ToolDef(conditions._refusing(tool, (), CUT)).tool
    blanked = asyncio.run(wrapped(name="vep_annotate_variant", arguments={}))
    assert json.loads(blanked)["clin_sig"] is None  # default unchanged (E3, W3, W4)
    monkeypatch.setenv("GFBENCH_KEEP_CLINVAR_CLASSES", "1")
    # kept only in the (dated snapshot) clinvar namespace; VEP re-serves live ClinVar classes
    kept = asyncio.run(wrapped(name="clinvar_get_variant", arguments={}))
    assert json.loads(kept)["clin_sig"] == ["pathogenic"]
    still = asyncio.run(wrapped(name="vep_annotate_variant", arguments={}))
    assert json.loads(still)["clin_sig"] is None


def test_loopback_router_gets_the_filtered_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for k in (
        "GENEFOUNDRY_M2M_CLIENT_ID",
        "GENEFOUNDRY_M2M_CLIENT_SECRET",
        "GENEFOUNDRY_BENCH_TOKEN",
    ):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GENEFOUNDRY_MCP_URL", "http://127.0.0.1:18100/mcp")
    (source, *_) = conditions.build_condition(conditions.Condition.GENEFOUNDRY).tools
    assert isinstance(source, conditions._ServiceAccountToolSource) and source.local


def test_comparator_source_is_filtered(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GFBENCH_COMPETITOR_NAME", "biomcp")
    monkeypatch.setenv("GFBENCH_COMPETITOR_COMMAND", "biomcp serve")
    monkeypatch.setenv("GFBENCH_SOURCE_FILTER", "1")
    bundle = conditions.build_condition(conditions.Condition.COMPETITOR)
    assert isinstance(bundle.tools[0], conditions._FilteredCompetitorSource)
    assert bundle.metadata["leak_filtered"] == "true"
    assert conditions._date_cut(
        {"date_cut": "2026-07-01", "date_cut_namespaces": ["*"]}, "x"
    )


def test_plain_text_under_a_date_cut_is_counted_unparsed() -> None:
    log: list[dict[str, str]] = []
    spec = {"date_cut": "2026-07-01", "date_cut_namespaces": ["*"]}
    out, n = conditions._scrub_text(
        "free text answer", spec, "marrvel", {}, (), False, log
    )
    assert (out, n) == ("free text answer", 0) and [e["rule"] for e in log] == [
        "unparsed"
    ]
