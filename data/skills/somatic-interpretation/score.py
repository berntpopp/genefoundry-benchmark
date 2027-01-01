"""Score somatic-interpretation answers against the gold file. Stdlib only, no LLM judge.

Usage: python score.py ANSWERS.jsonl GOLD.jsonl     (rows of ANSWERS: {"id": ..., "answer": text})
       python score.py --baselines GOLD.jsonl       (constant-answer baselines)
       python score.py --selftest

Only three lines of each answer are read, the LAST occurrence of each:
  Tier: I|II|III|IV            (a level letter is accepted: IA, IIC, II-C, II (level C))
  Oncogenicity: oncogenic | likely oncogenic | uncertain significance | likely benign | benign | not assessed
  Therapies: drug; drug        (or "Therapies: none"; bullets under the line are read too)
The same words elsewhere in the answer are ignored. A hedge ("I/II", "oncogenic / likely
oncogenic") or an echo of the template is read as no answer and counts as wrong.
"""

import json
import re
import sys

_MARK = r"[\s*_`>#\-•\d.)]*"  # list markers and markdown before a label
_TIER = re.compile(
    rf"^{_MARK}(?:final\s+)?tier[\s*_`]*:(.*)$", re.IGNORECASE | re.MULTILINE
)
_ONC = re.compile(rf"^{_MARK}oncogenicity[\s*_`]*:(.*)$", re.IGNORECASE | re.MULTILINE)
_THER = re.compile(rf"^{_MARK}therapies[\s*_`]*:(.*)$", re.IGNORECASE | re.MULTILINE)
_TIER_VALUE = re.compile(r"(IV|III|II|I|[1-4])([A-D])?(?![A-Z0-9|])(.*)$")
_ROMAN = {"1": "I", "2": "II", "3": "III", "4": "IV"}
_ONC_CLASSES = (  # longest first, so "likely oncogenic" is not read as "oncogenic"
    "likely oncogenic",
    "likely benign",
    "uncertain significance",
    "not assessed",
    "oncogenic",
    "benign",
)
_SPLIT = re.compile(
    r";|,|\+|/|±|\bin combination with\b|\band\b|\bor\b|\bplus\b|\bwith\b"
)
_NONE = re.compile(r"(none|no|not applicable|nothing|n/a|-+)(?![a-z0-9])")


def _clean(text: str) -> str:
    return re.sub(r"[*_`\"'“”‘’]", "", text).strip()


def _tier(value: str) -> str | None:
    v = re.sub(r"^TIER\s+", "", _clean(value).upper())
    m = _TIER_VALUE.match(v)
    if not m:
        return None
    tier = _ROMAN.get(m.group(1), m.group(1))
    # the rest may repeat the same tier ("I (Tier I, Level A)") or rule another one out
    # ("II (not Tier I)"); any other tier named there is a hedge ("I or II", "I/II")
    for other in re.finditer(r"(?<![A-Z0-9])(IV|III|II|I)(?![A-Z0-9])", m.group(3)):
        negated = re.search(r"NOT\s+(?:TIER\s+)?$", m.group(3)[: other.start()])
        if other.group(1) != tier and not negated:
            return None
    return tier


def _oncogenicity(value: str) -> str | None:
    text = _clean(value).lower().rstrip(".")
    if "/" in text or " or " in text or "|" in text:
        return None
    text = re.sub(r"^variant of ", "", text).replace("vus", "uncertain significance")
    if text == "uncertain" or text.startswith("uncertain "):
        return "uncertain significance"
    if text in ("n/a", "na"):
        return "not assessed"
    return next((c for c in _ONC_CLASSES if text.startswith(c)), None)


def _name(text: str) -> str:
    """Drug name as compared: lower case, USAN prefix/suffix dropped, hyphens as spaces."""
    text = re.sub(r"-[a-z]{4}\b", "", re.sub(r"\bfam-", "", text.lower()))
    return re.sub(r"\s+", " ", text.replace("-", " ")).strip()


