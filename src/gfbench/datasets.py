"""Adapters that turn pinned benchmark fixtures into Inspect samples."""

import hashlib
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from inspect_ai.dataset import Sample

__all__ = [
    "DatasetFormatError",
    "load_genehop_samples",
    "load_geneturing_samples",
    "load_marrvel_samples",
    "load_rare_samples",
    "select_split",
]

_DATA_ROOT = Path(__file__).resolve().parents[2] / "data"
_MARRVEL_SAMPLE_COUNT = 26
_GENEHOP_CATEGORIES = ("SNP gene function", "Disease gene location")
_GENEHOP_FIXTURE_CATEGORIES = (
    "sequence gene alias",
    "Disease gene location",
    "SNP gene function",
)
_GENEHOP_GROUP_SIZE = 50
_GENEHOP_SUFFIX = 'Return only a JSON object with an "answers" array of answer strings.'
_MARRVEL_SUFFIX = 'Return only a JSON object with an "answers" array of answer strings.'
_GENETURING_CATEGORIES = (
    "Gene alias",
    "Gene disease association",
    "Gene location",
    "Gene name conversion",
    "Protein-coding genes",
    "Gene SNP association",
    "SNP location",
)
# the two alignment tasks need BLAST/BLAT, which the fleet does not have
_GENETURING_FIXTURE_CATEGORIES = (
    *_GENETURING_CATEGORIES,
    "Human genome DNA aligment",
    "Multi-species DNA aligment",
)
_GENETURING_GROUP_SIZE = 50
_RARE_TASK = "patient_gene_detection"
_RARE_SAMPLE_COUNT = 50
# replaced by the shared answers-array suffix so one submit format serves every suite
_RARE_OUTPUT_FORMAT = "Output format: {'causal_gene': [gene1]}"
_ENSEMBL_GENE_ID = re.compile(r"ENSG\d{11}")
_GENEHOP_DECOMPOSITION_SUFFIX = (
    " Let's decompose the question to sub-questions and solve them step by step."
)


class DatasetFormatError(ValueError):
    """Raised when a pinned benchmark fixture does not have its expected schema."""


def load_marrvel_samples(split: str = "all") -> list[Sample]:
    """Load MARRVEL cases in the pinned compatibility-manifest order."""
    manifest = _expect_list(
        _read_json(_DATA_ROOT / "marrvel" / "compatible_ids.json"),
        "marrvel compatible_ids.json",
    )
    test_cases = _expect_list(
        _read_json(_DATA_ROOT / "marrvel" / "test_cases.json"),
        "marrvel test_cases.json",
    )

    cases_by_index: dict[int, dict[str, Any]] = {}
    for position, raw_case in enumerate(test_cases):
        case = _expect_dict(raw_case, f"marrvel test_cases.json[{position}]")
        index = _expect_int(case, "index", f"marrvel test_cases.json[{position}]")
        if index in cases_by_index:
            raise DatasetFormatError(
                f"marrvel test_cases.json has duplicate index {index}"
            )
        _expect_str(case, "name", f"marrvel test_cases.json[{position}]")
        _expect_str(case, "category", f"marrvel test_cases.json[{position}]")
        _expect_str(case, "input", f"marrvel test_cases.json[{position}]")
        _expect_str(case, "expected", f"marrvel test_cases.json[{position}]")
        cases_by_index[index] = case

    samples: list[Sample] = []
    seen_indexes: set[int] = set()
    for position, raw_manifest_item in enumerate(manifest):
        context = f"marrvel compatible_ids.json[{position}]"
        manifest_item = _expect_dict(raw_manifest_item, context)
        index = _expect_int(manifest_item, "index", context)
        _expect_str(manifest_item, "reason", context)
        if index in seen_indexes:
            raise DatasetFormatError(
                f"marrvel compatible_ids.json has duplicate index {index}"
            )
        seen_indexes.add(index)
        if index not in cases_by_index:
            raise DatasetFormatError(
                f"marrvel compatible_ids.json[{position}].index {index} is absent from "
                "marrvel test_cases.json"
            )

        case = cases_by_index[index]
        samples.append(
            Sample(
                id=f"marrvel-{position:03d}",
                input=f"{cast(str, case['input'])}\n\n{_MARRVEL_SUFFIX}",
                target=cast(str, case["expected"]),
                metadata={
                    "source": "marrvel",
                    "original_index": index,
                    "name": cast(str, case["name"]),
                    "category": cast(str, case["category"]),
                },
            )
        )
    if len(samples) != _MARRVEL_SAMPLE_COUNT:
        raise DatasetFormatError(
            "marrvel compatible_ids.json must contain exactly "
            f"{_MARRVEL_SAMPLE_COUNT} compatible records"
        )
    return select_split(samples, split)


