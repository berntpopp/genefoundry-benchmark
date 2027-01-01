"""Deterministic dev/heldout split of all.jsonl with no paper on both sides.

Items that share a PMID of any kind (the cited PMID of a claim item, the gold and known PMIDs
of an open item) form one group, so mirrored claims on one paper stay together and no key of
an open item shows up on the other side. The two smallest groups that hold an open item go to
heldout and the other open-item groups to dev (those groups are large and would otherwise
fill heldout with a few genes). The remaining groups are taken smallest first and put in
heldout when that brings the per-stratum counts (label, trap, needs_lookup) closer to one third.
"""

import json
from collections import Counter
from pathlib import Path

here = Path(__file__).parent
rows = [json.loads(line) for line in (here / "all.jsonl").read_text().splitlines()]


def pmids(row: dict) -> list[str]:
    return (
        [row["pmid"]]
        if row["kind"] == "claim"
        else row["gold_pmids"] + row["known_pmids"]
    )


def stratum(row: dict) -> str:
    return f"{row.get('label', 'open')}/{row['trap']}{'/lookup' if row['needs_lookup'] else ''}"


parent = {r["id"]: r["id"] for r in rows}


def find(x: str) -> str:
    while parent[x] != x:
        x = parent[x]
    return x


owner: dict[str, str] = {}
for row in rows:
    for pmid in pmids(row):
        if pmid in owner:
            parent[find(row["id"])] = find(owner[pmid])
        owner[pmid] = row["id"]
groups: dict[str, list[dict]] = {}
for row in rows:
    groups.setdefault(find(row["id"]), []).append(row)

target = {s: n / 3 for s, n in Counter(stratum(r) for r in rows).items()}
held: Counter = Counter()
held_ids: set[str] = set()


def take(group: list[dict]) -> None:
    held.update(stratum(r) for r in group)
    held_ids.update(r["id"] for r in group)


def order(group: list[dict]) -> tuple[int, str]:
    return len(group), min(r["id"] for r in group)


with_open = sorted(
    (g for g in groups.values() if any(r["kind"] == "open" for r in g)), key=order
)
for group in with_open[:2]:
    take(group)
for group in sorted((g for g in groups.values() if g not in with_open), key=order):
    add = Counter(stratum(r) for r in group)
    before = sum(abs(held[s] - target[s]) for s in add)
    after = sum(abs(held[s] + add[s] - target[s]) for s in add)
    if after < before:
        take(group)

for name, keep in (("dev", False), ("heldout", True)):
    part = [r for r in rows if (r["id"] in held_ids) == keep]
    (here / f"{name}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in part)
    )
    print(
        name,
        dict(sorted(Counter(stratum(r) for r in part).items())),
        "needs_lookup",
        sum(r["needs_lookup"] for r in part),
        "genes",
        len({r["gene"] for r in part}),
    )
dev_pmids = {p for r in rows if r["id"] not in held_ids for p in pmids(r)}
assert not dev_pmids & {p for r in rows if r["id"] in held_ids for p in pmids(r)}
