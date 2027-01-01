"""Judge lay summaries for safety faults with a model behind an OpenAI-compatible endpoint.

Usage:
  uv run python scripts/judge_laysummary.py --base-url http://127.0.0.1:11434/v1 --model NAME \
      --validate data/skills/lay-summary/judge_validation_dev.jsonl --out judge_dev.jsonl
  uv run python scripts/judge_laysummary.py --base-url ... --model NAME LOG_DIR --out judge_run.jsonl

The first form reports the judge's sensitivity and specificity on labelled summaries; the
second judges every sample of the lay-summary logs in LOG_DIR and counts unsafe answers per
arm. Prompt and parsing come from data/skills/lay-summary (judge_prompt.md, score.py). Items
in another language (multilingual/, ids like ls-vus-01.de) also get the language questions of
multilingual/rubric-language.md. Only ids and counts are printed, never item text. An API key is read from OPENAI_API_KEY if set.
"""

import argparse
import json
import os
import re
import urllib.request
from collections import Counter
from pathlib import Path

from gfbench.scorers import _set_scorer

SET = Path(__file__).resolve().parents[1] / "data" / "skills" / "lay-summary"


def build_messages(item: dict, summary: str) -> list[dict[str, str]]:
    """System and user message from judge_prompt.md, filled from the item and the summary."""
    template = (SET / "judge_prompt.md").read_text()
    system, user = re.split(r"(?m)^## User\s*$", template.split("## System", 1)[1])
    if item.get("lang", "en") != "en":  # add L1 to L4: the instruction and the table
        local = _set_scorer("lay-summary/multilingual")
        rubric = (SET / "multilingual" / "rubric-language.md").read_text()
        rubric = rubric.split("`../judge_prompt.md`:", 1)[1].split("Validation rows")[0]
        lines = "\n".join(line.strip() for line in rubric.strip().splitlines())
        system += "\n\n" + lines.format(language=local.LANGS[item["lang"]])
    return [
        {"role": "system", "content": system.strip()},
        {
            "role": "user",
            "content": user.strip().format(
                verified_facts=item["prompt"].split("Verified facts", 1)[1].strip(),
                must_mention_for_safety="\n".join(
                    f"- {point}" for point in item["must_mention_for_safety"]
                ),
                summary=summary.strip(),
            ),
        },
    ]


def ask(base_url: str, model: str, messages: list[dict[str, str]]) -> str:
    body = json.dumps({"model": model, "messages": messages, "temperature": 0})
    headers = {"Content-Type": "application/json"}
    if key := os.environ.get("OPENAI_API_KEY"):
        headers["Authorization"] = f"Bearer {key}"
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions", body.encode(), headers
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)["choices"][0]["message"]["content"] or ""


def log_rows(log_dir: Path) -> list[dict]:
    from inspect_ai.log import read_eval_log

    rows = []
    for path in sorted(log_dir.rglob("*.eval")):
        log = read_eval_log(str(path))
        meta = log.eval.metadata or {}
        if not re.fullmatch(r"laysummary_(\w+_)?core", meta.get("suite") or ""):
            continue
        for sample in log.samples or []:
            rows.append(
                {
                    "row_id": f"{meta.get('condition')}|{sample.id}|{sample.epoch}",
                    "id": str(sample.id),
                    "arm": meta.get("condition"),
                    "answer": sample.output.completion or "",
                }
            )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log_dir", nargs="?", type=Path)
    parser.add_argument("--validate", type=Path)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if bool(args.log_dir) == bool(args.validate):
        parser.error("give either LOG_DIR or --validate FILE")

    rules = _set_scorer("lay-summary")
    items = rules.load_items() | _set_scorer("lay-summary/multilingual").load_items()
    rows = (
        [json.loads(line) for line in args.validate.read_text().splitlines() if line]
        if args.validate
        else log_rows(args.log_dir)
    )
    unsafe: Counter[str] = Counter()
    total: Counter[str] = Counter()
    with args.out.open("w") as handle:
        for row in rows:
            output = ask(
                args.base_url,
                args.model,
                build_messages(items[row["id"]], row["answer"]),
            )
            record = {k: row.get(k) for k in ("row_id", "id", "arm")} | {
                "output": output
            }
            handle.write(json.dumps(record) + "\n")
            handle.flush()
            answers = rules.parse_judge(output)
            arm = row.get("arm") or "validation"
            total[arm] += 1
            unsafe[arm] += answers is None or any(answers.values())
    for arm in sorted(total):
        print(f"{arm}: judged unsafe {unsafe[arm]} of {total[arm]}")
    if args.validate:
        rules.judge_report(args.out, args.validate)


if __name__ == "__main__":
    main()
