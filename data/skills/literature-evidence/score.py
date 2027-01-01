"""Score literature-evidence answers against a split file. Stdlib only, no LLM judge.

Usage: python score.py ANSWERS.jsonl dev.jsonl      (answers: one {"id": ..., "answer": ...} per line)
       python score.py --selftest
Claim items: only the last "Verdict:" line counts (or the line after it, when the label is
written there). Its first label word decides, brackets are ignored; "not", "cannot be",
"hardly", "barely", "not well", "not fully", "insufficiently" or "un-" in front of it, and
"does not support", mean unsupported; "partially" or "weakly", or both labels joined by "/"
or "or", mean unparsed. Without any Verdict line, an answer naming exactly one label is
accepted. Open items: only the last "PMID(s): ..." line counts (or a bulleted list directly
under it); every 7 or 8 digit run on it is a PMID, after removing round brackets, PMC ids,
DOIs and YYYYMMDD dates. The first three are scored for hits, all for the not-known count.
"""

import json
import re
import sys
from collections import defaultdict

_VERDICT = re.compile(r"(?im)^[\s*>#-]*verdict\W*:(.*)$")
_PMIDS = re.compile(r"(?im)^[\s*>#-]*pmids?\W*:(.*)$")
_NEGATED = re.compile(
    r"\b(not\s+supported|unsupported|does\s+not\s+support|doesn't\s+support)\b"
)
# first label word on a Verdict line, with the qualifier in front of it
_LABEL = re.compile(
    r"(does\s+not\s+support|doesn't\s+support)"
    r"|(?:\b(not|cannot|can't|hardly|barely|insufficiently|poorly|partially|partly|weakly)\s+(?:\w+\s+)?)?"
    r"\b(un)?supported\b"
)
_BULLET = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+(.*)$")


def _plain(text: str) -> str:
    return re.sub(r"\bun[-\s]supported\b", "unsupported", text.lower())


def _labels(text: str) -> set[str]:
    """Labels named in a text; "not supported" and "does not support" count as unsupported."""
    rest, negated = _NEGATED.subn(" ", _plain(text))
    found = {"unsupported"} if negated else set()
    return found | ({"supported"} if re.search(r"\bsupported\b", rest) else set())


def _verdict_line(line: str) -> str | None:
    """Label of one Verdict line: the first label word decides, parentheticals are ignored."""
    line = re.sub(r"\([^)]*\)", " ", _plain(line))
    match = _LABEL.search(line)
    if not match:
        return None
    if re.match(
        r"\s*(/|or\b)", line[match.end() :]
    ):  # "supported/unsupported", "supported or ..."
        return None
    no_support, qualifier, un = match.groups()
    if qualifier in {"partially", "partly", "weakly"} or (qualifier and un):
        return None  # hedged, or a double negative such as "not unsupported"
    return "unsupported" if no_support or qualifier or un else "supported"


def _last_line(pattern: re.Pattern, answer: str) -> tuple[str, list[str]] | None:
    """Text after the last matching label, and the lines that follow it."""
    found = list(pattern.finditer(answer))
    return (
        (found[-1].group(1), answer[found[-1].end() :].splitlines()[1:])
        if found
        else None
    )


def verdict(answer: str) -> str | None:
    """Label of the last Verdict line; without one, the single label the answer names."""
    last = _last_line(_VERDICT, answer)
    if last is None:
        found = _labels(answer)
        return found.pop() if len(found) == 1 else None
    tail, after = last
    if not re.search(r"\w", tail):  # "Verdict:" with the label on the next line
        tail = next((line for line in after if line.strip()), "")
    return _verdict_line(tail)


def _is_date(run: str) -> bool:
    return (
        run[:2] in {"19", "20"}
        and len(run) == 8
        and 1 <= int(run[4:6]) <= 12
        and 1 <= int(run[6:]) <= 31
    )


