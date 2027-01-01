"""Copy per-arm effort of every tool-server arm from summary.json into the analysis-backed
entries of manuscript_results.yml (bench issue #65): <arm>_calls, <arm>_tokens_k,
<arm>_limit_pct, <arm>_failed_calls_pct, and the arm's accuracy and paired difference when
missing. Idempotent: rewrites those keys in place; the YAML text is edited line by line so
comments and layout stay. Checked by tests/test_manuscript_results.py.
"""

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
FILE = HERE / "manuscript_results.yml"
ARMS = {
    "competitor_marrvel_mcp": "marrvel_mcp",
    "competitor_tooluniverse": "tooluniverse",
    "competitor_biomcp": "biomcp",
}


def arm_values(row: dict) -> dict[str, float]:
    out: dict[str, float] = {}
    for arm, name in ARMS.items():
        a = row["arms"].get(arm)
        if not a:
            continue
        out[name] = round(a["accuracy"], 4)
        pair = row.get(f"genefoundry_vs_{arm}")
        if pair:
            out[f"diff_gf_{name}"] = round(pair["delta"], 4)
            out[f"diff_gf_{name}_lo"] = round(pair["delta_ci_low"], 4)
            out[f"diff_gf_{name}_hi"] = round(pair["delta_ci_high"], 4)
        out[f"{name}_calls"] = round(a["tool_calls_mean"], 1)
        out[f"{name}_tokens_k"] = round(a["tokens_mean"] / 1000)
        out[f"{name}_limit_pct"] = round(100 * a["limit_rate"], 1)
        out[f"{name}_failed_calls_pct"] = round(100 * a["tool_error_rate"], 1)
    return out


def main() -> None:
    lines = FILE.read_text().splitlines()
    out, i, changed = [], 0, 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        if line.startswith("  summary: "):
            summary = line.split(": ", 1)[1].strip()
            suite = (
                next(
                    lines[j]
                    for j in range(i, i + 4)
                    if lines[j].startswith("  summary_suite: ")
                )
                .split(": ", 1)[1]
                .strip()
            )
            rows = json.loads((HERE / summary / "summary.json").read_text())
            new = arm_values(next(r for r in rows if r["suite"] == suite))
            # copy the rest of the entry, replacing or adding the new keys inside `values:`
            i += 1
            while i < len(lines) and not lines[i].startswith("  values:"):
                out.append(lines[i])
                i += 1
            out.append(lines[i])
            i += 1
            seen = set()
            while i < len(lines) and lines[i].startswith("    "):
                key = re.match(r"\s+(\w+):", lines[i]).group(1)
                if key in new:
                    out.append(f"    {key}: {new[key]}")
                    seen.add(key)
                else:
                    out.append(lines[i])
                i += 1
            for k, v in new.items():
                if k not in seen:
                    out.append(f"    {k}: {v}")
                    changed += 1
            continue
        i += 1
    FILE.write_text("\n".join(out) + "\n")
    print(f"added {changed} keys")


if __name__ == "__main__":
    main()