def load_genehop_samples(split: str = "all") -> list[Sample]:
    """Load the two supported GeneHop categories in a stable category order."""
    dataset = _expect_dict(
        _read_json(_DATA_ROOT / "genehop" / "genehop.json"),
        "genehop genehop.json",
    )
    unknown_categories = set(dataset) - set(_GENEHOP_FIXTURE_CATEGORIES)
    if unknown_categories:
        raise DatasetFormatError(
            "genehop genehop.json has unexpected category keys: "
            + ", ".join(sorted(unknown_categories))
        )

    samples: list[Sample] = []
    for category in _GENEHOP_CATEGORIES:
        prompts = _expect_dict(
            dataset.get(category), f"genehop genehop.json.{category}"
        )
        samples_before = len(samples)
        for prompt, raw_answer in prompts.items():
            if not isinstance(prompt, str):
                raise DatasetFormatError(
                    f"genehop genehop.json.{category} has a non-string prompt key"
                )
            target = _normalize_genehop_answer(raw_answer, category, prompt)
            samples.append(
                Sample(
                    # explicit, equal to Inspect's automatic 1-based id, so an item
                    # keeps its id when only the dev or heldout half is run
                    id=len(samples) + 1,
                    input=f"{_genehop_question(prompt)}\n\n{_GENEHOP_SUFFIX}",
                    target=target,
                    metadata={"source": "genehop", "category": category},
                )
            )
        if len(samples) - samples_before != _GENEHOP_GROUP_SIZE:
            raise DatasetFormatError(
                f"genehop genehop.json.{category} must contain exactly "
                f"{_GENEHOP_GROUP_SIZE} records"
            )
    if len(samples) != len(_GENEHOP_CATEGORIES) * _GENEHOP_GROUP_SIZE:
        raise DatasetFormatError(
            "genehop genehop.json must contain exactly 100 records"
        )
    return select_split(samples, split)


def load_geneturing_samples(split: str = "all") -> list[Sample]:
    """Load the GeneTuring tasks the fleet can answer, in a stable task order."""
    dataset = _expect_dict(
        _read_json(_DATA_ROOT / "geneturing" / "geneturing.json"),
        "geneturing geneturing.json",
    )
    unknown_categories = set(dataset) - set(_GENETURING_FIXTURE_CATEGORIES)
    if unknown_categories:
        raise DatasetFormatError(
            "geneturing geneturing.json has unexpected category keys: "
            + ", ".join(sorted(unknown_categories))
        )

    samples: list[Sample] = []
    for category in _GENETURING_CATEGORIES:
        context = f"geneturing geneturing.json.{category}"
        prompts = _expect_dict(dataset.get(category), context)
        if len(prompts) != _GENETURING_GROUP_SIZE:
            raise DatasetFormatError(
                f"{context} must contain exactly {_GENETURING_GROUP_SIZE} records"
            )
        slug = category.casefold().replace(" ", "-")
        for position, prompt in enumerate(prompts):
            answer = _expect_str(prompts, prompt, context)
            samples.append(
                Sample(
                    id=f"geneturing-{slug}-{position:03d}",
                    input=f"{prompt}\n\n{_GENEHOP_SUFFIX}",
                    # the source joins multi-gene gold with ", " (GeneGPT evaluate.py)
                    target=answer.split(", "),
                    metadata={"source": "geneturing", "category": category},
                )
            )
    return select_split(samples, split)


