"""First-pass attribution of failed live samples: dataset, model, tools, or infrastructure.

Usage: uv run python -m gfbench.triage LOG_DIR [LOG_DIR ...] --out failures.jsonl

The class is a heuristic to order manual review, not a verdict. Do not run it on
heldout-split logs while tools or prompts are still being changed.
"""

import argparse
import json
import re
from pathlib import Path
from typing import Any

from gfbench.analysis import _GRADES, primary_score

# identifier-like gold tokens: accessions, CURIEs, cytobands, symbols with digits
_KEY_TOKEN = re.compile(r"\b(?=[A-Za-z0-9:.\-]*\d)[A-Za-z][A-Za-z0-9:.\-]{2,}\b")


def classify(
    *,
    error: bool,
    limit: str,
    data_calls: int,
    tool_errors: int,
    gold_keys: list[str],
    keys_in_trace: list[str],
) -> str:
    """Return the most likely failure origin for one wrong live sample."""
    if error:
        return "infrastructure"
    if data_calls == 0:
        return "model:no_tool_use"
    if gold_keys and len(keys_in_trace) == len(gold_keys):
        # the tools returned every gold identifier; the model lost it or never submitted
        return (
            "model:loop_with_answer_in_trace" if limit else "model:synthesis_or_grader"
        )
    if limit:
        return "model:loop_no_answer"
    if tool_errors:
        return "tools:error_or_upstream"
    if gold_keys:
        return "dataset_or_tools:gold_not_returned"
    return "unclassified:non_identifier_gold"


def failure_rows(log_path: Path) -> list[dict[str, Any]]:
    """One record per wrong, limited or errored sample of a GeneFoundry-arm log."""
    from inspect_ai.event import ToolEvent
    from inspect_ai.log import read_eval_log

    log = read_eval_log(str(log_path))
    if (log.eval.metadata or {}).get("condition") != "genefoundry":
        return []
    rows = []
    for sample in log.samples or []:
        score = primary_score(sample.scores)
        value = None if score is None else _GRADES.get(str(score.value), score.value)
        if value == 1.0 and not sample.error:
            continue
        calls = [
            e
            for e in sample.events
            if isinstance(e, ToolEvent) and e.function != "submit"
        ]
        trace = " ".join(str(e.result) for e in calls).casefold()
        target = (
            sample.target if isinstance(sample.target, str) else " ".join(sample.target)
        )
        gold_keys = sorted(set(_KEY_TOKEN.findall(target)))
        keys_in_trace = [k for k in gold_keys if k.casefold() in trace]
        errors = sum(1 for e in calls if e.error or '"success": false' in str(e.result))
        limit = sample.limit.type if sample.limit else ""
        rows.append(
            {
                "class": classify(
                    error=bool(sample.error),
                    limit=limit,
                    data_calls=len(calls),
                    tool_errors=errors,
                    gold_keys=gold_keys,
                    keys_in_trace=keys_in_trace,
                ),
                "suite": (log.eval.metadata or {}).get("suite", log.eval.task),
                "model": log.eval.model,
                "item": sample.id,
                "question": str(sample.input).split("\n")[0],
                "gold": target,
                "answer": (sample.output.completion or "")[:400],
                "grade": None if score is None else str(score.value),
                "limit": limit,
                "gold_keys": gold_keys,
                "gold_keys_in_trace": keys_in_trace,
                "tool_errors": errors,
                "calls": [
                    f"{e.function}({json.dumps(e.arguments, sort_keys=True)[:160]})"
                    for e in calls
                ],
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log_dirs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = [
        row
        for log_dir in args.log_dirs
        for path in sorted(log_dir.rglob("*.eval"))
        for row in failure_rows(path)
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(row) + "\n" for row in rows))
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["class"]] = counts.get(row["class"], 0) + 1
    for name, count in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"{count:4d}  {name}")


if __name__ == "__main__":
    main()
