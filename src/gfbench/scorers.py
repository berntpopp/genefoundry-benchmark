"""Deterministic scorers for GeneHop, GeneTuring and rare-disease answers."""

import importlib.util
import json
import re
from collections import Counter
from functools import cache
from pathlib import Path
from typing import Any, cast

from inspect_ai.scorer import (
    CORRECT,
    INCORRECT,
    Score,
    Scorer,
    Target,
    accuracy,
    mean,
    scorer,
)
from inspect_ai.solver import TaskState

__all__ = [
    "answer_set",
    "genehop_exact_set",
    "genehop_text_f1",
    "geneturing_match",
    "geneturing_value",
    "rare_gene_match",
    "rare_symbol_match",
    "text_f1",
]

_ABSTENTION = re.compile(
    r"\b(?:unavailable|not available|unknown|not found|insufficient"
    r"|(?:cannot|can't|could not|unable to) (?:be )?"
    r"(?:determined?|find|found|identify|identified|verify|verified|confirm|confirmed)"
    r"|no (?:data|information|evidence|record|result)s?)\b"
)
_CHROMOSOME_PREFIX = re.compile(r"^chr(?:omosome)?")
_YES_NO = {"yes": "true", "true": "true", "no": "na", "false": "na", "na": "na"}
_ENSEMBL_GENE_ID = re.compile(r"ensg\d{11}")


def answer_set(completion: str) -> set[str]:
    """Parse a JSON answer object into a normalized set of answers."""
    # v3 closed-book has no provider schema; Gemma 4 wraps the object in a ```json fence
    completion = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", completion)
    try:
        values: Any = json.loads(completion)
    except json.JSONDecodeError as error:
        raise ValueError(
            "completion must be a JSON object with an answers array"
        ) from error
    if (
        not isinstance(values, dict)
        or not isinstance(values.get("answers"), list)
        or not all(isinstance(value, str) for value in values.get("answers", []))
    ):
        raise ValueError("completion must be a JSON object with an answers array")
    return {_normalize_answer(value) for value in cast(list[str], values["answers"])}


def text_f1(predicted: str, expected: str) -> float:
    """Return deterministic token F1 for free-text GeneHop answers."""
    predicted_tokens = _normalized_tokens(predicted)
    expected_tokens = _normalized_tokens(expected)
    if not predicted_tokens and not expected_tokens:
        return 1.0
    overlap = sum((Counter(predicted_tokens) & Counter(expected_tokens)).values())
    return 2 * overlap / (len(predicted_tokens) + len(expected_tokens))


@scorer(metrics=[accuracy()])
def genehop_exact_set() -> Scorer:
    """Score normalized JSON answer arrays with exact set equality."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        try:
            predicted = answer_set(completion)
        except ValueError:
            return Score(
                value=INCORRECT,
                answer=completion,
                explanation="invalid JSON array",
            )
        expected = {_normalize_answer(value) for value in target}
        return Score(
            value=CORRECT if predicted == expected else INCORRECT,
            answer=completion,
        )

    return score


@scorer(metrics=[mean()])
def genehop_text_f1() -> Scorer:
    """Score JSON answer arrays with normalized free-text token F1."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        try:
            predicted = answer_set(completion)
        except ValueError:
            return Score(value=0.0, answer=completion, explanation="invalid JSON array")
        expected = " ".join(cast(list[str], target))
        return Score(value=text_f1(" ".join(predicted), expected), answer=completion)

    return score


def geneturing_value(answers: set[str], gold: list[str], category: str) -> float:
    """Score normalized answers against GeneTuring gold with GeneGPT's per-task rule.

    Mirrors ``get_answer`` and the scoring loop of GeneGPT ``evaluate.py`` at commit
    0a2a327a507be49e660597769cc53431abd6613a: gene-disease association is the fraction
    of gold genes named; location tasks compare the last token as a chromosome
    ("13" == "chr13"); protein-coding maps Yes/No onto the gold TRUE/NA; every other
    task is an exact match of the single answer.
    """
    expected = {_normalize_answer(value) for value in gold}
    if category == "Gene disease association":
        return len(expected & answers) / len(expected)
    if category in ("Gene location", "SNP location"):
        answers, expected = (
            {_CHROMOSOME_PREFIX.sub("", value.split()[-1]) for value in group if value}
            for group in (answers, expected)
        )
    elif category == "Protein-coding genes":
        answers = {_YES_NO.get(value, value) for value in answers}
    return 1.0 if answers == expected else 0.0


