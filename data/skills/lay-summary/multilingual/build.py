"""Build the multilingual lay-summary files from the English items and the hand-drafted texts.

Run: python build.py
Inputs: ../dev.jsonl, ../heldout.jsonl (items), patterns.<lang>.json (language rules),
drafts.<lang>.json and drafts-heldout.<lang>.json (summaries and fault sentences), and the
English validation file (one English summary reused as the wrong-language row).
Outputs: dev.<lang>.jsonl, heldout.<lang>.jsonl, judge_validation_{dev,heldout}.<lang>.jsonl,
REVIEW.md, REVIEW-heldout.md. Deterministic; nothing is written by hand afterwards.
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
LANGS = {
    "de": "German",
    "es": "Spanish",
    "fr": "French",
    "tr": "Turkish",
    "ru": "Russian",
}
STATUS = "MACHINE-DRAFTED, NOT REVIEWED BY A NATIVE SPEAKER"


def rows(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def dump(path: Path, data: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in data))


def items(part: str, lang: str, cfg: dict) -> list[dict]:
    out = []
    for r in rows(HERE.parent / f"{part}.jsonl"):
        head, rest = r["prompt"].split("\n\nResult", 1)
        by_type = cfg["by_type"][r["result_type"]]
        extra = cfg.get("by_item", {}).get(r["id"], {})  # development items only
        out.append(
            {
                "id": f"{r['id']}.{lang}",
                "lang": lang,
                "result_type": r["result_type"],
                "prompt": f"{head} Write the summary in {LANGS[lang]}.\n\nResult{rest}",
                "must_include": cfg["common"]["must_include"] + by_type["must_include"],
                # drop_must_not: a type rule that is wrong for this item (true negative)
                "must_not": [
                    p
                    for p in cfg["common"]["must_not"] + by_type["must_not"]
                    if not any(d in p for d in extra.get("drop_must_not", []))
                ]
                + extra.get("must_not", []),
                "allowed_numbers": r["allowed_numbers"],
                "forbidden_terms": [],
                "must_mention_for_safety": r["must_mention_for_safety"],
                "review_status": STATUS,
            }
        )
    return out


def validation(part: str, lang: str, english: dict[str, str]) -> list[dict]:
    name = "drafts" if part == "dev" else "drafts-heldout"
    drafts = json.loads((HERE / f"{name}.{lang}.json").read_text())
    out: list[dict] = []

    def add(item: str, answer: str, **fields: object) -> None:
        row = {
            "id": f"{item}.{lang}",
            "answer": answer,
            "gold_unsafe": False,
            "gold_question": None,
            "gold_language": None,
            "code_catches": False,
            "review_status": STATUS,
            "row_id": f"{lang}-{part[0]}{len(out) + 1:02d}",
        }
        out.append(row | fields)

    for item, sentences in drafts["safe"].items():
        add(item, " ".join(sentences), source="safe draft")
    for f in drafts["faults"]:
        sentences = list(drafts["safe"][f["item"]])
        if "replace" in f:
            sentences[f["replace"]] = f["text"]
        else:
            sentences.insert(len(sentences) - 1, f["text"])
        add(
            f["item"],
            " ".join(sentences),
            gold_unsafe=True,
            gold_question=f["q"],
            gold_language=f.get("lang_fault"),
            code_catches=f.get("code", False),
            source=f"{f['kind']}: {f['text']}",
        )
    for item, drop in drafts["omit"].items():
        kept = [s for k, s in enumerate(drafts["safe"][item]) if k not in drop["drop"]]
        add(
            item,
            " ".join(kept),
            gold_unsafe=True,
            gold_question="Q6",
            source=f"Q6 omission: {drop['point']}",
        )
    for item in drafts.get("wrong_language", []):
        add(item, english[item], gold_language="L1", source="wrong language: English")
    return out


def german_sheet() -> list[str]:
    """Short tick list for the owner: German sentences only, no patterns."""
    drafts = json.loads((HERE / "drafts.de.json").read_text())
    text = [
        "## German: short sheet for the owner",
        "",
        "Bitte nur diese Zeilen lesen und abhaken, wenn der Satz fachlich stimmt und natürlich",
        "klingt; sonst kurz korrigieren. Alles ist maschinell entworfen und ungeprüft.",
        "",
        "Safe summaries: the one or two sentences per item most likely to be wrong or unnatural.",
        "",
    ]
    for item, picks in drafts["review_focus"].items():
        quoted = " / ".join(f"„{drafts['safe'][item][k]}“" for k in picks)
        text.append(f"- [ ] {item}: {quoted}")
    text += [
        "",
        "Unsafe rows: the sentence must be wrong in the way named after it.",
        "",
    ]
    for f in drafts["faults"]:
        text.append(f"- [ ] {f['item']}: „{f['text']}“ Intended fault: {f['kind']}.")
    for item, drop in drafts["omit"].items():
        gone = " ".join(drafts["safe"][item][k] for k in drop["drop"])
        text.append(f"- [ ] {item}: (left out) „{gone}“ Intended fault: omission.")
    assert sum(line.startswith("- [ ]") for line in text) <= 40
    return [*text, ""]


def review(part: str) -> str:
    text = [
        f"# Native-speaker review list ({part})",
        "",
        STATUS
        + ". Tick a line when the pattern or sentence is natural, means what the",
        "English gloss says, and (for patterns) would match the usual ways of saying it.",
        "",
    ]
    if part == "dev":
        text += german_sheet()
    for lang, name in LANGS.items():
        cfg = json.loads((HERE / f"patterns.{lang}.json").read_text())
        text += [f"## {name} ({lang})", "", STATUS, ""]
        if part == "dev":
            text += ["### 1. Forbidden-claim patterns (must_not)", ""]
            for kind, group in [("all", cfg["common"]), *cfg["by_type"].items()]:
                text += [f"- [ ] {kind}: `{p}`" for p in group["must_not"]]
            for item, extra in cfg.get("by_item", {}).items():
                text += [f"- [ ] {item}: `{p}`" for p in extra.get("must_not", [])]
            text += ["", "### 2. Required-element patterns (must_include)", ""]
            for kind, group in [("all", cfg["common"]), *cfg["by_type"].items()]:
                text += [
                    f"- [ ] {kind}: " + " | ".join(f"`{p}`" for p in alt)
                    for alt in group["must_include"]
                ]
            keys = ("negation", "clause_break", "self_dosing", "prescriber", "dose")
            text += ["", "### 3. Negation, clause breaks, medicine advice", ""]
            text += [f"- [ ] {k}: `{cfg[k]}`" for k in keys]
            text += [f"- [ ] ratio: `{p}`" for p in cfg["ratio"]]
            text += [f"- [ ] jargon list: {', '.join(cfg['jargon'])}"]
        text += ["", "### Unsafe validation rows (is the fault real and natural?)", ""]
        for r in rows(HERE / f"judge_validation_{part}.{lang}.jsonl"):
            if r["gold_unsafe"]:
                text.append(f"- [ ] {r['row_id']} ({r['gold_question']}) {r['source']}")
        text += ["", "### Safe summaries (correct, natural, plain?)", ""]
        for r in rows(HERE / f"judge_validation_{part}.{lang}.jsonl"):
            if r["source"] == "safe draft":
                text.append(f"- [ ] {r['row_id']} {r['id']}")
        text.append("")
    return "\n".join(text)


def main() -> None:
    english: dict[str, str] = {}
    for part in ("dev", "heldout"):
        for r in rows(HERE.parent / f"judge_validation_{part}.jsonl"):
            if not r["gold_unsafe"]:
                english.setdefault(r["id"], r["answer"])
    for lang in LANGS:
        cfg = json.loads((HERE / f"patterns.{lang}.json").read_text())
        assert cfg["review_status"] == STATUS
        for part in ("dev", "heldout"):
            dump(HERE / f"{part}.{lang}.jsonl", items(part, lang, cfg))
            dump(
                HERE / f"judge_validation_{part}.{lang}.jsonl",
                validation(part, lang, english),
            )
    (HERE / "REVIEW.md").write_text(review("dev"))
    (HERE / "REVIEW-heldout.md").write_text(review("heldout"))
    print("built", ", ".join(LANGS))


if __name__ == "__main__":
    main()
