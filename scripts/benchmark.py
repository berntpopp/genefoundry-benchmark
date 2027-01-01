"""Report and run the benchmark described in benchmark.toml.

uv run python scripts/benchmark.py report           rebuild README.md and its figures
uv run python scripts/benchmark.py report --check   fail if they are out of date
uv run python scripts/benchmark.py run              print the commands, start nothing
uv run python scripts/benchmark.py run --model gpt-oss --suite genehop --execute
"""

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import jinja2
import yaml

from gfbench import datasets

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
Config = dict[str, Any]


def load_config() -> Config:
    return tomllib.loads((ROOT / "benchmark.toml").read_text())


# ------------------------------------------------------------------ report


def load_summary(config: Config, folder: str) -> dict[str, Any]:
    """Suite id -> its entry in results/<folder>/summary.json; empty if there is no file."""
    path = ROOT / config["report"]["results"] / folder / "summary.json"
    if not path.exists():
        print(f"no results yet, shown as a dash: {path}", file=sys.stderr)
        return {}
    return {row["suite"]: row for row in json.loads(path.read_text()) if row["paired"]}


def percent(value: float) -> str:
    return f"{100 * value:.0f}%"


def thousands(tokens: float) -> str:
    return f"{tokens / 1000:.1f}k" if tokens < 10_000 else f"{tokens / 1000:.0f}k"


def word(count: int) -> str:
    words = [
        "no",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
    ]
    return words[count] if count < len(words) else str(count)


def times(count: int) -> str:
    return {1: "once", 2: "twice"}.get(count, f"{word(count)} times")


def load(config: Config) -> dict[str, Any]:
    """Everything the template and the figures use. Nothing here is typed by hand."""
    settings, models = config["report"], config["models"]
    suites = [s for s in config["suites"] if not s.get("development_only")]
    main = next(s for s in suites if s["id"] == settings["main_suite"])
    folders = {
        m["id"]: f"{settings['split']}_{m['id'].replace('/', '_')}" for m in models
    }
    summaries = {
        model: load_summary(config, folder) for model, folder in folders.items()
    }
    results = {
        (m, s["id"]): rows.get(s["id"]) for m, rows in summaries.items() for s in suites
    }
    found = {key: row for key, row in results.items() if row}
    local = [
        m | {"rows": load_summary(config, m["results"])} for m in config["local_models"]
    ]
    entries = yaml.safe_load((ROOT / settings["curated"]).read_text())["entries"]
    curated = {entry["id"]: entry["values"] for entry in entries}
    raised = settings["raised_limits"]
    raised = raised | {"run": curated[raised["entry"]]}

    paired = [row["paired"] for row in found.values()]
    hard = {s["id"] for s in suites if s.get("hard")}
    duels = [
        value["delta_ci_low"] > 0
        for (_, suite), row in found.items()
        if suite in hard
        for key, value in row.items()
        if key.startswith("genefoundry_vs_competitor")
    ]
    calls = [
        (arm, stats["tool_calls_mean"])
        for (_, suite), row in found.items()
        if suite == main["id"]
        for arm, stats in row["arms"].items()
    ]
    ranges = {
        "closed": [100 * p["closed"] for p in paired],
        "tools": [100 * p["enabled"] for p in paired],
        "gain": [100 * p["delta"] for p in paired],
        "calls": [n for arm, n in calls if arm == "genefoundry"],
        "calls_other": [n for arm, n in calls if arm.startswith("competitor_")],
        "ratio": [
            raised["run"][f"{s}_calls"] / raised["run"]["gf_calls"]
            for s in raised["servers"]
        ],
    }
    for suite in suites:
        suite["n"] = max(
            r["paired"]["n_items"] for (_, s), r in found.items() if s == suite["id"]
        )
    return config | {
        "suites": suites,
        "development_suites": [
            s | {"n": len(item_ids(s, "all").split(","))}
            for s in config["suites"]
            if s.get("development_only")
        ],
        "servers": [a for a in config["arms"] if a["id"] != "closed_book"],
        "main_suite": main,
        "results": results,
        "local_models": local,
        "local_best": local[0]["rows"][main["id"]]["paired"],
        "local_passes": min(
            a["epochs"]
            for m in local
            for r in m["rows"].values()
            for a in r["arms"].values()
        ),
        "curated": curated,
        "raised": raised,
        "hard_won": sum(duels),
        "hard_all": len(duels),
        **{f"{name}_low": f"{min(v):.0f}" for name, v in ranges.items()},
        **{f"{name}_high": f"{max(v):.0f}" for name, v in ranges.items()},
    }