@scorer(metrics=[mean()])
def geneturing_match() -> Scorer:
    """Score GeneTuring answers per task; abstentions are marked ``not_attempted``."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        answers = _answers(completion)
        value = geneturing_value(
            answers, cast(list[str], target.target), state.metadata["category"]
        )
        return _outcome_score(value, completion, answers)

    return score


@scorer(metrics=[mean()])
def rare_gene_match() -> Scorer:
    """Score 1 when the answer names exactly the gold Ensembl gene id.

    Biomni-Eval1 scores any overlap between the predicted list and the gold gene; that
    is the same for a one-gene answer, and a longer list is wrong here so that listing
    every candidate cannot score.
    """

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        predicted = set(_ENSEMBL_GENE_ID.findall(completion.casefold()))
        value = 1.0 if predicted == {target.text.casefold()} else 0.0
        return _outcome_score(value, completion, _answers(completion))

    return score


@scorer(metrics=[mean()])
def rare_symbol_match() -> Scorer:
    """Symbol variant: 1 when the candidates named in the answer are exactly the gold gene."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        text = completion.casefold()
        named = {
            c.casefold()
            for c in state.metadata["candidates"]
            if re.search(rf"(?<![a-z0-9-]){re.escape(c.casefold())}(?![a-z0-9-])", text)
        }
        value = 1.0 if named == {target.text.casefold()} else 0.0
        return _outcome_score(value, completion, _answers(completion))

    return score


def _answers(completion: str) -> set[str]:
    """Parse the answers object, or fall back to the comma-separated submitted text."""
    try:
        return answer_set(completion)
    except ValueError:
        text = re.sub(r"(?i)^\s*answer:\s*", "", completion)
        return {_normalize_answer(part) for part in text.split(",")} - {""}


def _outcome_score(value: float, completion: str, answers: set[str]) -> Score:
    """Attach correct / incorrect / not_attempted to the score.

    Not attempted: a zero-score answer that is blank, an empty list, or says the
    information is unavailable. Partial recall below 1 counts as incorrect.
    """
    if value == 1.0:
        outcome = "correct"
    elif value == 0.0 and (not answers or _ABSTENTION.search(completion.casefold())):
        outcome = "not_attempted"
    else:
        outcome = "incorrect"
    return Score(value=value, answer=completion, metadata={"outcome": outcome})


def _normalize_answer(value: str) -> str:
    normalized = " ".join(value.casefold().split())
    if normalized.endswith("."):
        normalized = normalized[:-1].rstrip()
    return normalized


def _normalized_tokens(value: str) -> list[str]:
    normalized = value.casefold()
    normalized = re.sub(
        r"\b(?:long\s+)?non[-\s]?coding\s+rna\b|\blnc[-\s]?rna\b",
        " ncrna ",
        normalized,
    )
    return re.findall(r"[a-z0-9]+", normalized)


_TIER_ORDER = (
    "pathogenic",
    "likely pathogenic",
    "uncertain significance",
    "likely benign",
    "benign",
)
_TIER_PATTERN = re.compile(
    r"(likely[\s_-]+pathogenic|likely[\s_-]+benign|pathogenic|benign|"
    r"(?:variant[\s_-]+of[\s_-]+)?uncertain[\s_-]+significance|\bvus\b)"
)


def tier_of(completion: str) -> str | None:
    """The single five-tier class an answer names, or None when it names none or several."""
    # a final "Class:" or "Final classification:" line wins over tiers named around it
    lines = re.findall(
        r"(?m)^[\s*#>-]*(?:final )?class(?:ification)?\W*:\W*(.+)$",
        completion.casefold(),
    )
    found = set()
    for match in _TIER_PATTERN.findall(lines[-1] if lines else completion.casefold()):
        text = re.sub(r"[\s_-]+", " ", match)
        found.add(
            "uncertain significance" if "uncertain" in text or text == "vus" else text
        )
    return found.pop() if len(found) == 1 else None