def load_rare_samples(split: str = "all") -> list[Sample]:
    """Load Biomni-Eval1 patient gene detection: HPO terms and candidates -> causal gene."""
    records = _expect_list(
        _read_json(_DATA_ROOT / "biomni" / "patient_gene_detection.json"),
        "biomni patient_gene_detection.json",
    )
    samples: list[Sample] = []
    seen_ids: set[int] = set()
    for position, raw_record in enumerate(records):
        context = f"biomni patient_gene_detection.json[{position}]"
        record = _expect_dict(raw_record, context)
        instance_id = _expect_int(record, "task_instance_id", context)
        if instance_id in seen_ids:
            raise DatasetFormatError(
                f"{context}.task_instance_id {instance_id} is a duplicate"
            )
        seen_ids.add(instance_id)
        if _expect_str(record, "task_name", context) != _RARE_TASK:
            raise DatasetFormatError(f"{context}.task_name must be {_RARE_TASK}")
        prompt = _expect_str(record, "prompt", context).strip()
        answer = _expect_str(record, "answer", context)
        if not prompt.endswith(_RARE_OUTPUT_FORMAT):
            raise DatasetFormatError(
                f"{context}.prompt must end with the source output format"
            )
        if not _ENSEMBL_GENE_ID.fullmatch(answer) or answer not in prompt:
            raise DatasetFormatError(
                f"{context}.answer must be one Ensembl gene id from the candidates"
            )
        question = prompt.removesuffix(_RARE_OUTPUT_FORMAT).rstrip()
        samples.append(
            Sample(
                id=f"rare-patient-gene-detection-{instance_id:03d}",
                input=f"{question}\n\n{_GENEHOP_SUFFIX}",
                target=[answer],
                metadata={
                    "source": "biomni_eval1",
                    "category": _RARE_TASK,
                    "original_index": instance_id,
                },
            )
        )
    if len(samples) != _RARE_SAMPLE_COUNT:
        raise DatasetFormatError(
            "biomni patient_gene_detection.json must contain exactly "
            f"{_RARE_SAMPLE_COUNT} records"
        )
    return select_split(samples, split)


def rare_symbol_samples(samples: list[Sample]) -> list[Sample]:
    """The same cases with candidates as approved HGNC symbols (bench issue #69).

    Mapped offline (data/biomni/rare_ensembl_to_hgnc_symbol.json, pinned HGNC file); an id
    with no current gene stays as given. Target becomes the gold gene's rendering, and the
    rendered candidates go to metadata for the scorer.
    """
    mapping = _expect_dict(
        _read_json(_DATA_ROOT / "biomni" / "rare_ensembl_to_hgnc_symbol.json"),
        "rare_ensembl_to_hgnc_symbol.json",
    )["map"]
    out = []
    for sample in samples:
        text = str(sample.input)
        head, tail = text.split("Candidate genes:", 1)
        ids = _ENSEMBL_GENE_ID.findall(tail)
        rendered = [mapping.get(i, i) for i in ids]
        if len(set(rendered)) != len(ids):
            raise DatasetFormatError(f"{sample.id}: candidates do not map one to one")
        for i, r in zip(ids, rendered, strict=True):
            tail = tail.replace(i, r)
        gold = mapping.get(sample.target[0], sample.target[0])
        out.append(
            Sample(
                id=sample.id,
                input=head + "Candidate genes:" + tail,
                target=[gold],
                metadata={**(sample.metadata or {}), "candidates": rendered},
            )
        )
    return out


# Traces of these items were read on 2026-11-18 before the split existed, so they can
# never count as heldout whatever their hash says.
_INSPECTED_BEFORE_SPLIT = {("genehop", 51), ("genehop", 52)}


def _inspected(sample: Sample) -> bool:
    return ((sample.metadata or {}).get("source"), sample.id) in _INSPECTED_BEFORE_SPLIT


