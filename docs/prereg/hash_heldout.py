"""Hash the held-out sets the W3 and W4 protocols use. No item is printed.

    PYTHONPATH=src python docs/prereg/hash_heldout.py > docs/prereg/heldout_hashes.tsv

Three hashes per set:
- sha256_ids: the sorted id list (as before);
- sha256_items: canonical items, the sorted JSON lines [id, input, target];
- sha256_files: the whole source file(s), sha256 of "<file sha256>  <name>" lines.
A run whose items or files hash differently is not the preregistered run. Sealed W4 files kept
outside the repository until their run are read from $W4_SEALED_DIR when it is set; otherwise
their line is copied from the announcement (logbook) by hand.
"""

import hashlib
import json
import os
from collections.abc import Callable
from pathlib import Path

from inspect_ai.dataset import Sample

from gfbench.datasets import (
    load_geneturing_samples,
    load_rare_samples,
    load_reportreview_samples,
)

DATA = Path(__file__).resolve().parents[2] / "data"
RR = DATA / "skills" / "report-review"
RARE = [DATA / "biomni" / "patient_gene_detection.json", DATA / "biomni" / "rare_ensembl_to_hgnc_symbol.json"]


def _jsonl(path: Path, id_key: str = "id") -> list[Sample]:
    """W4 item files: input = prompt, target = the rest of the record."""
    out = []
    for line in path.read_text().splitlines():
        rec = json.loads(line)
        out.append(Sample(id=rec[id_key], input=rec["prompt"], target=line))
    return out


def _rr_files(split: str) -> list[Path]:
    names = json.loads((RR / "split.json").read_text())[split]
    keys = sorted(RR.glob("answer-key*.md"))
    return [RR / "split.json", *keys, *(RR / f"{n}.md" for n in names), RR / "score.py"]


SETS: dict[str, tuple[Callable[[], list[Sample]], list[Path]]] = {
    "geneturing.heldout": (lambda: load_geneturing_samples("heldout"), [DATA / "geneturing" / "geneturing.json"]),
    "geneturing.dev": (lambda: load_geneturing_samples("dev"), [DATA / "geneturing" / "geneturing.json"]),
    "rare.heldout": (lambda: load_rare_samples("heldout"), RARE),
    "rare.dev": (lambda: load_rare_samples("dev"), RARE),
    "reportreview.heldout": (lambda: load_reportreview_samples("heldout"), _rr_files("heldout")),
    "reportreview.heldout2": (lambda: load_reportreview_samples("heldout2"), _rr_files("heldout2")),
    "reportreview.heldout3": (lambda: load_reportreview_samples("heldout3"), _rr_files("heldout3")),
    "reportreview.dev": (lambda: load_reportreview_samples("dev"), _rr_files("dev")),
}
for fam in ("riskcalc", "blat", "pcr", "hgvs", "liftover", "clinvar"):  # W4 development sets
    if (dev := DATA / "w4" / fam / "dev.jsonl").exists():
        SETS[f"w4.{fam}.dev"] = (lambda p=dev: _jsonl(p), [dev])
if sealed := os.environ.get("W4_SEALED_DIR"):
    for fam in ("riskcalc", "blat", "pcr", "hgvs", "liftover", "clinvar"):
        path = Path(sealed) / fam / "heldout.jsonl"
        if path.exists():
            SETS[f"w4.{fam}.heldout"] = (lambda p=path: _jsonl(p), [path])


def _sha(text: bytes) -> str:
    return hashlib.sha256(text).hexdigest()


def _canonical(s: Sample) -> str:
    target = s.target if isinstance(s.target, str) else json.dumps(s.target)
    inp = s.input if isinstance(s.input, str) else json.dumps([m.model_dump() for m in s.input])
    return json.dumps([str(s.id), inp, target], ensure_ascii=False)


print("set\tn\tsha256_ids\tsha256_items\tsha256_files")
for name, (load, files) in SETS.items():
    samples = load()
    ids = sorted(str(s.id) for s in samples)
    assert len(ids) == len(set(ids)), f"duplicate ids in {name}"
    items = "\n".join(sorted(_canonical(s) for s in samples))
    manifest = "\n".join(f"{_sha(f.read_bytes())}  {f.name}" for f in sorted(files))
    print(
        f"{name}\t{len(ids)}\t{_sha('\n'.join(ids).encode())}\t{_sha(items.encode())}"
        f"\t{_sha(manifest.encode())}"
    )
