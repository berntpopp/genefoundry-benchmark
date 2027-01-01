"""Provenance check for GeneFoundry answers (docs/LOGBOOK.md 2026-11-25), totals only.

Per GeneFoundry sample with an answer:
- grounded: every key token of the parsed answer occurs in a data-tool result of that sample;
- traceable: grounded, and each token occurs in a result that carries a record identifier
  or a data-release field;
- cited: the final answer holds a record identifier that also occurs in a tool result;
- grounded_control: the answer against another item's tool results (chance level).
Prints shares per model and suite (all answered samples and correct ones); never an item.

Usage: python experiments/2026-11-20-final/provenance_check.py --split dev|heldout LOGDIR...
"""

import argparse
import glob
import re
from collections import defaultdict

from gfbench.analysis import _GRADES, item_split, primary_score
from gfbench.scorers import _answers  # the suites' own answer parse

# n counts answers with at least one fact; abstentions are left out.
# ponytail: a one-character answer (a chromosome number) is grounded by almost any result.
# search_tools and skill return the tool catalogue or instructions, not data
META_TOOLS = {"search_tools", "skill", "list_skills"}
RECORD_ID = re.compile(
    r"\b(?:hgnc|mondo|hp|omim|mim|orpha|ncbigene|pmid|go|uniprotkb):\s?\d+"
    r"|\bensg\d{11}|\bn[mp]_\d+|\brs\d+|\b(?:vcv|rcv|scv)\d+",
    re.IGNORECASE,
)
RELEASE = re.compile(
    r'"\w*(?:release|data_version|_version|retrieved_at|provenance)\w*"\s*:',
    re.IGNORECASE,
)
STOP = {
    "and",
    "or",
    "the",
    "of",
    "in",
    "on",
    "to",
    "a",
    "an",
    "is",
    "not",
    "no",
    "yes",
    "gene",
    "genes",
}


def tokens(answer: str) -> set[str]:
    return {
        t
        for t in re.findall(r"[a-z0-9][a-z0-9._-]*[a-z0-9]|[a-z0-9]", answer)
        if t not in STOP
    }


def has(token: str, text: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(token)}(?![a-z0-9])", text) is not None


def judge(completion: str, results: list[str]) -> dict[str, bool] | None:
    """Grounded / traceable / cited for one sample; None when the answer states no fact."""
    res = [" ".join(r.casefold().split()) for r in results]
    toks = (
        set().union(*(tokens(a) for a in _answers(completion)))
        if completion.strip()
        else set()
    )
    toks.discard("")
    if not toks:  # empty answer list: an abstention, nothing to ground
        return None
    grounded = all(any(has(t, r) for r in res) for t in toks)
    marked = [r for r in res if RECORD_ID.search(r) or RELEASE.search(r)]
    traceable = grounded and all(any(has(t, r) for r in marked) for t in toks)
    ids = {
        m.group(0).casefold().replace(" ", "") for m in RECORD_ID.finditer(completion)
    }
    cited = any(i in r.replace(" ", "") for i in ids for r in res)
    return {"grounded": grounded, "traceable": traceable, "cited": cited}


def main() -> None:
    from inspect_ai.event import ToolEvent
    from inspect_ai.log import read_eval_log

    p = argparse.ArgumentParser()
    p.add_argument("--split", required=True, choices=["dev", "heldout"])
    p.add_argument("logdirs", nargs="+")
    a = p.parse_args()
    tot: dict[tuple, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for d in a.logdirs:
        for f in sorted(glob.glob(f"{d}/*genefoundry*.eval")):
            log = read_eval_log(f)
            suite = (log.eval.metadata or {}).get("suite", log.eval.task)
            kept = []
            for s in log.samples or []:
                if (
                    s.error
                    or item_split(suite, s.id) != a.split
                    or not s.output.completion.strip()
                ):
                    continue
                results = [
                    str(e.result)
                    for e in s.events
                    if isinstance(e, ToolEvent)
                    and not e.error
                    and e.function not in META_TOOLS
                ]
                kept.append((s, results))
            for i, (s, results) in enumerate(kept):
                j = judge(s.output.completion, results)
                if j is None:
                    continue
                # control: the same answer against another item's tool results (chance level)
                other = next(
                    (r for x, r in kept[i + 1 :] + kept[:i] if x.id != s.id), []
                )
                c = judge(s.output.completion, other) or {"grounded": False}
                score = primary_score(s.scores)
                correct = (
                    score is not None
                    and _GRADES.get(str(score.value), score.value) == 1
                )
                for key in [(log.eval.model, suite, "all")] + (
                    [(log.eval.model, suite, "correct")] if correct else []
                ):
                    t = tot[key]
                    t["n"] += 1
                    for k, v in j.items():
                        t[k] += v
                    t["grounded_and_cited"] += j["grounded"] and j["cited"]
                    t["grounded_control"] += c["grounded"]
    print(
        "model,suite,subset,n,grounded,traceable,cited,grounded_and_cited,grounded_control"
    )
    for (m, su, sub), t in sorted(tot.items()):
        n = t["n"]
        print(
            f"{m},{su},{sub},{n},"
            + ",".join(
                f"{t[k] / n:.3f}"
                for k in (
                    "grounded",
                    "traceable",
                    "cited",
                    "grounded_and_cited",
                    "grounded_control",
                )
            )
        )


if __name__ == "__main__":
    main()


def test_judge() -> None:
    r = ['{"gene":"FCGR3A","hgnc_id":"HGNC:3619","release":"2026-11"}', '{"x":"7"}']
    assert judge('{"answers":["FCGR3A"]}', r) == {
        "grounded": True,
        "traceable": True,
        "cited": False,
    }
    assert judge('{"answers":["BRCA1"]}', r)["grounded"] is False  # type: ignore[index]
    assert judge('{"answers":[]}', r) is None
    assert judge("ENSG00000198886", ["ensg00000198886 found"]) == {
        "grounded": True,
        "traceable": True,
        "cited": True,
    }
    assert judge('{"answers":["7"]}', r) == {
        "grounded": True,
        "traceable": False,
        "cited": False,
    }
