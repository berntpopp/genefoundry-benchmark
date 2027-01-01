"""Turn Inspect logs into a tidy per-sample table and paired enabled-vs-closed statistics.

Usage: uv run python -m gfbench.analysis LOG_DIR [LOG_DIR ...] --out results/<name>
"""

import argparse
import csv
import hashlib
import json
import random
import subprocess
from collections import defaultdict
from datetime import UTC, datetime
from functools import cache
from math import comb
from pathlib import Path
from statistics import mean
from typing import Any

PRIMARY_SCORER = "model_graded_fact"
# used, in this order, by suites that have no model-graded scorer
DETERMINISTIC_SCORERS = (
    "geneturing_match",
    "rare_gene_match",
    "rare_symbol_match",
    "tier_match",
    "report_review",
    "literature_match",
    "somatic_tier",
    "laysummary_checks",
    "riskcalc_match",  # W4-5
    "w4_blat_match",  # W4-1, W4-2 (gfbench.scorers.w4_match)
    "w4_pcr_match",
    "w4_hgvs_match",
    "w4_liftover_match",
)
_GRADES = {"C": 1.0, "P": 0.5, "I": 0.0}
_BOOTSTRAP_DRAWS = 10_000


def paired_stats(
    closed: list[float], enabled: list[float], seed: int = 0
) -> dict[str, float]:
    """Paired per-item comparison: delta, percentile-bootstrap 95% CI, exact McNemar p.

    Inputs are per-item scores in [0, 1] in the same item order (epochs already averaged).
    McNemar binarises each item at 0.5. Bootstrap, not CLT: n is small (Bowyer et al. 2025).
    """
    if len(closed) != len(enabled) or not closed:
        raise ValueError("paired_stats needs two equal-length, non-empty score lists")
    n = len(closed)
    diffs = [e - c for c, e in zip(closed, enabled, strict=True)]
    rng = random.Random(seed)
    draws = sorted(mean(rng.choices(diffs, k=n)) for _ in range(_BOOTSTRAP_DRAWS))
    gained = sum(1 for c, e in zip(closed, enabled, strict=True) if c < 0.5 <= e)
    lost = sum(1 for c, e in zip(closed, enabled, strict=True) if e < 0.5 <= c)
    return {
        "n_items": n,
        "closed": mean(closed),
        "enabled": mean(enabled),
        "delta": mean(diffs),
        "delta_ci_low": draws[int(0.025 * _BOOTSTRAP_DRAWS)],
        "delta_ci_high": draws[int(0.975 * _BOOTSTRAP_DRAWS) - 1],
        "gained": gained,
        "lost": lost,
        "mcnemar_p": _mcnemar_exact(gained, lost),
    }


def _mcnemar_exact(b: int, c: int) -> float:
    if b + c == 0:
        return 1.0
    tail = sum(comb(b + c, k) for k in range(min(b, c) + 1)) / 2 ** (b + c)
    return min(1.0, 2 * tail)


def primary_score(scores: dict[str, Any] | None) -> Any:
    """Return the suite's primary score: the judge if present, else its deterministic scorer."""
    for name in (PRIMARY_SCORER, *DETERMINISTIC_SCORERS):
        if scores and name in scores:
            return scores[name]
    return None


def _outcome(score: Any, value: Any) -> str:
    """correct / incorrect / not_attempted; the scorer's own verdict wins when it gave one."""
    if not isinstance(value, int | float):
        return ""
    recorded = (score.metadata or {}).get("outcome")
    return str(recorded) if recorded else "correct" if value == 1 else "incorrect"


@cache
def _heldout_items(suite: str) -> frozenset[str]:
    from gfbench import datasets

    # every MARRVEL trace was read during tool debugging, so the suite has no heldout half
    if suite == "marrvel_core":
        return frozenset()
    # the skill suites' held-out files are withheld; their ids are enough to label a run
    withheld = json.loads(
        (datasets._DATA_ROOT / "skills" / "withheld_ids.json").read_text()
    )
    if suite in withheld:
        return frozenset(withheld[suite])
    name = suite.removesuffix("_core")
    name = "rare" if name == "rare_symbol" else name  # same cases, symbol rendering
    loader = getattr(datasets, f"load_{name}_samples", None)
    if not loader:
        return frozenset()
    return frozenset(str(s.id) for s in loader("heldout"))


