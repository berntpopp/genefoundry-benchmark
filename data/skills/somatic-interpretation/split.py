"""Deterministic dev/heldout split of all.jsonl.

Items are grouped by (gene, variant), so no variant is on both sides, and the held-out part
takes a fixed number of items per tier. Usage: python split.py (rewrites dev.jsonl, heldout.jsonl)
"""

import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
HELDOUT = {
    "I": 6,
    "II": 4,
    "III": 4,
    "IV": 2,
}  # held-out items per gold tier; the rest is dev


def main() -> None:
    items = [json.loads(line) for line in (HERE / "all.jsonl").read_text().splitlines()]
    groups: dict[tuple[str, str], list[dict]] = {}
    for item in items:
        groups.setdefault((item["gene"], item["variant"]), []).append(item)
    keys = sorted(groups)
    # first seed whose greedy fill meets every tier quota exactly (whole groups only)
    for seed in range(10_000):
        order = keys[:]
        random.Random(f"somatic-2026-11-21/{seed}").shuffle(order)
        left, held = Counter(HELDOUT), set()
        for key in order:
            need = Counter(i["gold_tier"] for i in groups[key])
            if all(left[t] >= n for t, n in need.items()):
                left -= need
                held.add(key)
        if not +left:
            break
    else:
        raise SystemExit("no seed meets the quotas")
    for split, keep in (("dev", False), ("heldout", True)):
        rows = [i for i in items if ((i["gene"], i["variant"]) in held) == keep]
        (HERE / f"{split}.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        )
        print(
            split,
            len(rows),
            dict(sorted(Counter(r["gold_tier"] for r in rows).items())),
        )
    dev = {(i["gene"], i["variant"]) for i in items} - held
    assert not dev & held
    print("seed", seed)


if __name__ == "__main__":
    main()