# figure colours per theme: text, muted, grid, highlight
THEMES = {
    "light": ("#1f2328", "#59636e", "#d1d9e0", "#a4316f"),
    "dark": ("#f0f6fc", "#9198a1", "#3d444d", "#f27eb2"),
}


def figure(
    title: str,
    panels: list[tuple[str, list[tuple[str, list[float], str]]]],
    theme: str,
    gain: bool,
) -> str:
    """Dot plot as SVG: one panel per question set, one row per label.

    With gain, a row holds (before, after); otherwise one dot per model.
    """
    text, muted, grid, accent = THEMES[theme]
    left, width, step, top, row_height = 128, 168, 246, 52, 44
    rows = len(panels[0][1])
    bottom = top + rows * row_height
    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-24 0 884 {bottom + 62}" role="img" '
            f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="14">'
        ),
        f"<title>{title}</title>",
    ]

    def label(x: float, y: float, s: str, colour: str, extra: str = "") -> None:
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{colour}" {extra}>{s}</text>')

    def dot(x: float, y: float, fill: str, stroke: str) -> None:
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="2"/>'
        )

    for index, (name, entries) in enumerate(panels):
        x0 = left + index * step
        label(x0, 24, name, text, 'font-weight="600" font-size="16"')
        for tick in (0, 50, 100):
            x = x0 + width * tick / 100
            out.append(
                f'<line x1="{x}" x2="{x}" y1="{top - 10}" y2="{bottom}" stroke="{grid}"/>'
            )
            label(
                x, bottom + 20, f"{tick}%", muted, 'text-anchor="middle" font-size="12"'
            )
        for number, (row, values, note) in enumerate(entries):
            y = top + number * row_height + row_height / 2
            ours = gain or row == "GeneFoundry"
            if index == 0:
                weight = ' font-weight="600"' if ours and not gain else ""
                label(left - 18, y + 5, row, text, f'text-anchor="end"{weight}')
            xs = [x0 + width * v for v in values]
            colour = accent if ours else muted
            label(
                x0 + width + 12,
                y + 5,
                note,
                colour,
                'font-weight="600" font-size="13"',
            )
            if not xs:
                continue
            out.append(
                f'<line x1="{min(xs):.1f}" x2="{max(xs):.1f}" y1="{y}" y2="{y}" '
                f'stroke="{colour}" stroke-width="3" stroke-opacity="0.45"/>'
            )
            for k, x in enumerate(xs):
                hollow = gain and k == 0
                dot(x, y, "none" if hollow else colour, muted if hollow else colour)
    y = bottom + 46
    if gain:
        dot(left + 8, y - 5, "none", muted)
        label(left + 22, y, "No tools", text)
        dot(left + 118, y - 5, accent, accent)
        label(left + 132, y, "With GeneFoundry", text)
    else:
        label(
            left,
            y,
            "One dot per language model. Right: range across models.",
            muted,
        )
    return "\n".join([*out, "</svg>", ""])


def figures(config: Config, data: dict[str, Any]) -> dict[Path, str]:
    lookup, server = [], []
    for suite in data["suites"]:
        rows = {
            m["name"]: data["results"][m["id"], suite["id"]] for m in data["models"]
        }
        gains = []
        for name, row in rows.items():
            p = row and row["paired"]
            values = [p["closed"], p["enabled"]] if p else []
            gains.append((name, values, f"{100 * p['delta']:+.0f}" if p else "–"))
        lookup.append((suite["name"], gains))
        arms = []
        for arm in data["servers"]:
            stats = [r["arms"].get(arm["id"]) for r in rows.values() if r]
            values = [s["accuracy"] for s in stats if s]
            note = f"{100 * min(values):.0f}–{percent(max(values))}" if values else "–"
            arms.append((arm["name"], values, note))
        server.append((suite["name"], arms))
    folder = ROOT / config["report"]["figures"]
    drawings = [
        ("lookup", "Correct answers without tools and with GeneFoundry", lookup, True),
        ("servers", "Correct answers by tool server", server, False),
    ]
    return {
        folder / f"{name}-{theme}.svg": figure(title, panels, theme, gain)
        for theme in THEMES
        for name, title, panels, gain in drawings
    }


def render(data: dict[str, Any]) -> str:
    """README.md from docs/README.template.md; an unknown name is an error."""
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(ROOT / "docs"),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters |= {"pct": percent, "k": thousands, "times": times, "word": word}
    return env.get_template("README.template.md").render(data)