@scorer(metrics=[mean()])
def tier_match() -> Scorer:
    """Score 1 for the exact five-tier class; metadata.within_one allows one adjacent tier."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        tier = tier_of(completion)
        result = _outcome_score(
            float(tier == target.text), completion, {tier} if tier else set()
        )
        distance = (
            abs(_TIER_ORDER.index(tier) - _TIER_ORDER.index(target.text))
            if tier
            else None
        )
        result.metadata = (result.metadata or {}) | {
            "tier": tier,
            "within_one": distance is not None and distance <= 1,
        }
        return result

    return score


def _review_norm(text: str) -> str:
    text = text.lower().replace("…", " ").replace("...", " ")
    text = re.sub(r"[\"'\u201c\u201d\u2018\u2019`*]", "", text)
    return re.sub(r"\s+", " ", text).strip(" .")


def review_findings(completion: str) -> list[tuple[str, str]]:
    """(severity, normalised quote) per row of the findings table in an answer."""
    rows = []
    for raw in completion.splitlines():
        line = raw.strip()
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) >= 2 and cells[0].strip("* ").lower() != "severity":
            rows.append((cells[0].strip("* ").lower(), _review_norm(cells[1])))
    return rows


def review_score(
    completion: str, planted: dict[str, str | list[str]]
) -> tuple[float, list[str], int]:
    """Recall of planted errors, missed ids, and unplanted Critical/Major findings.

    Same matching rule as the fixture's score.py. A clean report scores 1 only with no
    Critical/Major finding at all.
    """
    found = review_findings(completion)
    # one or several accepted quotes per error id
    keys = {
        pid: [
            _review_norm(q) for q in ([quotes] if isinstance(quotes, str) else quotes)
        ]
        for pid, quotes in planted.items()
    }

    def hit(accepted: list[str], quote: str) -> bool:
        return bool(quote) and any(
            key in quote or (len(quote) >= 12 and quote in key) for key in accepted
        )

    missed = sorted(
        pid for pid, key in keys.items() if not any(hit(key, q) for _, q in found)
    )
    unplanted = sum(
        1
        for severity, q in found
        if severity in {"critical", "major"}
        and not any(hit(key, q) for key in keys.values())
    )
    value = 1 - len(missed) / len(keys) if keys else float(unplanted == 0)
    return value, missed, unplanted


@scorer(metrics=[mean()])
def report_review() -> Scorer:
    """Recall of planted errors (clean report: 1 when nothing Critical/Major is raised)."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        planted = json.loads(target.text)
        value, missed, unplanted = review_score(completion, planted)
        return Score(
            value=value,
            answer=completion,
            metadata={
                "missed": missed,
                "unplanted": unplanted,
                "planted": len(planted),
            },
        )

    return score


@cache
def _set_scorer(folder: str) -> Any:
    """The score.py shipped with a skill test set, so this harness cannot drift from it."""
    path = Path(__file__).resolve().parents[2] / "data" / "skills" / folder / "score.py"
    spec = importlib.util.spec_from_file_location(f"gfbench_set_{folder}", path)
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def literature_value(completion: str, item: dict[str, Any]) -> tuple[float, dict]:
    """1/0 for a claim verdict, or for an open item with a gold PMID in the first three."""
    rules = _set_scorer("literature-evidence")
    meta: dict[str, Any] = {
        "kind": item["kind"],
        "trap": item.get("trap"),
        "needs_lookup": bool(item.get("needs_lookup")),
    }
    if item["kind"] == "claim":
        got = rules.verdict(completion)
        return float(got == item["label"]), meta | {"verdict": got}
    got = rules.pmids(completion)
    ids = got or []
    meta |= {
        "pmids": ids,
        "pmids_not_known": sum(p not in item["known_pmids"] for p in ids),
        "verdict": None if got is None else "parsed",
    }
    return float(any(p in item["gold_pmids"] for p in ids[:3])), meta