def select_split(samples: list[Sample], split: str) -> list[Sample]:
    """Return the ``dev`` half, the ``heldout`` half, or ``all`` samples.

    The halves are fixed by question text and balanced within each category: per
    category, samples are ranked by the SHA-256 of their input and alternate dev,
    heldout. Traces of heldout samples must not be read while tools or prompts are
    being changed; only their aggregate scores are reported.
    """
    if split == "all":
        return samples
    if split not in ("dev", "heldout"):
        raise ValueError(f"unknown split {split!r}; expected 'all', 'dev' or 'heldout'")
    by_category: dict[str, list[Sample]] = defaultdict(list)
    for sample in samples:
        by_category[str((sample.metadata or {}).get("category", ""))].append(sample)
    keep: set[int] = set()
    for group in by_category.values():
        ranked = sorted(
            group, key=lambda s: hashlib.sha256(str(s.input).encode()).hexdigest()
        )
        keep.update(id(s) for s in ranked[(0 if split == "dev" else 1) :: 2])
    return [
        sample
        for sample in samples
        if (split == "dev" if _inspected(sample) else id(sample) in keep)
    ]


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text())
    except FileNotFoundError as error:
        raise DatasetFormatError(f"missing fixture file: {path}") from error
    except json.JSONDecodeError as error:
        raise DatasetFormatError(f"invalid JSON in fixture file: {path}") from error


