"""Deterministic split: per result type, items 01 and 02 go to dev, item 03 to heldout."""

import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
rows = [json.loads(line) for line in (HERE / "all.jsonl").read_text().splitlines()]
held = [r for r in rows if r["id"].endswith("-03")]
dev = [r for r in rows if not r["id"].endswith("-03")]
assert len(rows) == 24 and len(dev) == 16 and len(held) == 8, (
    len(rows),
    len(dev),
    len(held),
)
assert set(Counter(r["result_type"] for r in dev).values()) == {2}
assert set(Counter(r["result_type"] for r in held).values()) == {1}
for name, part in (("dev", dev), ("heldout", held)):
    (HERE / f"{name}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in part)
    )
print("dev", len(dev), "heldout", len(held))