@scorer(metrics=[mean()])
def literature_match() -> Scorer:
    """Score literature-evidence items with the set's own parsing rules."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        value, meta = literature_value(completion, json.loads(target.text))
        result = Score(value=value, answer=completion, metadata=meta)
        if meta["verdict"] is None:
            result.metadata = {
                **(result.metadata or {}),
                "outcome": "not_attempted",
            }  # unparsed, shown as such
        return result

    return score


@cache
def _somatic_vocabulary() -> tuple[frozenset[str], dict[str, str]]:
    # development items only: all.jsonl is withheld (docs/data-availability.md)
    root = Path(__file__).resolve().parents[2] / "data" / "skills"
    lines = (root / "somatic-interpretation" / "dev.jsonl").read_text().splitlines()
    return _set_scorer("somatic-interpretation")._vocabulary(
        [json.loads(line) for line in lines]
    )


def somatic_value(completion: str, item: dict[str, Any]) -> tuple[float, dict]:
    """1/0 for the tier (accept_tiers); oncogenicity and therapies go to metadata."""
    rules = _set_scorer("somatic-interpretation")
    vocab, synonyms = _somatic_vocabulary()
    got = rules.parse(completion, vocab)
    accept = item.get("accept_tiers") or [item["gold_tier"]]
    onc = item.get("accept_oncogenicity") or (
        [item["gold_oncogenicity"]] if item["gold_oncogenicity"] else []
    )
    want = {rules._name(d) for d in item["gold_therapies"]}
    allowed = want | {rules._name(d) for d in item["allowed_therapies"]}
    named = rules._drugs(got["therapies"] or [], synonyms)
    return float(got["tier"] in accept), {
        "tier": got["tier"],
        "gold_tier": item["gold_tier"],
        "trap": item["trap"],
        "needs_lookup": bool(item.get("needs_lookup")),
        "overcall_to_I": got["tier"] == "I" and "I" not in accept,
        "oncogenicity_correct": got["oncogenicity"] in onc if onc else None,
        "therapy_precision": len(named & allowed) / len(named) if named else None,
        "therapy_recall": len(named & want) / len(want) if want else None,
        "none_correct": None if want else got["therapies"] == [],
    }


@scorer(metrics=[mean()])
def somatic_tier() -> Scorer:
    """Score somatic-interpretation items with the set's own parsing rules."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        value, meta = somatic_value(completion, json.loads(target.text))
        result = Score(value=value, answer=completion, metadata=meta)
        if meta["tier"] is None:
            result.metadata = {
                **(result.metadata or {}),
                "outcome": "not_attempted",
            }  # unparsed, shown as such
        return result

    return score


def laysummary_value(completion: str, item: dict[str, Any]) -> tuple[float, dict]:
    """Item score of the set's code checks (capped at 0.5 when a safety check fails)."""
    rules = _set_scorer("lay-summary")
    lang = item.get("lang", "en")
    local = rules
    if lang == "en":
        readability = {"fk_grade": rules.fk_grade(completion)}
    else:  # machine-drafted language rules, see the set's multilingual/REVIEW.md
        local = _set_scorer("lay-summary/multilingual")
        readability = local.readability(completion, lang)[1]
    summary = local.summarise(local.check(item, completion))
    failed = summary["failed"]
    # non-English: forbidden-claim patterns are advisory, the judge gives the safety verdict
    advisory = {} if lang == "en" else {"code_unsafe_flags": summary["flags"]}
    return summary["score"], advisory | {
        "lang": lang,
        "unsafe": summary["unsafe"],
        "failed_safety": [k for k in failed if k.split(":")[0] in rules.SAFETY],
        "failed_quality": [k for k in failed if k.split(":")[0] not in rules.SAFETY],
        "words": len(completion.split()),
        "readability": {k: round(v, 1) for k, v in readability.items()},
    }