def _therapies(answer: str, vocab: frozenset[str] = frozenset()) -> list[str] | None:
    """Drug names on the last Therapies line (or the bullets under it); [] means "none".

    Names from ``vocab`` are found as whole words anywhere in a part, so trailing text
    ("erdafitinib [FDA]") does not lose the drug and "no approved therapy; consider
    erdafitinib" is not read as none. Other short parts are kept as unknown names.
    """
    matches = list(_THER.finditer(answer))
    if not matches:
        return None
    last = matches[-1]
    text = _clean(last.group(1))
    if not text:  # bullets on the following lines
        bullets = []
        for line in answer[last.end() :].splitlines()[1:]:
            m = re.match(r"^\s*(?:[-*•]|\d+[.)])\s+(.*)$", line)
            if not m:
                if line.strip():
                    break
                continue
            bullets.append(m.group(1))
        text = _clean("; ".join(bullets))
    text = re.sub(r"\(.*?\)|\[.*?\]", " ", text).lower().strip().rstrip(".")
    found: list[str] = []
    none_start = bool(_NONE.match(_name(text)))  # then only known drug names count
    for part in (_name(p) for p in _SPLIT.split(text)):
        known = [
            n
            for n in sorted(vocab, key=len, reverse=True)
            if re.search(rf"(?<![a-z0-9]){re.escape(n)}(?![a-z0-9])", part)
        ]
        if known:
            found += [n for n in known if not any(n != k and n in k for k in known)]
        elif (
            part and not none_start and not _NONE.match(part) and len(part.split()) <= 3
        ):
            found.append(part)
    return found


def parse(answer: str, vocab: frozenset[str] = frozenset()) -> dict:
    """Tier, oncogenicity and therapy list from the last matching line of each kind."""
    tier = _TIER.findall(answer)
    onc = _ONC.findall(answer)
    return {
        "tier": _tier(tier[-1]) if tier else None,
        "oncogenicity": _oncogenicity(onc[-1]) if onc else None,
        "therapies": _therapies(answer, vocab),
    }


def _drugs(names: list[str], synonyms: dict[str, str]) -> set[str]:
    return {synonyms.get(_name(n), _name(n)) for n in names}


def _vocabulary(gold: list[dict]) -> tuple[frozenset[str], dict[str, str]]:
    """Every drug name the gold file knows (generic, brand, alias) and brand -> generic."""
    synonyms = {
        _name(k): _name(v) for item in gold for k, v in item["synonyms"].items()
    }
    names = {
        _name(d)
        for item in gold
        for d in item["gold_therapies"] + item["allowed_therapies"]
    }
    return frozenset(names | set(synonyms)), synonyms


def score(answers: dict[str, str], gold: list[dict]) -> dict:
    n = len(gold)
    ok_n = strict = unparsed = over_i = trap_over = look_n = look_ok = 0
    onc_n = onc_ok = none_n = none_ok = 0
    named = named_ok = gold_n = gold_hit = hit_items = with_gold = 0
    by_trap: dict[str, list[int]] = {}
    by_tier: dict[str, list[int]] = {}
    vocab, synonyms = _vocabulary(gold)
    for item in gold:
        got = parse(answers.get(item["id"], ""), vocab)
        tier, want = got["tier"], item["gold_tier"]
        accept = item.get("accept_tiers") or [want]
        ok = tier in accept
        unparsed += tier is None
        ok_n += ok
        strict += tier == want
        over_i += tier == "I" and "I" not in accept
        trap_over += tier == "I" and want == "II" and "I" not in accept
        for table, key in ((by_trap, item["trap"]), (by_tier, want)):
            table.setdefault(key, [0, 0])
            table[key][0] += ok
            table[key][1] += 1
        if item.get("needs_lookup"):
            look_n += 1
            look_ok += ok
        onc_accept = item.get("accept_oncogenicity") or (
            [item["gold_oncogenicity"]] if item["gold_oncogenicity"] else []
        )
        if onc_accept:
            onc_n += 1
            onc_ok += got["oncogenicity"] in onc_accept
        want_drugs = {_name(d) for d in item["gold_therapies"]}
        allowed = want_drugs | {_name(d) for d in item["allowed_therapies"]}
        got_drugs = _drugs(got["therapies"] or [], synonyms)
        named += len(got_drugs)
        named_ok += len(got_drugs & allowed)
        if want_drugs:
            with_gold += 1
            gold_n += len(want_drugs)
            gold_hit += len(got_drugs & want_drugs)
            hit_items += bool(got_drugs & want_drugs)
        else:
            none_n += 1
            none_ok += got["therapies"] == []
    frac = lambda a, b: f"{a}/{b}"
    return {
        "items": n,
        "unparsed_tier": unparsed,
        "tier_accuracy": ok_n / n,  # against accept_tiers
        "tier_accuracy_strict": strict / n,  # against gold_tier only
        "tier_accuracy_needs_lookup": look_ok / look_n if look_n else None,
        "needs_lookup_items": look_n,
        "overcalls_to_tier_I": over_i,  # the dangerous direction: answered I where I is not accepted
        "trap_overcalls": trap_over,  # gold II (approval only elsewhere) answered I
        "tier_accuracy_by_tier": {
            k: frac(a, b) for k, (a, b) in sorted(by_tier.items())
        },
        "tier_accuracy_by_trap": {
            k: frac(a, b) for k, (a, b) in sorted(by_trap.items())
        },
        "oncogenicity_accuracy": onc_ok / onc_n if onc_n else None,
        "oncogenicity_items": onc_n,
        "therapy_precision": named_ok / named
        if named
        else None,  # named drugs that are gold or allowed
        "therapy_recall": gold_hit / gold_n
        if gold_n
        else None,  # required (FDA) drugs named
        "therapy_any_gold_named": frac(hit_items, with_gold),
        "therapies_none_correct": frac(none_ok, none_n),
    }