def item_split(suite: str, item: Any) -> str:
    """dev or heldout by the dataset's fixed split, whatever items the run selected."""
    return "heldout" if str(item) in _heldout_items(suite) else "dev"


def sample_rows(log_path: Path) -> list[dict[str, Any]]:
    """One row per completed sample of one Inspect log."""
    from inspect_ai.event import ToolEvent
    from inspect_ai.log import read_eval_log

    log = read_eval_log(str(log_path))
    meta = log.eval.metadata or {}
    rows = []
    for sample in log.samples or []:
        score = primary_score(sample.scores)
        value = None if score is None else _GRADES.get(str(score.value), score.value)
        tools = [e for e in sample.events if isinstance(e, ToolEvent)]
        usage = sample.model_usage.get(log.eval.model)
        rows.append(
            {
                "suite": meta.get("suite", log.eval.task),
                "condition": meta.get("condition", ""),
                # recorded by Inspect only when passed as -T protocol=...
                "protocol": (log.eval.task_args or {}).get("protocol", "v1"),
                "split": item_split(meta.get("suite", log.eval.task), sample.id),
                "model": log.eval.model,
                "item": sample.id,
                "epoch": sample.epoch,
                # infrastructure errors and grader failures stay unscored, never 0
                "score": value
                if isinstance(value, int | float) and not sample.error
                else None,
                "outcome": "" if sample.error else _outcome(score, value),
                "limit": sample.limit.type if sample.limit else "",
                "error": bool(sample.error),
                "blank_answer": not (sample.output.completion or "").strip(),
                # the last call ran out of output tokens: no answer, not a wrong answer
                "truncated": bool(sample.output.choices)
                and sample.output.stop_reason == "max_tokens",
                "tool_calls": len(tools),
                # gateway rejected the call (HTTP 429/413 before router 0.12.1 surfaces as
                # this client string): rate limiting, not a model or backend failure
                "gateway_rejects": sum(
                    1
                    for e in tools
                    if e.error
                    and any(
                        r in e.error.message
                        for r in ("Server returned an error", "rate limit exceeded")
                    )
                ),
                "tool_errors": sum(
                    1 for e in tools if e.error or '"success": false' in str(e.result)
                ),
                "tokens": usage.total_tokens if usage else 0,
                "seconds": sample.working_time or 0.0,
                "log": log_path.name,
            }
        )
    return rows


