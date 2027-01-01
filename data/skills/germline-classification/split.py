"""Deterministic 70/30 dev/heldout split of all.jsonl, stratified by classification.

Rereads all.jsonl, rewrites dev.jsonl and heldout.jsonl, checks the set, prints the tier x split table.
"""

import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
TIERS = [
    "pathogenic",
    "likely pathogenic",
    "uncertain significance",
    "likely benign",
    "benign",
]

rows = [
    json.loads(line)
    for line in (HERE / "all.jsonl").read_text().splitlines()
    if line.strip()
]

assert len({r["vcv"] for r in rows}) == len(rows), "duplicate vcv"
assert len({r["id"] for r in rows}) == len(rows), "duplicate id"
assert all(r["classification"] in TIERS for r in rows), "unknown classification"
assert all(r["star_rating"] >= 3 for r in rows), "star_rating < 3"
per_gene = Counter(r["gene_symbol"] for r in rows)
assert max(per_gene.values()) <= 8, "more than 8 variants for a gene"
assert (
    max(Counter((r["gene_symbol"], r["classification"]) for r in rows).values()) <= 3
), "more than 3 per gene per tier"

rng = random.Random(20261121)
dev, heldout = [], []
for tier in TIERS:
    group = sorted(
        (r for r in rows if r["classification"] == tier), key=lambda r: r["id"]
    )
    rng.shuffle(group)
    cut = round(len(group) * 0.7)
    dev += group[:cut]
    heldout += group[cut:]

for name, part in (("dev", dev), ("heldout", heldout)):
    part.sort(key=lambda r: r["id"])
    (HERE / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in part))

dev_ids, held_ids = {r["id"] for r in dev}, {r["id"] for r in heldout}
assert not dev_ids & held_ids, "dev and heldout overlap"
assert dev_ids | held_ids == {r["id"] for r in rows}, "split does not cover all.jsonl"

print(f"{'tier':<24}{'dev':>5}{'heldout':>9}{'all':>5}")
for tier in TIERS:
    d = sum(r["classification"] == tier for r in dev)
    h = sum(r["classification"] == tier for r in heldout)
    print(f"{tier:<24}{d:>5}{h:>9}{d + h:>5}")
print(f"{'total':<24}{len(dev):>5}{len(heldout):>9}{len(rows):>5}")
print(f"genes: {len(per_gene)}")