def _expect_dict(value: Any, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise DatasetFormatError(f"{context} must be an object")
    return cast(dict[str, Any], value)


def _expect_list(value: Any, context: str) -> list[Any]:
    if not isinstance(value, list):
        raise DatasetFormatError(f"{context} must be an array")
    return value


def _expect_int(record: dict[str, Any], field: str, context: str) -> int:
    value = record.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise DatasetFormatError(f"{context}.{field} must be an integer")
    return value


def _expect_str(record: dict[str, Any], field: str, context: str) -> str:
    value = record.get(field)
    if not isinstance(value, str):
        raise DatasetFormatError(f"{context}.{field} must be a string")
    return value


def _normalize_genehop_answer(answer: Any, category: str, prompt: str) -> list[str]:
    context = f"genehop genehop.json.{category}[{prompt!r}].answer"
    if isinstance(answer, str):
        return [answer]
    if not isinstance(answer, list):
        raise DatasetFormatError(f"{context} must be a string or an array of strings")
    if not all(isinstance(item, str) for item in answer):
        raise DatasetFormatError(f"{context} must be an array of strings")
    return answer


def _genehop_question(prompt: str) -> str:
    """Remove source working instructions that conflict with direct-answer scoring."""
    return prompt.removesuffix(_GENEHOP_DECOMPOSITION_SUFFIX)


_TIERS = (
    "pathogenic",
    "likely pathogenic",
    "uncertain significance",
    "likely benign",
    "benign",
)


def load_classification_samples(split: str = "all") -> list[Sample]:
    """Load the expert-panel ClinVar gold set: variant -> five-tier germline class."""
    root = _DATA_ROOT / "skills" / "germline-classification"
    names = {"all": ["dev", "heldout"], "dev": ["dev"], "heldout": ["heldout"]}[split]
    samples = []
    for name in names:
        for line in (root / f"{name}.jsonl").read_text().splitlines():
            record = json.loads(line)
            if record["classification"] not in _TIERS:
                raise DatasetFormatError(f"{record['id']}: unknown tier")
            samples.append(
                Sample(
                    id=record["id"],
                    input=f"Variant: {record['hgvs']}\nGene: {record['gene_symbol']}",
                    target=record["classification"],
                )
            )
    return samples


def load_reportreview_samples(split: str = "all") -> list[Sample]:
    """Load the synthetic lab reports with planted errors; target = JSON {error id: [quotes]}.

    An error id may have several key rows: the planted sentence and sentences that state
    the same error elsewhere in the report (a finding on any of them counts).
    """
    root = _DATA_ROOT / "skills" / "report-review"
    names = json.loads((root / "split.json").read_text())
    wanted = names["dev"] + names["heldout"] if split == "all" else names[split]
    planted: dict[str, dict[str, list[str]]] = {name: {} for name in wanted}
    # the second held-out batch has its own key file, out of sight of the development key
    for key in sorted(root.glob("answer-key*.md")):
        for line in key.read_text().splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 5 and cells[1] in planted:
                planted[cells[1]].setdefault(cells[0], []).append(cells[2])
    return [
        Sample(
            id=name,
            input=(root / f"{name}.md").read_text(),
            target=json.dumps(planted[name]),
        )
        for name in wanted
    ]


def _load_skill_set(folder: str, split: str) -> list[Sample]:
    """Items of a skill test set: input is the item's prompt, target the whole gold record."""
    root = _DATA_ROOT / "skills" / folder
    names = {"all": ["dev", "heldout"], "dev": ["dev"], "heldout": ["heldout"]}[split]
    return [
        Sample(id=record["id"], input=record["prompt"], target=line)
        for name in names
        for line in (root / f"{name}.jsonl").read_text().splitlines()
        if (record := json.loads(line))
    ]


def load_literature_samples(split: str = "all") -> list[Sample]:
    """Load the claim + PMID items (and open PMID items) of the literature-evidence set."""
    return _load_skill_set("literature-evidence", split)


def load_somatic_samples(split: str = "all") -> list[Sample]:
    """Load the tumour type + variant items of the somatic-interpretation set."""
    return _load_skill_set("somatic-interpretation", split)


def load_laysummary_samples(split: str = "all", lang: str = "en") -> list[Sample]:
    """Load the result + verified-facts inputs of the lay-summary set.

    lang other than "en" reads data/skills/lay-summary/multilingual/<split>.<lang>.jsonl,
    where the prompt asks for the summary in that language.
    """
    if lang == "en":
        return _load_skill_set("lay-summary", split)
    root = _DATA_ROOT / "skills" / "lay-summary" / "multilingual"
    names = {"all": ["dev", "heldout"], "dev": ["dev"], "heldout": ["heldout"]}[split]
    return [
        Sample(id=record["id"], input=record["prompt"], target=line)
        for name in names
        for line in (root / f"{name}.{lang}.jsonl").read_text().splitlines()
        if (record := json.loads(line))
    ]


def load_w4_samples(family: str, split: str = "dev") -> list[Sample]:
    """W4 family items (docs/prereg/): input = the item's prompt.

    Target: the record's ``target`` string where it has one (e.g. a five-tier class), else the
    whole record as JSON for scorers that need its fields. Development items live in
    ``data/w4/<family>/dev.jsonl``; sealed items stay outside the repository until their run,
    in ``$GFBENCH_W4_SEALED_DIR/<family>/heldout.jsonl``.
    """
    if split == "dev":
        path = _DATA_ROOT / "w4" / family / "dev.jsonl"
    elif split == "heldout":
        sealed = os.environ.get("GFBENCH_W4_SEALED_DIR")
        if not sealed:
            raise ValueError("set GFBENCH_W4_SEALED_DIR for a sealed W4 run")
        path = Path(sealed) / family / "heldout.jsonl"
    else:
        raise ValueError(f"unknown split {split!r}; expected 'dev' or 'heldout'")
    samples = []
    for line in path.read_text().splitlines():
        record = json.loads(line)
        target = record.get("target")
        samples.append(
            Sample(
                id=record["id"],
                input=record["prompt"],
                target=target if isinstance(target, str) else line,
            )
        )
    return samples


def load_e1_curation_samples(split: str = "all") -> list[Sample]:
    """E1 curation items (docs/prereg/E1_plugins.md): sets A (NDD) and B (kidney).

    dev: data/w3/e1/dev.jsonl (committed). heldout: the sealed file outside the repository,
    whose path is in GFBENCH_E1_SEALED; code reads it, nobody opens it. Without the variable
    the held-out part is empty, so analysis of development logs works without the file; the
    E1 task and e1_analysis.py refuse a held-out run without it.
    """
    import os

    paths = []
    if split in ("all", "dev"):
        paths.append(_DATA_ROOT / "w3" / "e1" / "dev.jsonl")
    if split in ("all", "heldout") and (sealed := os.environ.get("GFBENCH_E1_SEALED")):
        paths.append(Path(sealed).expanduser())
    return [
        Sample(
            id=record["id"],
            input=record["input"],
            target=record["target"],
            metadata={
                "type": record["metadata"]["type"],
                "set": record["metadata"]["set"],
            },
        )
        for path in paths
        for line in path.read_text().splitlines()
        if (record := json.loads(line))
    ]