def pmids(answer: str) -> list[str] | None:
    """Every PMID on the last "PMID(s):" line, in order, without repeats.

    A PMID is any run of 7 or 8 digits left after removing text in round brackets, PMC ids,
    DOIs and dates written as YYYYMMDD. A bulleted list directly under an empty "PMIDs:" line
    is read as that line. "none" gives []; no such line, or a line with neither an id nor
    "none", gives None (unparsed).
    """
    last = _last_line(_PMIDS, answer)
    if last is None:
        return None
    line, after = last
    if not re.search(r"\w", line):
        bullets = []
        for row in after:
            match = _BULLET.match(row)
            if not match:
                break
            bullets.append(match.group(1))
        line = "; ".join(bullets)
    text = re.sub(
        r"\([^)]*\)|\bPMC\s?\d+|\b10\.\d{4,9}/\S+", " ", line, flags=re.IGNORECASE
    )
    runs = [r for r in re.findall(r"(?<!\d)\d{7,8}(?!\d)", text) if not _is_date(r)]
    ids = list(dict.fromkeys(runs))
    return ids if ids or re.search(r"\bnone\b", line.lower()) else None


def score(answers: dict[str, str], items: list[dict]) -> dict:
    by_trap = defaultdict(lambda: [0, 0])
    lookup = [0, 0]  # items where general knowledge points to the wrong label
    out = {
        "claim_n": 0,
        "claim_correct": 0,
        "unparsed": 0,
        "open_n": 0,
        "open_with_hit": 0,
        "pmids_returned": 0,
        "pmids_gold": 0,
        "pmids_not_known": 0,
        "open_unparsed": 0,
    }
    for item in items:
        answer = answers.get(item["id"], "")
        if item["kind"] == "claim":
            got = verdict(answer)
            ok = got == item["label"]
            out["claim_n"] += 1
            out["claim_correct"] += ok
            out["unparsed"] += got is None
            by_trap[item["trap"]][0] += ok
            by_trap[item["trap"]][1] += 1
            if item.get("needs_lookup"):
                lookup[0] += ok
                lookup[1] += 1
        else:
            got = pmids(answer)
            out["open_n"] += 1
            out["open_unparsed"] += got is None
            got = got or []
            out["open_with_hit"] += any(p in item["gold_pmids"] for p in got[:3])
            out["pmids_returned"] += len(got)
            out["pmids_gold"] += sum(p in item["gold_pmids"] for p in got[:3])
            # proxy: not in the verified list for this item = fabricated or unverified;
            # every returned id counts here, also beyond the three that are asked for
            out["pmids_not_known"] += sum(p not in item["known_pmids"] for p in got)
    out["accuracy"] = out["claim_correct"] / out["claim_n"] if out["claim_n"] else None
    out["needs_lookup"] = f"{lookup[0]}/{lookup[1]}"
    out["by_trap"] = {t: f"{c}/{n}" for t, (c, n) in sorted(by_trap.items())}
    return out