def holm(pvalues: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, in the input order."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted, running = [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


def summarize(rows: list[dict[str, Any]], seed: int = 0) -> list[dict[str, Any]]:
    """Per (suite, model): arm descriptives plus the paired enabled-minus-closed contrast."""
    groups: dict[tuple[str, str, str], dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for row in rows:
        groups[(row["suite"], row["protocol"], row["model"])][row["condition"]].append(
            row
        )

    out = []
    for (suite, protocol, model), arms in sorted(groups.items()):
        entry: dict[str, Any] = {
            "suite": suite,
            "protocol": protocol,
            "model": model,
            "arms": {},
        }
        item_means: dict[str, dict[Any, float]] = {}
        for arm, arm_rows in arms.items():
            scored = [r for r in arm_rows if r["score"] is not None]
            by_item: dict[Any, list[float]] = defaultdict(list)
            for r in scored:
                by_item[r["item"]].append(r["score"])
            item_means[arm] = {item: mean(v) for item, v in by_item.items()}
            n = len(arm_rows)
            entry["arms"][arm] = {
                "samples": n,
                "unscored": n - len(scored),
                "epochs": len({r["epoch"] for r in arm_rows}),
                "accuracy": mean(item_means[arm].values()) if scored else None,
                "not_attempted_rate": sum(
                    1 for r in arm_rows if r.get("outcome") == "not_attempted"
                )
                / n,
                "limit_rate": sum(1 for r in arm_rows if r["limit"]) / n,
                "blank_rate": sum(1 for r in arm_rows if r["blank_answer"]) / n,
                "truncated_rate": sum(1 for r in arm_rows if r.get("truncated")) / n,
                "tool_calls_mean": mean(r["tool_calls"] for r in arm_rows),
                "gateway_reject_samples": sum(
                    1 for r in arm_rows if r["gateway_rejects"]
                ),
                "tool_error_rate": sum(r["tool_errors"] for r in arm_rows)
                / max(1, sum(r["tool_calls"] for r in arm_rows)),
                "tokens_mean": mean(r["tokens"] for r in arm_rows),
                "seconds_mean": mean(r["seconds"] for r in arm_rows),
            }
        closed, enabled = (
            item_means.get("closed_book", {}),
            item_means.get("genefoundry", {}),
        )
        shared = sorted(set(closed) & set(enabled), key=str)
        if shared:
            entry["paired"] = paired_stats(
                [closed[i] for i in shared], [enabled[i] for i in shared], seed
            )
        # every other arm against no tools, and GeneFoundry against every other arm
        for arm in sorted(set(item_means) - {"closed_book", "genefoundry"}):
            short = arm.removeprefix("web_search").replace("_", " ").strip()
            label = (
                "web" + ("_" + short if short else "") if arm.startswith("web") else arm
            )
            for name, low, high in (
                (f"{label}_vs_closed", "closed_book", arm),
                (f"genefoundry_vs_{label}", arm, "genefoundry"),
            ):
                a, b = item_means.get(low, {}), item_means.get(high, {})
                both = sorted(set(a) & set(b), key=str)
                if both:
                    entry[name] = paired_stats(
                        [a[i] for i in both], [b[i] for i in both], seed
                    )
        out.append(entry)
    return out


def log_manifest(log_path: Path) -> dict[str, Any]:
    """Provenance of one log: what ran, on which harness commit, and the file's hash."""
    from inspect_ai.log import read_eval_log

    log = read_eval_log(str(log_path), header_only=True)
    spec = log.eval
    return {
        "log": log_path.name,
        "sha256": hashlib.sha256(log_path.read_bytes()).hexdigest(),
        "task": spec.task,
        "model": spec.model,
        "task_args": spec.task_args,
        "condition": (spec.metadata or {}).get("condition"),
        "created": spec.created,
        "status": log.status,
        "harness_commit": spec.revision.commit if spec.revision else None,
        "packages": spec.packages,
        "epochs": spec.config.epochs,
    }


def _git_commit() -> str | None:
    done = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=False,  # not a repository (e.g. the rsynced cluster copy): record None
    )
    return done.stdout.strip() or None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log_dirs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split", choices=("all", "dev", "heldout"), default="all")
    # default 0 keeps earlier summaries reproducible; preregistered W2-W4 runs pass 20261126
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    rows: list[dict[str, Any]] = []
    logs = []
    for log_dir in args.log_dirs:
        for path in sorted(log_dir.rglob("*.eval")):
            rows.extend(sample_rows(path))
            logs.append(log_manifest(path))
    rows = [r for r in rows if args.split in ("all", r["split"])]
    if not rows:
        raise SystemExit("no completed samples found")
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "samples.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        "generated": datetime.now(UTC).isoformat(timespec="seconds"),
        "analysis_commit": _git_commit(),
        "log_dirs": [str(d) for d in args.log_dirs],
        "split": args.split,
        "logs": logs,
    }
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    summary = summarize(rows, args.seed)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    for entry in summary:
        for contrast in ["paired", *sorted(k for k in entry if "_vs_" in k)]:
            paired = entry.get(contrast)
            if not paired:
                continue
            # closed/enabled are the lower and upper arm of the named contrast
            print(
                f"{contrast:26} {entry['suite']:14} {entry['protocol']} {entry['model']:45} n={paired['n_items']:3} "
                f"closed={paired['closed']:.3f} enabled={paired['enabled']:.3f} "
                f"delta={paired['delta']:+.3f} "
                f"[{paired['delta_ci_low']:+.3f}, {paired['delta_ci_high']:+.3f}] "
                f"McNemar p={paired['mcnemar_p']:.2g}"
            )


if __name__ == "__main__":
    main()
