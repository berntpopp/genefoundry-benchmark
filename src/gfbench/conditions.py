"""Evaluation conditions for GeneFoundry Bench."""

import asyncio
import json
import os
import re
import shlex
import time
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

import httpx
from inspect_ai._util.working import report_sample_waiting_time
from inspect_ai.model import ContentText
from inspect_ai.tool import (
    MCPServer,
    Skill,
    Tool,
    ToolDef,
    ToolError,
    ToolParam,
    ToolParams,
    ToolSource,
    mcp_server_http,
    mcp_server_stdio,
    skill,
)
from inspect_ai.tool._mcp.tools import (
    MCPToolSourceLocal,
)  # keeps Inspect's persistent connection
from inspect_ai.util import store

DEFAULT_MCP_URL = "https://genefoundry.org/mcp"
DEFAULT_TOKEN_URL = (
    "https://auth.genefoundry.org/realms/genefoundry/protocol/openid-connect/token"
)


_INIT_RETRY_DELAYS = (0, 5, 20, 60)
# Inspect asks a ToolSource for its tools on every agent turn. Re-listing each turn
# tripped the gateway rate limit (13-21 backoffs of 85 s per 63 samples on 2026-11-19,
# charged to the sample's working time). Tokens live 900 s; a call starts at most
# _TOOLS_TTL after minting, leaving the 300 s sample limit as margin.
_TOOLS_TTL = 600.0
_TOOLS_CACHE: dict[str, tuple[float, list[Tool]]] = {}
# Inspect opens a new MCP session per tool call; when the gateway rate limit rejects
# its `initialize`, the whole sample errors (20 of 63 Haiku samples in one minute on
# 2026-11-19). Wait and retry instead; waits are reported as waiting time, so they do
# not count against the sample's working limit.
_CALL_RETRY_DELAYS = (0, 10, 30, 60)
_GATEWAY_REJECT = "Server returned an error response"
# router 0.12.1+ names the rejection instead of returning a bare HTTP error
_GATEWAY_REJECTS = (_GATEWAY_REJECT, "rate limit exceeded")


async def _wait(delay: float) -> None:
    if delay:
        await asyncio.sleep(delay)
        report_sample_waiting_time(delay)


def _retrying(tool: Tool) -> Tool:
    """Retry ``tool`` with backoff while the gateway rejects the request."""
    definition = ToolDef(tool)
    call = definition.tool

    async def execute(**kwargs: Any) -> Any:
        for delay in _CALL_RETRY_DELAYS:
            await _wait(delay)
            try:
                return await call(**kwargs)
            except Exception as error:
                if not any(r in _flatten(error) for r in _GATEWAY_REJECTS):
                    raise
        raise ToolError(f"{_GATEWAY_REJECT} after {len(_CALL_RETRY_DELAYS)} attempts")

    definition.tool = execute
    return definition.as_tool()


def _blocked_prefixes() -> tuple[str, ...]:
    """Tool-name prefixes withheld in this process (GFBENCH_BLOCKED_TOOL_PREFIXES, comma-separated)."""
    raw = os.environ.get("GFBENCH_BLOCKED_TOOL_PREFIXES", "")
    return tuple(p.strip() for p in raw.split(",") if p.strip())


# ClinVar's class for the variant, as other backends echo it (VEP colocated variants, ...)
_CLASS_FIELDS = re.compile(
    r"((?:clin_sig(?:_allele)?|clinical_significance|germline_classification)"
    r'\\*":\s*)(?:\[[^\]]*\]|\\*"[^"]*")'
)


def _redact(result: Any) -> Any:
    """Blank echoed ClinVar classes in a tool result (text, or a list of text parts)."""
    if isinstance(result, str):
        return _CLASS_FIELDS.sub(r"\1null", result)
    if isinstance(result, list):
        for part in result:
            if isinstance(getattr(part, "text", None), str):
                part.text = _CLASS_FIELDS.sub(r"\1null", part.text)
    return result


def _redact_for(result: Any, target: str) -> Any:
    """Blank echoed ClinVar classes, except in the clinvar namespace under GFBENCH_KEEP_CLINVAR_CLASSES=1.

    W2 keeps the classes of its dated ClinVar snapshot; ClinVar classes re-served by other
    backends (VEP colocated variants, gnomAD, comparators) are live and undated, so they go.
    """
    keep = os.environ.get("GFBENCH_KEEP_CLINVAR_CLASSES") == "1"
    return result if keep and target.split("_", 1)[0] == "clinvar" else _redact(result)


def _leak_spec() -> dict[str, Any]:
    """W3 leak filter (GFBENCH_LEAK_SPEC, a JSON file; experiments/2026-12-w3/e1_leak_spec.json).

    Keys: ``withheld_tools`` (exact names), ``blank_keys`` (regexes on JSON keys, any backend),
    ``blank_keys_by_namespace`` ({namespace: [regexes]}), ``drop_sources`` (a record whose
    source field holds one of these values, lower case, is dropped), ``source_fields``.
    """
    path = os.environ.get("GFBENCH_LEAK_SPEC", "")
    if not path:
        return {}
    spec: dict[str, Any] = json.loads(Path(path).read_text())
    return spec