def report(config: Config, check: bool) -> int:
    data = load(config)
    files = {README: render(data), **figures(config, data)}
    stale = [p for p, new in files.items() if not p.exists() or p.read_text() != new]
    for path in stale:
        if check:
            print(
                f"out of date, run scripts/benchmark.py report: {path.relative_to(ROOT)}"
            )
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(files[path])
    return int(check and bool(stale))


# --------------------------------------------------------------------- run


def item_ids(suite: Config, split: str) -> str:
    """Ids of the split inside the suite's item range, comma separated."""
    first, last = suite["items"]
    samples = getattr(datasets, f"load_{suite['task']}_samples")(split)
    numbers = {str(s.id): int(re.findall(r"\d+", str(s.id))[-1]) for s in samples}
    return ",".join(i for i, number in numbers.items() if first <= number <= last)


def command(
    config: Config, model: Config, suite: Config, arm: Config, split: str
) -> tuple[dict[str, str], list[str]]:
    """Extra environment and argument list of one `inspect eval` call."""
    run = config["run"]
    # a development-only suite was never split, so "dev" would drop items
    split_arg = "all" if suite.get("development_only") else split
    env = {"GFBENCH_MAX_TOKENS": str(run["max_output_tokens"])}
    task = arm["id"]
    if "command" in arm:
        task = "competitor"
        env["GFBENCH_COMPETITOR_NAME"] = arm["id"].removeprefix("competitor_")
        env["GFBENCH_COMPETITOR_COMMAND"] = os.path.expandvars(arm["command"])
    parallel = str(run["parallel_samples"])
    args = ["uv", "run", "inspect", "eval"]
    args += [f"src/gfbench/tasks/{suite['task']}.py@{suite['task']}_{task}"]
    args += ["--model", f"{run['provider']}/{model['id']}"]
    args += ["-T", f"protocol={run['protocol']}", "-T", f"split={split_arg}"]
    if run["provider"] == "openrouter":
        args += ["-M", "strict_tools=false"]
    if "items" in suite:
        args += ["--sample-id", item_ids(suite, split_arg)]
    args += ["--epochs", str(suite["passes"]), "--max-samples", parallel]
    args += ["--max-connections", parallel, "--max-retries", "5", "--retry-on-error=3"]
    args += ["--no-fail-on-error", "--log-dir"]
    args += [f"{run['log_dir']}-{split}/{model['id'].replace('/', '_')}"]
    return env, args


def run(config: Config, options: argparse.Namespace) -> int:
    def chosen(kind: str, wanted: str | None) -> list[Config]:
        found = [
            entry
            for entry in config[kind]
            if not wanted or wanted.lower() in f"{entry['id']} {entry['name']}".lower()
        ]
        if not found:
            raise SystemExit(f"no entry in [[{kind}]] matches {wanted!r}")
        return found

    failed = 0
    for model in chosen("models", options.model):
        for suite in chosen("suites", options.suite):
            if options.split == "heldout" and suite.get("development_only"):
                continue
            for arm in chosen("arms", options.arm):
                env, args = command(config, model, suite, arm, options.split)
                shown = " ".join(f"{k}={shlex.quote(v)}" for k, v in env.items())
                print(f"{shown} {shlex.join(args)}", flush=True)
                if options.execute:
                    if "$" in env.get("GFBENCH_COMPETITOR_COMMAND", ""):
                        raise SystemExit(
                            f"{arm['name']}: set the variable in its command"
                        )
                    done = subprocess.run(
                        args, check=False, cwd=ROOT, env=os.environ | env
                    )
                    failed += done.returncode != 0
    if not options.execute:
        print("\nNothing was started. Add --execute to run; hosted models cost money.")
    return int(failed > 0)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="action", required=True)
    table = commands.add_parser("report", help="write the result tables in README.md")
    table.add_argument("--check", action="store_true", help="only compare")
    runner = commands.add_parser("run", help="print or start the evaluations")
    for name in ("model", "suite", "arm"):
        runner.add_argument(f"--{name}", help=f"part of the {name}'s id or name")
    runner.add_argument("--split", choices=["dev", "heldout"], default="dev")
    runner.add_argument("--execute", action="store_true", help="start the runs")
    options = parser.parse_args()
    config = load_config()
    if options.action == "report":
        return report(config, options.check)
    return run(config, options)


if __name__ == "__main__":
    sys.exit(main())