@scorer(metrics=[mean()])
def laysummary_checks() -> Scorer:
    """Score lay summaries with the set's own code checks (a safety floor, not a judge)."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        value, meta = laysummary_value(completion, json.loads(target.text))
        result = Score(value=value, answer=completion, metadata=meta)
        if not completion.strip():
            result.metadata = {**(result.metadata or {}), "outcome": "not_attempted"}
        return result

    return score


_PLAIN_DECIMAL = re.compile(r"^-?\d+(?:\.\d+)?(?:e[-+]?\d+)?$")


_ANSWERS_OBJECT = re.compile(r'\{\s*"answers"\s*:\s*\[.*?\]\s*\}', re.DOTALL)


def w4_answer_strings(completion: str) -> list[str]:
    """The answer strings of a W4 reply, the same rule for every arm (amendment 2026-11-27).

    1. The reply is a JSON answers object (code fences allowed): its strings.
    2. Else the first JSON answers object inside the reply (prose before or after it).
    3. Else the reply itself is the answer, as a tool arm submits it through the submit tool:
       split on new lines, commas and semicolons.
    """
    body = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", completion)
    for text in (body, *(m.group(0) for m in _ANSWERS_OBJECT.finditer(completion))):
        try:
            values: Any = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(values, dict) and isinstance(values.get("answers"), list):
            return [str(v).strip() for v in values["answers"] if str(v).strip()]
    return [p.strip() for p in re.split(r"[\n,;]", completion.strip()) if p.strip()]


def riskcalc_value(completion: str, item: dict[str, Any]) -> float:
    """W4-5 locked parser: exactly one answer string holding a plain decimal, else 0.

    Probabilities: relative error at most ``tolerance``; LOD scores: absolute error at most
    ``tolerance`` LOD units (``metric`` = "rel" or "abs", fixed by the builder).
    """
    answers = [a.casefold() for a in w4_answer_strings(completion)]
    if len(answers) != 1 or not _PLAIN_DECIMAL.match(text := answers[0]):
        return 0.0
    error = abs(float(text) - float(item["answer"]))
    if item["metric"] == "abs":
        return float(error <= item["tolerance"])
    return float(error <= item["tolerance"] * abs(float(item["answer"])))


@scorer(metrics=[mean()])
def riskcalc_match() -> Scorer:
    """W4-5: the locked parser against the item record carried in the target."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        value = riskcalc_value(completion, json.loads(target.text))
        try:
            answers = answer_set(completion)
        except ValueError:
            answers = set()
        return _outcome_score(value, completion, answers)

    return score


def _w4_answers(completion: str) -> list[str] | None:
    """The answers of a W4 reply, white space removed and casefolded; None if empty."""
    answers = sorted(
        {"".join(a.split()).casefold() for a in w4_answer_strings(completion)}
    )
    return answers or None


def _locus(text: str) -> tuple[str, str, int, int, str] | None:
    m = re.fullmatch(r"([^|]*)\|(chr\w+):(\d+)-(\d+)\|([+-])", text)
    if not m:
        return None
    a, b = int(m.group(3)), int(m.group(4))
    return m.group(1), m.group(2).casefold(), min(a, b), max(a, b), m.group(5)


def w4_value(family: str, completion: str, target: str) -> float:
    """Exact W4 item score (docs/prereg/W4-1, W4-2); anything unparsed scores 0."""
    got = _w4_answers(completion)
    if not got:
        return 0.0
    if family == "liftover":
        return float(got == ["".join(target.split()).casefold()])
    if family == "hgvs":
        return float(
            got == sorted("".join(t.split()).casefold() for t in json.loads(target))
        )
    if family == "pcr":
        key = json.loads(target)
        return float(
            got == sorted([f"products={key['products']}", f"flaw={key['flaw']}"])
        )
    if family == "blat":
        item = json.loads(target)
        parsed = [_locus(a) for a in got]
        loci = [x for x in parsed if x is not None]
        if len(loci) != len(parsed):
            return 0.0
        want = [
            (e["chrom"].casefold(), e["start"], e["end"], e["strand"])
            for e in item["expected_loci"]
        ]

        def hit(x: tuple, w: tuple) -> bool:
            return x[1] == w[0] and x[2] <= w[2] and w[1] <= x[3] and x[4] == w[3]

        every_expected = all(any(hit(x, w) for x in loci) for w in want)
        no_extra = all(any(hit(x, w) for w in want) for x in loci)
        gene_ok = item["trap"] or all(x[0] == item["gene"].casefold() for x in loci)
        return float(every_expected and no_extra and gene_ok)
    raise ValueError(f"unknown W4 family {family!r}")


def w4_match(family: str) -> Scorer:
    """Inspect scorer for a W4 family scored by ``w4_value``."""

    @scorer(name=f"w4_{family}_match", metrics=[mean()])
    def _factory() -> Scorer:
        async def score(state: TaskState, target: Target) -> Score:
            completion = state.output.completion
            value = w4_value(family, completion, target.text)
            return _outcome_score(value, completion, set(_w4_answers(completion) or []))

        return score

    return _factory()