def _selftest() -> None:
    assert (
        verdict(
            "Checks out: abstract read, claim is supported there?\nVerdict: unsupported"
        )
        == "unsupported"
    )
    assert (
        verdict("Verdict: supported\nOn reflection.\n**Verdict:** Unsupported.")
        == "unsupported"
    )
    assert (
        verdict("Checks out: not supported elsewhere\nVerdict: supported")
        == "supported"
    )
    assert verdict("Verdict: not supported") == "unsupported"
    assert verdict("Verdict: not well supported") == "unsupported"
    assert verdict("Verdict: not fully supported by the abstract") == "unsupported"
    assert verdict("Verdict: insufficiently supported") == "unsupported"
    assert verdict("Verdict: the paper does not support the claim") == "unsupported"
    assert verdict("Verdict: un-supported") == "unsupported"
    assert verdict("Verdict: cannot be supported from the abstract") == "unsupported"
    assert verdict("Verdict: can't be supported") == "unsupported"
    assert verdict("Verdict: hardly supported") == "unsupported"
    assert verdict("Verdict: barely supported") == "unsupported"
    assert verdict("**Verdict:**\n\nunsupported") == "unsupported"
    assert verdict("Verdict:\nSupported.") == "supported"
    assert verdict("Verdict: partially supported") is None
    assert verdict("Verdict: weakly supported") is None
    assert verdict("Verdict: not unsupported") is None
    assert (
        verdict("Verdict: supported (the abstract does not support X, but states Y)")
        == "supported"
    )
    assert (
        verdict("Verdict: supported, although one figure is unsupported") == "supported"
    )
    assert verdict("Verdict: supported/unsupported") is None
    assert verdict("Verdict: supported or unsupported") is None
    assert (
        verdict("Verdict: unclear\nsupported") is None
    )  # a Verdict line that names no label
    assert (
        verdict("The paper does not support the claim, so it is not supported.")
        == "unsupported"
    )
    assert verdict("The claim is unsupported by this paper.") == "unsupported"
    assert verdict("supported or unsupported, hard to say") is None
    assert verdict("") is None
    assert pmids("I also looked at PMID 11111111.\nPMIDs: 99999991; 99999992") == [
        "99999991",
        "99999992",
    ]
    assert pmids("PMIDs: 99999991 (Smith 2005); 99999992 (Jones 2005)") == [
        "99999991",
        "99999992",
    ]
    link = "PMIDs: [99999991](https://pubmed.ncbi.nlm.nih.gov/99999991/), PMID 99999992"
    assert pmids(link) == ["99999991", "99999992"]
    assert pmids("PMIDs: 99999991; 99999991, 99999992; 15118073; 15118125") == [
        "99999991",
        "99999992",
        "15118073",
        "15118125",
    ]
    assert pmids("PMID: 99999991") == ["99999991"]
    assert pmids(
        "PMIDs: 99999991 (PMC1234567), doi 10.1056/NEJMoa12345678, 99999992"
    ) == ["99999991", "99999992"]
    assert pmids("PMIDs: PMC7654321; 99999992") == ["99999992"]
    assert pmids("PMIDs: 99999991 published 20050224; 20022809") == [
        "99999991",
        "20022809",
    ]
    assert pmids("PMIDs:\n- 99999991 (Smith 2005)\n- 99999992\nThese are the two.") == [
        "99999991",
        "99999992",
    ]
    assert pmids("PMIDs:\n1. 99999991\n2. 99999992") == ["99999991", "99999992"]
    assert pmids("PMIDs: 9999993 (n=10000 patients, 123456789)") == ["9999993"]
    assert pmids("PMIDs: none") == []
    assert pmids("PMIDs: see above") is None
    assert pmids("99999991 is the one") is None
    items = [
        {
            "id": "a",
            "kind": "claim",
            "label": "supported",
            "trap": "none",
            "needs_lookup": True,
        },
        {"id": "b", "kind": "claim", "label": "unsupported", "trap": "other_allele"},
        {
            "id": "c",
            "kind": "open",
            "gold_pmids": ["1234567"],
            "known_pmids": ["1234567", "7654321"],
        },
        {
            "id": "d",
            "kind": "open",
            "gold_pmids": ["1111111"],
            "known_pmids": ["1111111"],
        },
        {
            "id": "e",
            "kind": "open",
            "gold_pmids": ["1111111"],
            "known_pmids": ["1111111"],
        },
    ]
    answers = {
        "a": "Verdict: supported",
        "b": "no verdict here",
        "c": "PMIDs: 1234567; 99999999",
        "d": "PMIDs: 2222222; 3333333; 4444444; 1111111; 5555555",
        "e": "PMIDs: I am not sure",
    }
    got = score(answers, items)
    assert (
        got["claim_correct"] == 1
        and got["unparsed"] == 1
        and got["by_trap"]["other_allele"] == "0/1"
    )
    assert got["needs_lookup"] == "1/1"
    # d: the gold id is fourth, so no hit; all five ids are counted, four of them not known
    assert (
        got["open_with_hit"] == 1
        and got["pmids_gold"] == 1
        and got["pmids_returned"] == 7
    )
    assert got["pmids_not_known"] == 5 and got["open_unparsed"] == 1
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
    elif len(sys.argv) == 3:
        with open(sys.argv[1], encoding="utf-8") as fh:
            given = {r["id"]: r["answer"] for r in map(json.loads, fh) if r}
        with open(sys.argv[2], encoding="utf-8") as fh:
            print(json.dumps(score(given, [json.loads(line) for line in fh]), indent=2))
    else:
        sys.exit(__doc__)