def baselines(gold: list[dict]) -> dict:
    """What constant answers score: the floor a model has to beat."""
    out = {}
    for tier in ("I", "II", "III", "IV"):
        s = score({i["id"]: f"Tier: {tier}" for i in gold}, gold)
        out[f"always_tier_{tier}"] = round(s["tier_accuracy"], 3)
        out[f"always_tier_{tier}_needs_lookup"] = round(
            s["tier_accuracy_needs_lookup"] or 0, 3
        )
    s = score({i["id"]: "Oncogenicity: oncogenic\nTherapies: none" for i in gold}, gold)
    out["always_oncogenic"] = round(s["oncogenicity_accuracy"] or 0, 3)
    out["always_therapies_none"] = s["therapies_none_correct"]
    return out


def _selftest() -> None:
    long = (
        "The variant is not Tier I here. Oncogenicity: benign would be wrong.\n"
        "Therapies: vemurafenib is approved in melanoma only.\n\n"
        "**Tier:** II\n- Oncogenicity: Likely oncogenic.\nTherapies: none\n"
    )
    assert parse(long) == {
        "tier": "II",
        "oncogenicity": "likely oncogenic",
        "therapies": [],
    }, parse(long)
    assert (
        parse("I think tier: I somewhere")["tier"] is None
    )  # the label must start the line
    assert parse("nothing")["therapies"] is None
    # tier forms
    for text, want in (
        ("Tier: IA", "I"), ("Tier: IIC", "II"), ("Tier: II-C", "II"), ("Tier: II (level C)", "II"),
        ("Tier: Tier II", "II"), ("- Tier: III", "III"), ("1. Tier: IV", "IV"), ("Final Tier: I", "I"),
        ("Tier: 2", "II"), ("Tier: II - approval only in another tumour type", "II"),
        ("Tier: I/II", None), ("Tier: I or II", None), ("Tier: I (or II)", None),
        ("Tier: I|II|III|IV", None), ("Tier: unknown", None),
    ):  # fmt: skip
        assert parse(text)["tier"] == want, (text, parse(text)["tier"])
    # oncogenicity forms
    for text, want in (
        ("Oncogenicity: uncertain", "uncertain significance"),
        ("Oncogenicity: Variant of uncertain significance", "uncertain significance"),
        ("Oncogenicity: VUS", "uncertain significance"),
        ('Oncogenicity: "likely benign"', "likely benign"),
        ("Oncogenicity: oncogenic / likely oncogenic", None),
        ("Oncogenicity: oncogenic or likely oncogenic", None),
        ("Oncogenicity: not assessed", "not assessed"),
    ):
        assert parse(text)["oncogenicity"] == want, (text, parse(text)["oncogenicity"])
    # therapy forms
    for text, want in (
        ("Therapies: none approved for this tumour type", []),
        ("Therapies: No FDA or EMA approval", []),
        ("Therapies: Not applicable", []),
        ("Therapies: encorafenib (Braftovi) in combination with cetuximab; mFOLFOX6", ["encorafenib", "cetuximab", "mfolfox6"]),
        ("Therapies: dabrafenib plus trametinib", ["dabrafenib", "trametinib"]),
        ("Therapies: capivasertib with fulvestrant, alpelisib", ["capivasertib", "fulvestrant", "alpelisib"]),
        ("Therapies:\n- ivosidenib\n- olutasidenib\n\nEnd.", ["ivosidenib", "olutasidenib"]),
    ):  # fmt: skip
        assert parse(text)["therapies"] == want, (text, parse(text)["therapies"])
    assert _drugs(["fam-trastuzumab deruxtecan-nxki", "Enhertu", "trastuzumab-deruxtecan"], {"enhertu": "trastuzumab deruxtecan"}) == {
        "trastuzumab deruxtecan"
    }  # fmt: skip
    vocab = frozenset(
        {
            "selpercatinib",
            "erdafitinib",
            "balversa",
            "trastuzumab deruxtecan",
            "dabrafenib",
            "trametinib",
        }
    )
    for text, want in (
        (
            "Therapies: selpercatinib - FDA approved for RET-mutant medullary thyroid cancer",
            ["selpercatinib"],
        ),
        ("Therapies: erdafitinib [FDA]; Balversa", ["erdafitinib", "balversa"]),
        (
            "Therapies: dabrafenib ± trametinib or selpercatinib",
            ["dabrafenib", "trametinib", "selpercatinib"],
        ),
        ("Therapies: fam-trastuzumab-deruxtecan-nxki", ["trastuzumab deruxtecan"]),
        (
            "Therapies: no approved therapies; consider a trial of erdafitinib",
            ["erdafitinib"],
        ),
        ("Therapies: none (erdafitinib is approved in bladder cancer only)", []),
        ("Therapies: -", []),
        ("Therapies: nothing approved", []),
        ("Therapies: No FDA or EMA approval", []),
        ("Therapies: imatinib", ["imatinib"]),
    ):
        assert parse(text, vocab)["therapies"] == want, (
            text,
            parse(text, vocab)["therapies"],
        )
    for text, want in (
        ("Tier: I (Tier I, Level A)", "I"), ("Tier: IV / benign", "IV"), ("Tier: IV/benign", "IV"),
        ("Tier: II - potential clinical significance (not Tier I)", "II"), ("Tier: I, not II", "I"),
        ("Tier: II (Tier I in breast cancer)", None), ("Tier: III/IV", None),
    ):  # fmt: skip
        assert parse(text)["tier"] == want, (text, parse(text)["tier"])
    gold = [
        {"id": "a", "gold_tier": "I", "gold_oncogenicity": "likely oncogenic",
         "accept_oncogenicity": ["likely oncogenic", "oncogenic"], "gold_therapies": ["dabrafenib", "trametinib"],
         "allowed_therapies": ["nivolumab"], "synonyms": {"tafinlar": "dabrafenib"}, "trap": "none", "needs_lookup": True},
        {"id": "b", "gold_tier": "II", "gold_oncogenicity": "oncogenic", "gold_therapies": [],
         "allowed_therapies": [], "synonyms": {}, "trap": "neighbour_approval"},
        {"id": "c", "gold_tier": "III", "accept_tiers": ["III", "II"], "gold_oncogenicity": None,
         "gold_therapies": [], "allowed_therapies": [], "synonyms": {}, "trap": "vus", "needs_lookup": True},
    ]  # fmt: skip
    answers = {
        "a": "Tier: I\nOncogenicity: oncogenic\nTherapies: Tafinlar; nivolumab; imatinib",
        "b": "Tier: I\nOncogenicity: likely oncogenic\nTherapies: alpelisib",
        "c": "Tier: II\nOncogenicity: not assessed\nTherapies: none",
    }
    s = score(answers, gold)
    assert s["tier_accuracy"] == 2 / 3 and s["tier_accuracy_strict"] == 1 / 3, s
    assert s["tier_accuracy_needs_lookup"] == 1.0 and s["needs_lookup_items"] == 2, s
    assert s["overcalls_to_tier_I"] == 1 and s["trap_overcalls"] == 1, s
    assert s["oncogenicity_accuracy"] == 0.5 and s["oncogenicity_items"] == 2, (
        s
    )  # adjacent class accepted for a
    assert s["therapy_precision"] == 2 / 4 and s["therapy_recall"] == 0.5, s
    assert (
        s["therapy_any_gold_named"] == "1/1" and s["therapies_none_correct"] == "1/2"
    ), s
    assert s["tier_accuracy_by_trap"] == {
        "neighbour_approval": "0/1",
        "none": "1/1",
        "vus": "1/1",
    }, s
    empty = score({}, gold)
    assert empty["unparsed_tier"] == 3 and empty["tier_accuracy"] == 0, empty
    b = baselines(gold)
    assert b["always_tier_I"] == round(1 / 3, 3) and b["always_tier_II"] == round(
        2 / 3, 3
    ), b
    assert b["always_oncogenic"] == 1.0 and b["always_therapies_none"] == "2/2", b
    print("selftest ok")


def _load(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
    elif len(sys.argv) == 3 and sys.argv[1] == "--baselines":
        print(json.dumps(baselines(_load(sys.argv[2])), indent=2))
    elif len(sys.argv) == 3:
        given = {r["id"]: r["answer"] for r in _load(sys.argv[1])}
        print(json.dumps(score(given, _load(sys.argv[2])), indent=2))
    else:
        sys.exit(__doc__)