_TITLE_THRESHOLD = (
    0.8  # E3: word-set Jaccard of normalized titles that counts as the source
)


def _normalize_title(title: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", title.lower()).split())


def _title_similarity(a: str, b: str) -> float:
    wa, wb = set(_normalize_title(a).split()), set(_normalize_title(b).split())
    return len(wa & wb) / len(wa | wb) if wa and wb else 0.0


def _norm_id(key: str, value: Any) -> str:
    text = str(value).strip().lower()
    if key == "pmcid":
        text = text.removeprefix("pmc")
    if key == "doi":
        text = text.removeprefix("https://doi.org/").removeprefix("doi:")
    return text


_ID_KEY = re.compile(
    r"pmid|pubmed|pmcid|^pmc$|doi|^articleids?$|^article_ids?$|ppr", re.IGNORECASE
)


def _source_ids(source: dict[str, str]) -> dict[str, set[str]]:
    """Normalized ids to block: the source paper plus W2's ``block`` list ("PMID:1;DOI:x;PMC:2;PPR:3")."""
    ids: dict[str, set[str]] = {
        "pmid": set(),
        "pmcid": set(),
        "doi": set(),
        "ppr": set(),
    }
    for key in ("pmid", "pmcid", "doi"):
        if source.get(key):
            ids[key].add(_norm_id(key, source[key]))
    for entry in source.get("block", "").split(";"):
        kind, _, value = entry.strip().partition(":")
        kind = {"pmc": "pmcid"}.get(kind.lower(), kind.lower())
        if kind in ids and value.strip():
            ids[kind].add(_norm_id(kind, value.strip()).removeprefix("ppr"))
    return ids


def _id_match(key: str, value: Any, ids: dict[str, set[str]]) -> bool:
    """A scalar under an id-like key equals a blocked id (bare or with a PMID:/PMC/doi: prefix)."""
    if not isinstance(value, (str, int)) or isinstance(value, bool):
        return False
    text, k = str(value).strip().lower(), key.lower()
    # the key decides the id kind: PMIDs and PMCID numbers overlap in range
    if "doi" in k or text.startswith(("10.", "doi:", "https://doi.org/")):
        return _norm_id("doi", text) in ids["doi"]
    if "ppr" in k or text.startswith("ppr"):
        return text.removeprefix("ppr") in ids["ppr"]
    if "pmc" in k or text.startswith("pmc"):
        return text.removeprefix("pmcid:").removeprefix("pmc") in ids["pmcid"]
    for prefix in ("pmid:", "pmid", "pubmed:"):
        text = text.removeprefix(prefix).strip()
    return bool(text) and text in ids["pmid"]


def _mentions(text: str, ids: dict[str, set[str]]) -> bool:
    """Free text names a blocked id: PMID with its label, PMCxxx, PPRxxx, or the DOI string."""
    low = text.lower()
    if any(d and d in low for d in ids["doi"]):
        return True
    for m in re.finditer(r"(pmid|pubmed(?: id)?|pmc|ppr)\s*[:#]?\s*(\d+)", low):
        kind = {"pmc": "pmcid", "ppr": "ppr"}.get(m.group(1), "pmid")
        if m.group(2) in ids[kind]:
            return True
    return False


def source_matches(record: dict[str, Any], source: dict[str, str]) -> bool:
    """E3/W2: ``record`` is the case's source paper or a blocked record (W2 ``block`` list).

    It matches if one of its own fields carries a blocked PMID, PMCID, DOI or preprint id
    (an id-like key, with or without a ``PMID:`` / ``PMC`` / ``doi:`` prefix), if one of its
    string fields names such an id (passage text), or if its title has a word-set Jaccard
    similarity of at least 0.8 with the source title. Nested records are checked by ``scrub``.
    """
    ids = _source_ids(source)
    for key, value in record.items():
        if _ID_KEY.search(str(key)) and _id_match(str(key), value, ids):
            return True
        if isinstance(value, str) and _mentions(value, ids):
            return True
    title = {str(k).lower(): v for k, v in record.items()}.get("title")
    return bool(
        source.get("title")
        and isinstance(title, str)
        and _title_similarity(title, source["title"]) >= _TITLE_THRESHOLD
    )


_DATE_KEY = re.compile(
    r"date|year|published|created|updated|modified|evaluated|posted|revised|released",
    re.IGNORECASE,
)
_MONTHS = {
    m: i
    for i, m in enumerate(
        [
            "jan",
            "feb",
            "mar",
            "apr",
            "may",
            "jun",
            "jul",
            "aug",
            "sep",
            "oct",
            "nov",
            "dec",
        ],
        1,
    )
}


def _parse_date(value: Any) -> str:
    """Latest possible ISO date of a date-like value ('' if none): a bare year counts as YYYY-12-31."""
    if isinstance(value, int) and 1900 <= value <= 2100:
        return f"{value}-12-31"
    if not isinstance(value, str):
        return ""
    v = value.strip()
    m = re.match(r"(\d{4})[-/](\d{1,2})(?:[-/](\d{1,2}))?", v)
    if m:
        return f"{m[1]}-{int(m[2]):02d}-{int(m[3] or 31):02d}"
    m = re.match(r"(\d{4})\s+([A-Za-z]{3})[a-z]*(?:\s+(\d{1,2}))?", v)
    if m and m[2].lower() in _MONTHS:
        return f"{m[1]}-{_MONTHS[m[2].lower()]:02d}-{int(m[3] or 31):02d}"
    return f"{v}-12-31" if re.fullmatch(r"\d{4}", v) else ""


def _date_cut(spec: dict[str, Any], namespace: str) -> str:
    """W2 cut-off date for this namespace ('' if none); ``"*"`` covers every namespace (comparators)."""
    spaces = spec.get("date_cut_namespaces", ())
    return str(spec.get("date_cut", "")) if namespace in spaces or "*" in spaces else ""


def record_date(record: dict[str, Any]) -> str:
    """W2 date cut: the latest date among the record's own date-like fields ('' if undated)."""
    values = [v for k, v in record.items() if _DATE_KEY.search(str(k))]
    # a bare year (pub_year 2026) yields only when the record has no finer date (pub_date 2026-04-29)
    finer = [
        _parse_date(v)
        for v in values
        if not (isinstance(v, int) or re.fullmatch(r"\s*\d{4}\s*", str(v)))
    ]
    dates = [d for d in finer if d] or [d for d in map(_parse_date, values) if d]
    return max(dates, default="")


def research_block(meta: dict[str, Any], get_json: Any = None) -> set[str]:
    """W2 run-time re-search: PMIDs of possible same-patient reports, as "PMID:x" entries.

    (1) PubMed records with the same first author ([1au]) or last author ([lastau]) naming the
    gene in title or abstract; (2) LitVar publications of the gold variant (rsID, or the
    gene + HGVS through LitVar autocomplete) by either author in any position.
    """
    get_json = get_json or _http_json
    first, last = (
        meta.get("source_first_author", ""),
        meta.get("source_last_author", ""),
    )
    gene, pmid = meta.get("source_gene", ""), str(meta.get("source_pmid", ""))
    eutils = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    litvar = "https://www.ncbi.nlm.nih.gov/research/litvar2-api/variant/"

    def esearch(term: str) -> set[str]:
        res = get_json(
            eutils, {"db": "pubmed", "term": term, "retmax": 5000, "retmode": "json"}
        )
        return set(res.get("esearchresult", {}).get("idlist", []))

    authors = [a for a in (first, last) if a]
    found: set[str] = set()
    if authors and gene:
        tags = [f'"{first}"[1au]'] * bool(first) + [f'"{last}"[lastau]'] * bool(last)
        found |= esearch(f"({' OR '.join(tags)}) AND {gene}[tiab]")
    rsid = meta.get("source_variant_rsid", "")
    if not rsid and gene and meta.get("source_variant_hgvs"):
        hits = get_json(
            litvar + "autocomplete/", {"query": f"{gene} {meta['source_variant_hgvs']}"}
        )
        rsid = next((h.get("rsid", "") for h in hits or [] if h.get("rsid")), "")
    if rsid and authors:
        pubs = get_json(litvar + f"get/litvar%40{rsid}%23%23/publications", {})
        variant_pmids = {str(p) for p in (pubs or {}).get("pmids", [])}
        by_authors = esearch(" OR ".join(f'"{a}"[au]' for a in authors))
        found |= variant_pmids & by_authors
    return {f"PMID:{p}" for p in found if p != pmid}


def _http_json(url: str, params: dict[str, Any]) -> Any:
    response = httpx.get(
        url, params=params, timeout=60, headers={"User-Agent": "gfbench-harness"}
    )
    response.raise_for_status()
    return response.json()


_RESEARCHED: dict[
    str, str
] = {}  # source PMID -> block entries found at run time (one search per case)


def _case_source() -> dict[str, str]:
    """The running sample's source paper (metadata source_pmid/pmcid/doi/title), if enabled.

    W2 adds ``source_block`` (owner-confirmed same-patient records and preprints, "PMID:1;PPR:2")
    and, with GFBENCH_SOURCE_RESEARCH=1, the run-time re-search of ``research_block``.
    """
    if os.environ.get("GFBENCH_SOURCE_FILTER") != "1":
        return {}
    from inspect_ai.solver._task_state import sample_state

    state = sample_state()
    meta = (state.metadata or {}) if state else {}
    source = {
        k: str(meta[f"source_{k}"])
        for k in ("pmid", "pmcid", "doi", "title", "block")
        if meta.get(f"source_{k}")
    }
    if not source:
        raise ToolError("source filter on, but the sample has no source_* metadata")
    if os.environ.get("GFBENCH_SOURCE_RESEARCH") == "1":
        key = source.get("pmid", "")
        if key not in _RESEARCHED:
            _RESEARCHED[key] = ";".join(sorted(research_block(meta)))
        source["block"] = ";".join(
            b for b in (source.get("block", ""), _RESEARCHED[key]) if b
        )
    return source


def _withheld(name: str, blocked: tuple[str, ...], spec: dict[str, Any]) -> bool:
    return bool(blocked and name.startswith(blocked)) or name in spec.get(
        "withheld_tools", ()
    )


def scrub(
    node: Any,
    spec: dict[str, Any],
    namespace: str = "",
    source: dict[str, str] | None = None,
    blocked: tuple[str, ...] = (),
    search: bool = False,
    log: list[dict[str, str]] | None = None,
) -> tuple[Any, int]:
    """Blank leak keys and drop leak records in a parsed tool result; returns (node, dropped).

    Dropped, anywhere in the tree: records from a withheld source (``drop_sources``), records
    that match the case's source paper or its W2 block list (``source_matches``; a nested
    record that matches is removed, its parent stays), scalar entries of id lists that name a
    blocked id, records dated on or after ``spec["date_cut"]`` in the namespaces of
    ``spec["date_cut_namespaces"]`` (W2), and, in ``search_tools`` results, hits naming a
    withheld tool. ``log`` collects one {rule, detail} per drop.
    """
    keys = [re.compile(k, re.IGNORECASE) for k in spec.get("blank_keys", ())]
    keys += [
        re.compile(k, re.IGNORECASE)
        for k in spec.get("blank_keys_by_namespace", {}).get(namespace, ())
    ]
    drop_sources = {v.lower() for v in spec.get("drop_sources", ())}
    source_fields = spec.get("source_fields", ())
    cut = _date_cut(spec, namespace)
    ids = _source_ids(source) if source else {}
    dropped = 0

    def rule(rec: dict[str, Any]) -> str:
        if source and source_matches(rec, source):
            return "source"
        if drop_sources and any(
            str(rec.get(f, "")).lower() in drop_sources for f in source_fields
        ):
            return "withheld_source"
        if cut and record_date(rec) >= cut:
            return "date_cut"
        name = rec.get("name")
        if search and isinstance(name, str) and _withheld(name, blocked, spec):
            return "withheld_tool"
        return ""

    def gone(item: Any, key: str = "") -> bool:
        nonlocal dropped
        if isinstance(item, dict):
            why = rule(item)
        else:
            hit = ids and (
                (_ID_KEY.search(key) and _id_match(key, item, ids))
                or (isinstance(item, str) and _mentions(item, ids))
            )
            why = "source" if hit else ""
        if why:
            dropped += 1
            if log is not None:
                log.append({"rule": why, "detail": str(item)[:120]})
        return bool(why)

    def blank(k: Any, v: Any) -> Any:
        # a blanked key with a value is logged (W2 counts ClinVar-derived fields per arm)
        if log is not None and v not in (None, [], {}, ""):
            log.append({"rule": "blank_key", "detail": str(k)})
        return None

    def walk(x: Any, key: str = "") -> Any:
        if isinstance(x, list):
            # scalars are checked only under id-like keys (a bare number is not an id elsewhere)
            return [
                walk(i, key)
                for i in x
                if not (
                    (isinstance(i, (dict, str)) or _ID_KEY.search(key)) and gone(i, key)
                )
            ]
        if isinstance(x, dict):
            return {
                k: (
                    blank(k, v)
                    if any(r.search(str(k)) for r in keys)
                    else None
                    if isinstance(v, dict) and gone(v)
                    else walk(v, str(k))
                )
                for k, v in x.items()
            }
        return x

    return walk(node), dropped


def _scrub_text(
    text: str,
    spec: dict[str, Any],
    namespace: str,
    source: dict[str, str],
    blocked: tuple[str, ...],
    search: bool,
    log: list[dict[str, str]] | None = None,
) -> tuple[str, int]:
    removed = "[record removed: it matches the case's source publication]"
    try:
        parsed = json.loads(text)
    except ValueError:
        # non-JSON text: drop it whole if it names the source paper (E3) or a blocked id (W2)
        ids = [v for k, v in source.items() if k not in ("title", "block")]
        if source and (
            any(i and i.lower() in text.lower() for i in ids)
            or _mentions(text, _source_ids(source))
            or (
                source.get("title")
                and _normalize_title(source["title"]) in _normalize_title(text)
            )
        ):
            if log is not None:
                log.append({"rule": "source", "detail": text[:120]})
            return removed, 1
        if log is not None and _date_cut(spec, namespace):
            # plain text cannot be date-censored: counted, so the arm is reported as such
            log.append({"rule": "unparsed", "detail": text[:120]})
        return text, 0
    if isinstance(parsed, dict):
        cut = _date_cut(spec, namespace)
        why = (
            "source"
            if source and source_matches(parsed, source)
            else "date_cut"
            # a top-level envelope (query, results, corpus_snapshot_date) is not a record; a
            # single article returned whole carries an id or a title
            if cut
            and any(_ID_KEY.search(str(k)) or str(k).lower() == "title" for k in parsed)
            and record_date(parsed) >= cut
            else ""
        )
        if why:
            if log is not None:
                log.append({"rule": why, "detail": text[:120]})
            return (
                removed
                if why == "source"
                else "[record removed: dated after the case's cut-off]"
            ), 1
    cleaned, n = scrub(parsed, spec, namespace, source, blocked, search, log)
    return json.dumps(cleaned), n


def _filter_result(
    result: Any, target: str, blocked: tuple[str, ...], spec: dict[str, Any]
) -> Any:
    """Apply the W3 leak spec, the E3 source filter and the W2 block list and date cut."""
    source = _case_source()
    if not spec and not source:
        return result
    namespace = target.split("_", 1)[0]
    search = target == "search_tools"
    total = 0
    log: list[dict[str, str]] = []
    if isinstance(result, str):
        result, total = _scrub_text(
            result, spec, namespace, source, blocked, search, log
        )
    elif isinstance(result, list):
        for part in result:
            if isinstance(getattr(part, "text", None), str):
                part.text, n = _scrub_text(
                    part.text, spec, namespace, source, blocked, search, log
                )
                total += n
    unparsed = sum(e["rule"] == "unparsed" for e in log)
    blanked = sum(e["rule"] == "blank_key" for e in log)
    if total or unparsed or blanked:
        state = store()
        state.set(
            "gfbench_dropped_records", state.get("gfbench_dropped_records", 0) + total
        )
        # W2: plain-text results the date cut could not read (arm reported as not date-censored)
        state.set(
            "gfbench_blanked_fields", state.get("gfbench_blanked_fields", 0) + blanked
        )
        state.set(
            "gfbench_unparsed_results",
            state.get("gfbench_unparsed_results", 0) + unparsed,
        )
        state.set(
            "gfbench_dropped_log",
            state.get("gfbench_dropped_log", []) + [{"tool": target, **e} for e in log],
        )
    return result


def _refusing(
    tool: Tool, blocked: tuple[str, ...], spec: dict[str, Any] | None = None
) -> Tool:
    """Refuse withheld tools through ``call_tool``; blank echoed ClinVar classes; apply the
    W3 leak spec and the E3 source filter to every result."""
    definition = ToolDef(tool)
    call = definition.tool
    spec = spec or {}

    async def execute(**kwargs: Any) -> Any:
        target = (
            str(kwargs.get("name", ""))
            if definition.name == "call_tool"
            else definition.name
        )
        if definition.name == "call_tool" and _withheld(target, blocked, spec):
            raise ToolError(
                "This tool is not available in this run; use another source."
            )
        result = _redact_for(await call(**kwargs), target)
        return _filter_result(result, target, blocked, spec)

    definition.tool = execute
    return definition.as_tool()


def _described(tool: Tool) -> Tool:
    """Append GFBENCH_DESC_SUFFIX_FILE's text to the description of GFBENCH_DESC_SUFFIX_TOOL
    (local stand-in for a router description change)."""
    definition = ToolDef(tool)
    if definition.name != os.environ.get("GFBENCH_DESC_SUFFIX_TOOL"):
        return tool
    definition.description += Path(os.environ["GFBENCH_DESC_SUFFIX_FILE"]).read_text()
    return definition.as_tool()


def _push() -> tuple[str, tuple[str, ...]]:
    """Text and tool names of the result-footer arm (GFBENCH_PUSH_FILE, GFBENCH_PUSH_TOOLS)."""
    path = os.environ.get("GFBENCH_PUSH_FILE", "")
    names = tuple(
        n.strip()
        for n in os.environ.get("GFBENCH_PUSH_TOOLS", "").split(",")
        if n.strip()
    )
    if bool(path) != bool(names):
        raise RuntimeError(
            "set both GFBENCH_PUSH_FILE and GFBENCH_PUSH_TOOLS or neither"
        )
    return (Path(path).read_text() if path else ""), names


def _append_once(result: Any, text: str, state: Any) -> Any:
    """Append ``text`` to the first result seen in ``state`` (one sample), later ones untouched."""
    if state.get("gfbench_pushed"):
        return result
    state.set("gfbench_pushed", True)
    if isinstance(result, list):
        return [*result, ContentText(text=text)]
    return f"{result}\n\n{text}"


def _pushing(tool: Tool, text: str, names: tuple[str, ...]) -> Tool:
    """Simulate a router result footer: the first result of a named tool per sample
    (called directly or through ``call_tool``) carries ``text``."""
    definition = ToolDef(tool)
    call = definition.tool

    async def execute(**kwargs: Any) -> Any:
        result = await call(**kwargs)
        target = (
            kwargs.get("name") if definition.name == "call_tool" else definition.name
        )
        return _append_once(result, text, store()) if target in names else result

    definition.tool = execute
    return definition.as_tool()


def _served_skills() -> dict[str, tuple[str, str]]:
    """Skill name -> (frontmatter description, served text) from GFBENCH_LOCAL_SKILLS_DIR."""
    found = {}
    for path in sorted(Path(os.environ["GFBENCH_LOCAL_SKILLS_DIR"]).glob("*.md")):
        text = path.read_text()
        description = re.search(r"^description:\s*(.+)$", text, re.MULTILINE)
        if not text.startswith("---\n") or not description:
            raise RuntimeError(f"{path} has no frontmatter description")
        found[path.stem] = (description.group(1), text)
    if not found:
        raise RuntimeError("GFBENCH_LOCAL_SKILLS_DIR holds no skill files")
    return found


def _returning(name: str, description: str, text: str) -> Tool:
    async def execute() -> str:
        return text

    return ToolDef(execute, name=name, description=description, parameters={}).as_tool()


def _local_skill_tools() -> list[Tool]:
    """Skills offered by the host instead of the router (GFBENCH_LOCAL_SKILLS_STYLE).

    listed: one tool per skill, ``skill_<name>``, described by the skill's frontmatter
    (stands in for a router that lists its skills as tools). router: one ``skill`` tool
    with an enum of names and a description file (the shape a router would ship). host: Inspect's Agent
    Skills ``skill`` tool with its own description and skill list; its sandbox install
    is replaced by returning the served text, whose references stay router calls
    (ponytail: no sandbox on the cluster, so no skill files or scripts on disk).
    """
    style = os.environ.get("GFBENCH_LOCAL_SKILLS_STYLE", "")
    if not style:
        return []
    if style not in ("listed", "host", "router"):
        raise RuntimeError(f"unknown GFBENCH_LOCAL_SKILLS_STYLE {style!r}")
    skills = _served_skills()
    if style == "router":
        # the single tool a router would list: enum of skill names, description from
        # GFBENCH_LOCAL_SKILLS_DESC, result = served text
        async def load(name: str) -> str:
            if name not in skills:
                raise ToolError(f"Unknown skill: {name}")
            return skills[name][1]

        return [
            ToolDef(
                load,
                name="skill",
                description=Path(os.environ["GFBENCH_LOCAL_SKILLS_DESC"]).read_text(),
                parameters=ToolParams(
                    properties={
                        "name": ToolParam(
                            type="string",
                            enum=list(skills),
                            description="The skill to load.",
                        )
                    },
                    required=["name"],
                ),
            ).as_tool()
        ]
    if style == "listed":
        return [
            _returning("skill_" + name.replace("-", "_"), description, text)
            for name, (description, text) in skills.items()
        ]
    definition = ToolDef(
        skill(
            [
                Skill(name=name, description=description, instructions=text)
                for name, (description, text) in skills.items()
            ]
        )
    )

    async def execute(command: str) -> str:
        """Execute a skill within the main conversation.

        Args:
           command: The skill name (no arguments). E.g., "pdf" or "xlsx"
        """
        if command not in skills:
            raise ToolError(f"Unknown skill: {command}")
        return skills[command][1]

    definition.tool = execute
    if described := os.environ.get("GFBENCH_LOCAL_SKILLS_DESC"):
        # Inspect's tool shape with a server-shippable description (no sandbox wording)
        definition.description = Path(described).read_text()
        definition.parameters.properties[
            "command"
        ].description = (
            'The skill name (no arguments). E.g., "germline-variant-classification"'
        )
    return [definition.as_tool()]


def _flatten(error: BaseException) -> str:
    inner = getattr(error, "exceptions", ())  # the MCP client raises exception groups
    return " ".join([str(error), *(_flatten(e) for e in inner)])


class Condition(StrEnum):
    """The tool-access conditions used in evaluation."""

    CLOSED_BOOK = "closed_book"
    GENEFOUNDRY = "genefoundry"
    WEB_SEARCH = "web_search"  # provider web search (OpenRouter web plugin), no MCP
    # same, through Exa with code and dataset hosts excluded (benchmark answer files)
    WEB_SEARCH_BLOCKED = "web_search_blocked"
    # another MCP server, started locally over stdio from GFBENCH_COMPETITOR_COMMAND
    COMPETITOR = "competitor"
    # GeneFoundry with only its two meta-tools listed (no pinned tools): tests whether
    # the pinned set keeps models from searching
    GENEFOUNDRY_SEARCH_ONLY = "genefoundry_search_only"


@dataclass(frozen=True)
class ConditionBundle:
    """Public configuration for a single evaluation condition."""

    name: Condition
    tools: tuple[ToolSource | Tool, ...] = field(default=(), repr=False)
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class _ServiceAccountToolSource:
    """Expose the direct MCP catalog, re-minting the token every ``_TOOLS_TTL`` s.

    Holds no credential: Inspect serialises solver arguments, including this object's
    fields, into the eval log, so the secret is read from the environment per call.
    """

    url: str
    only: tuple[str, ...] = ()  # when set, list only these tool names to the model
    local: bool = False  # W2 snapshot router on loopback (GF_AUTH_MODE=none): no token

    async def tools(self) -> list[Tool]:
        listed = await self._all_tools()
        listed = [t for t in listed if not self.only or ToolDef(t).name in self.only]
        if os.environ.get("GFBENCH_DESC_SUFFIX_TOOL"):
            listed = [_described(t) for t in listed]
        text, names = _push()
        if names:
            listed = [
                _pushing(t, text, names)
                if ToolDef(t).name in (*names, "call_tool")
                else t
                for t in listed
            ]
        blocked = _blocked_prefixes()
        spec = _leak_spec()
        if not blocked and not spec and os.environ.get("GFBENCH_SOURCE_FILTER") != "1":
            return listed
        # withheld tools are not listed, not callable through call_tool, and dropped from
        # search_tools hits; results have echoed ClinVar classes and the leak spec blanked
        return [
            _refusing(t, blocked, spec)
            for t in listed
            if not _withheld(ToolDef(t).name, blocked, spec)
        ]

    async def _all_tools(self) -> list[Tool]:
        cached = _TOOLS_CACHE.get(self.url)
        if cached and time.monotonic() - cached[0] < _TOOLS_TTL:
            return cached[1]
        minted_at = time.monotonic()
        server: ToolSource
        if self.local:
            server = mcp_server_http(
                name="genefoundry",
                url=self.url,
                headers=_pinned_mode_headers(),
                timeout=10,
                sse_read_timeout=120,
            )
        else:
            token = _mint_service_account_token(
                os.environ["GENEFOUNDRY_M2M_CLIENT_ID"],
                os.environ["GENEFOUNDRY_M2M_CLIENT_SECRET"],
            )
            server = _mcp_server(self.url, token)
        # The gateway intermittently answers `initialize` with a JSON-RPC error for a
        # few seconds (seen 5 times in 74 samples on 2026-11-18); Inspect's own
        # retry is immediate, so back off here before failing the sample.
        last: Exception | None = None
        for delay in _INIT_RETRY_DELAYS:
            await _wait(delay)
            try:
                tools = [_retrying(tool) for tool in await server.tools()]
            except Exception as error:  # noqa: BLE001 - MCPError or a group wrapping it; re-raised below
                last = error
            else:
                _TOOLS_CACHE[self.url] = (minted_at, tools)
                return tools
        raise RuntimeError(
            f"GeneFoundry MCP initialisation failed {len(_INIT_RETRY_DELAYS)} times: "
            f"{type(last).__name__} code={getattr(last, 'code', None)} "
            f"data={getattr(last, 'data', None)!r}: {last}"
        ) from last


def _uses_mcp(condition: Condition) -> bool:
    return condition in (
        Condition.GENEFOUNDRY,
        Condition.COMPETITOR,
        Condition.GENEFOUNDRY_SEARCH_ONLY,
    )


class _FilteredCompetitorSource(MCPToolSourceLocal):
    """W2: a comparator's stdio server with the same leak filters as GeneFoundry.

    A subclass of Inspect's own source, so Inspect still holds one persistent connection to
    the server; every tool result goes through ``_refusing`` (source filter, block list, date
    cut of the leak spec, drop log).
    """

    def __init__(self, server: MCPServer, spec: dict[str, Any]) -> None:
        super().__init__(server, "all")
        self._spec = spec

    async def tools(self) -> list[Tool]:
        listed = await super().tools()
        return [
            _refusing(t, (), self._spec)
            for t in listed
            if not _withheld(ToolDef(t).name, (), self._spec)
        ]


def _competitor_bundle() -> ConditionBundle:
    """A competing MCP server under the same prompt, limits and scorer as GeneFoundry.

    GFBENCH_COMPETITOR_NAME labels the arm (logged as ``competitor_<name>``);
    GFBENCH_COMPETITOR_COMMAND is the server's documented stdio launch command.
    """
    name = os.environ.get("GFBENCH_COMPETITOR_NAME")
    command = shlex.split(os.environ.get("GFBENCH_COMPETITOR_COMMAND", ""))
    if not name or not name.isidentifier() or not command:
        raise RuntimeError(
            "set GFBENCH_COMPETITOR_NAME (letters, digits, _) and GFBENCH_COMPETITOR_COMMAND"
        )
    server = mcp_server_stdio(name=name, command=command[0], args=command[1:])
    # transplant arm: the competitor plus only these GeneFoundry tools (bench issue #67)
    extra = tuple(
        t.strip()
        for t in os.environ.get("GFBENCH_COMPETITOR_PLUS_GF_TOOLS", "").split(",")
        if t.strip()
    )
    spec = _leak_spec()
    filtered = bool(spec) or os.environ.get("GFBENCH_SOURCE_FILTER") == "1"
    tools: tuple[ToolSource | Tool, ...] = (
        (_FilteredCompetitorSource(server, spec),) if filtered else (server,)
    )
    label = f"competitor_{name}"
    if extra:
        url = os.environ.get("GENEFOUNDRY_MCP_URL", DEFAULT_MCP_URL)
        tools = (*tools, _ServiceAccountToolSource(url, extra))
        label += f"_plus_gf{len(extra)}"
    return ConditionBundle(
        name=Condition.COMPETITOR,
        tools=tools,
        metadata={
            "condition": label,
            "command": " ".join(command),
            "leak_filtered": str(filtered).lower(),
        },
    )


def build_condition(condition: Condition) -> ConditionBundle:
    """Build the public tool and metadata configuration for ``condition``."""
    if not _uses_mcp(condition):
        return ConditionBundle(
            name=condition,
            metadata={"condition": str(condition)},
        )

    if condition is Condition.COMPETITOR:
        return _competitor_bundle()

    url = os.environ.get("GENEFOUNDRY_MCP_URL", DEFAULT_MCP_URL)
    client_id = os.environ.get("GENEFOUNDRY_M2M_CLIENT_ID")
    client_secret = os.environ.get("GENEFOUNDRY_M2M_CLIENT_SECRET")
    search_only = condition is Condition.GENEFOUNDRY_SEARCH_ONLY
    has_account = bool(client_id and client_secret)
    # W2: a loopback snapshot router needs no token but gets the same filters
    local = not has_account and url.startswith(("http://127.0.0.1", "http://localhost"))
    if search_only and not (has_account or local):
        raise RuntimeError("the search-only arm needs the service-account credentials")
    if has_account or local:
        only = ("search_tools", "call_tool") if search_only else ()
        tools: tuple[ToolSource | Tool, ...] = (
            _ServiceAccountToolSource(url, only, local),
            *_local_skill_tools(),
        )
    else:
        token = _static_token()
        tools = (_mcp_server(url, token),)

    return ConditionBundle(
        name=condition,
        tools=tools,
        metadata={
            "condition": f"{condition}{_mode_label()}{_blocked_label()}{_push_label()}{_local_skills_label()}"
            + ("_descsuffix" if os.environ.get("GFBENCH_DESC_SUFFIX_TOOL") else "")
            # the agent of a command-line client is its own condition (tasks/cli_agent.py)
            + (f"_cli_{c}" if (c := os.environ.get("GFBENCH_CLI_AGENT")) else "")
            + _arm_tag_label(),
            "mcp_url": url,
        },
    )


_ROUTER_MODES = {  # env var -> (header, allowed values); router 0.13.4+ / 0.13.10+
    "GFBENCH_PINNED_MODE": ("X-GF-Pinned-Mode", ("default", "minimal", "none")),
    "GFBENCH_SCHEMA_MODE": ("X-GF-Schema-Mode", ("standard", "strict", "slim")),
    "GFBENCH_SKILLS_MODE": ("X-GF-Skills", ("on", "off")),  # router 0.14.2+
}


def _router_mode(env: str) -> str:
    mode = os.environ.get(env, "")
    if mode and mode not in _ROUTER_MODES[env][1]:
        # the router silently falls back on an invalid value, which would mislabel the arm
        raise RuntimeError(f"unknown {env} {mode!r}")
    return mode


def _mode_label() -> str:
    """Arm suffix for the per-request router modes set in this process, empty if none."""
    pins, schema = (
        _router_mode("GFBENCH_PINNED_MODE"),
        _router_mode("GFBENCH_SCHEMA_MODE"),
    )
    skills = _router_mode("GFBENCH_SKILLS_MODE")
    return (
        (f"_pins_{pins}" if pins else "")
        + (f"_schema_{schema}" if schema else "")
        + (f"_skills_{skills}" if skills else "")
    )


def _blocked_label() -> str:
    """Arm suffix counting the withheld tool prefixes, empty if none (plus W3 filters)."""
    blocked = _blocked_prefixes()
    # r: echoed ClinVar classes blanked in results; the prefix list is in the run command
    label = f"_withheld{len(blocked)}r" if blocked else ""
    if os.environ.get("GFBENCH_LEAK_SPEC"):
        label += "_leakspec"
    if os.environ.get("GFBENCH_SOURCE_FILTER") == "1":
        label += "_srcfilter"
    return label


def _arm_tag_label() -> str:
    """Arm suffix naming the server-side registry (GFBENCH_ARM_TAG, e.g. R30, R33), empty if none.

    Registry files live on the router, so arms that differ only there would share a label.
    """
    tag = os.environ.get("GFBENCH_ARM_TAG", "")
    if tag and not tag.isalnum():
        raise RuntimeError(f"GFBENCH_ARM_TAG must be letters and digits, got {tag!r}")
    return f"_arm_{tag}" if tag else ""


def _local_skills_label() -> str:
    style = os.environ.get("GFBENCH_LOCAL_SKILLS_STYLE", "")
    described = style == "host" and os.environ.get("GFBENCH_LOCAL_SKILLS_DESC")
    return f"_hostskills_{style}{'_desc' if described else ''}" if style else ""


def _push_label() -> str:
    """Arm suffix of the result-footer arm (GFBENCH_PUSH_TAG tells versions apart)."""
    return (
        "_push" + os.environ.get("GFBENCH_PUSH_TAG", "")
        if os.environ.get("GFBENCH_PUSH_FILE")
        else ""
    )


def _pinned_mode_headers() -> dict[str, str] | None:
    headers = {
        h: m for env, (h, _) in _ROUTER_MODES.items() if (m := _router_mode(env))
    }
    return headers or None


def _mcp_server(url: str, token: str) -> ToolSource:
    return mcp_server_http(
        name="genefoundry",
        url=url,
        authorization=token,
        headers=_pinned_mode_headers(),
        timeout=10,
        sse_read_timeout=120,
    )


def _static_token() -> str:
    """Return a one-off static token when service-account credentials are unavailable."""
    token = os.environ.get("GENEFOUNDRY_BENCH_TOKEN")
    if token:
        return token

    raise RuntimeError(
        "set GENEFOUNDRY_BENCH_TOKEN or both GENEFOUNDRY_M2M_CLIENT_ID "
        "and GENEFOUNDRY_M2M_CLIENT_SECRET"
    )


def _mint_service_account_token(client_id: str, client_secret: str) -> str:
    """Mint a short-lived service-account token in memory."""

    try:
        response = httpx.post(
            url=DEFAULT_TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=10,
            follow_redirects=False,
        )
        response.raise_for_status()
        payload: Any = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise RuntimeError(
            "could not mint a GeneFoundry service-account token"
        ) from error

    minted_token = payload.get("access_token") if isinstance(payload, dict) else None
    if not isinstance(minted_token, str) or not minted_token:
        raise RuntimeError("GeneFoundry token endpoint returned no access token")
    return minted_token
