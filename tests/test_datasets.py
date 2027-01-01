import json
import re
from pathlib import Path

import pytest
from inspect_ai.dataset import Sample

from gfbench import datasets


def _metadata(sample: Sample) -> dict[str, object]:
    assert sample.metadata is not None
    return sample.metadata


def _input(sample: Sample) -> str:
    assert isinstance(sample.input, str)
    return sample.input


def _target(sample: Sample) -> list[str]:
    assert isinstance(sample.target, list)
    return sample.target


def _copy_fixture(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, relative_path: str
) -> object:
    source_path = Path(__file__).resolve().parents[1] / "data" / relative_path
    destination_path = tmp_path / relative_path
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.loads(source_path.read_text())
    destination_path.write_text(json.dumps(payload))
    monkeypatch.setattr(datasets, "_DATA_ROOT", tmp_path)
    return payload


def test_load_marrvel_samples_uses_compatibility_manifest_order() -> None:
    samples = datasets.load_marrvel_samples()

    assert len(samples) == 26
    assert all(isinstance(sample, Sample) for sample in samples)
    assert [sample.id for sample in samples] == [
        f"marrvel-{index:03d}" for index in range(26)
    ]
    assert [_metadata(sample)["original_index"] for sample in samples] == [
        0,
        1,
        6,
        8,
        9,
        13,
        14,
        22,
        23,
        31,
        33,
        38,
        39,
        40,
        41,
        43,
        44,
        45,
        46,
        47,
        48,
        49,
        50,
        51,
        52,
        53,
    ]
    assert _input(samples[0]).startswith(
        "What gene is primarily associated with the variant NM_001045477.4:c.187C>T?"
    )
    assert _input(samples[0]).endswith(
        'Return only a JSON object with an "answers" array of answer strings.'
    )
    assert samples[0].target == "The genes associated include NUTM2G."
    assert samples[0].metadata == {
        "source": "marrvel",
        "original_index": 0,
        "name": "Gene for NM_001045477.4:c.187C>T",
        "category": "Gene and Variant Utilities",
    }
    assert all(
        set(_metadata(sample)) == {"source", "original_index", "name", "category"}
        for sample in samples
    )


def test_load_genehop_samples_selects_only_required_categories_in_order() -> None:
    samples = datasets.load_genehop_samples()

    assert len(samples) == 100
    assert all(isinstance(sample, Sample) for sample in samples)
    assert [_metadata(sample)["category"] for sample in samples] == (
        ["SNP gene function"] * 50 + ["Disease gene location"] * 50
    )
    assert all(_metadata(sample)["source"] == "genehop" for sample in samples)
    assert all(set(_metadata(sample)) == {"source", "category"} for sample in samples)


def test_load_genehop_samples_normalizes_targets_and_prompt_suffix() -> None:
    samples = datasets.load_genehop_samples()

    assert all(isinstance(sample.target, list) for sample in samples)
    assert all(
        all(isinstance(answer, str) for answer in _target(sample)) for sample in samples
    )
    assert all(
        _input(sample).endswith(
            'Return only a JSON object with an "answers" array of answer strings.'
        )
        for sample in samples
    )
    assert all(
        "Let's decompose the question" not in _input(sample) for sample in samples
    )


@pytest.mark.parametrize(
    ("loader_name", "relative_path", "payload", "field"),
    [
        (
            "load_marrvel_samples",
            "marrvel/compatible_ids.json",
            [{"reason": "missing index"}],
            "index",
        ),
        (
            "load_marrvel_samples",
            "marrvel/test_cases.json",
            [{"index": 0, "name": "name", "category": "category", "input": "input"}],
            "expected",
        ),
        (
            "load_genehop_samples",
            "genehop/genehop.json",
            {"SNP gene function": {"prompt": ["not", 1]}, "Disease gene location": {}},
            "answer",
        ),
    ],
)
def test_loaders_reject_malformed_or_missing_fixture_fields(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    loader_name: str,
    relative_path: str,
    payload: object,
    field: str,
) -> None:
    fixture_path = tmp_path / relative_path
    fixture_path.parent.mkdir(parents=True)
    fixture_path.write_text(json.dumps(payload))
    if relative_path == "marrvel/compatible_ids.json":
        test_cases_path = tmp_path / "marrvel" / "test_cases.json"
        test_cases_path.write_text(json.dumps([]))
    if relative_path == "marrvel/test_cases.json":
        manifest_path = tmp_path / "marrvel" / "compatible_ids.json"
        manifest_path.write_text(json.dumps([{"index": 0, "reason": "valid"}]))
    monkeypatch.setattr(datasets, "_DATA_ROOT", tmp_path)

    loader = getattr(datasets, loader_name)
    with pytest.raises(datasets.DatasetFormatError, match=field):
        loader()


def test_load_genehop_samples_rejects_unexpected_top_level_category(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    payload = _copy_fixture(monkeypatch, tmp_path, "genehop/genehop.json")
    assert isinstance(payload, dict)
    payload["unexpected category"] = {"prompt": "answer"}
    (tmp_path / "genehop" / "genehop.json").write_text(json.dumps(payload))

    with pytest.raises(datasets.DatasetFormatError, match="unexpected category"):
        datasets.load_genehop_samples()


def test_load_marrvel_samples_rejects_truncated_manifest(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    manifest = _copy_fixture(monkeypatch, tmp_path, "marrvel/compatible_ids.json")
    _copy_fixture(monkeypatch, tmp_path, "marrvel/test_cases.json")
    assert isinstance(manifest, list)
    (tmp_path / "marrvel" / "compatible_ids.json").write_text(json.dumps(manifest[:-1]))

    with pytest.raises(datasets.DatasetFormatError, match="26"):
        datasets.load_marrvel_samples()


@pytest.mark.parametrize("group_payload", [{}, None])
def test_load_genehop_samples_rejects_missing_or_short_required_group(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, group_payload: object
) -> None:
    payload = _copy_fixture(monkeypatch, tmp_path, "genehop/genehop.json")
    assert isinstance(payload, dict)
    if group_payload is None:
        del payload["SNP gene function"]
    else:
        payload["SNP gene function"] = group_payload
    (tmp_path / "genehop" / "genehop.json").write_text(json.dumps(payload))

    with pytest.raises(datasets.DatasetFormatError, match="SNP gene function"):
        datasets.load_genehop_samples()


def test_splits_are_disjoint_balanced_within_category_and_stable() -> None:
    from gfbench.datasets import load_genehop_samples

    everything = load_genehop_samples()
    dev, heldout = load_genehop_samples("dev"), load_genehop_samples("heldout")
    assert (len(dev), len(heldout)) == (52, 48)  # items 51, 52 forced to dev
    assert {s.input for s in dev}.isdisjoint({s.input for s in heldout})
    assert {s.input for s in dev} | {s.input for s in heldout} == {
        s.input for s in everything
    }
    for category, expected in (
        ("SNP gene function", 25),
        ("Disease gene location", 27),
    ):
        assert (
            sum(1 for s in dev if s.metadata and s.metadata["category"] == category)
            == expected
        )
    assert [s.input for s in dev] == [s.input for s in load_genehop_samples("dev")]
    with pytest.raises(ValueError):
        load_genehop_samples("test")


_GENETURING_TASKS = (
    "Gene alias",
    "Gene disease association",
    "Gene location",
    "Gene name conversion",
    "Protein-coding genes",
    "Gene SNP association",
    "SNP location",
)


def test_load_geneturing_samples_keeps_seven_tasks_with_stable_ids() -> None:
    samples = datasets.load_geneturing_samples()

    assert len(samples) == 350
    assert len({sample.id for sample in samples}) == 350
    assert samples[0].id == "geneturing-gene-alias-000"
    assert samples[-1].id == "geneturing-snp-location-049"
    assert tuple(dict.fromkeys(_metadata(s)["category"] for s in samples)) == (
        _GENETURING_TASKS
    )
    assert all(
        _input(s).endswith('"answers" array of answer strings.') for s in samples
    )
    assert all(_target(s) and all(_target(s)) for s in samples)
    # dev item: the source joins multi-gene gold with ", "
    dev = {s.id: s for s in datasets.load_geneturing_samples("dev")}
    assert _target(dev["geneturing-gene-disease-association-001"]) == [
        "SLC4A1",
        "ATP6V0A4",
    ]


def test_load_rare_samples_strips_source_output_format() -> None:
    samples = datasets.load_rare_samples()

    assert len(samples) == len({sample.id for sample in samples}) == 50
    assert all(
        s.id and str(s.id).startswith("rare-patient-gene-detection-") for s in samples
    )
    assert all("Output format" not in _input(s) for s in samples)
    assert all(len(_target(s)) == 1 and _target(s)[0] in _input(s) for s in samples)


@pytest.mark.parametrize(
    ("loader_name", "categories", "per_category"),
    [
        ("load_geneturing_samples", _GENETURING_TASKS, 25),
        ("load_rare_samples", ("patient_gene_detection",), 25),
    ],
)
def test_new_suite_splits_are_disjoint_and_balanced_within_category(
    loader_name: str, categories: tuple[str, ...], per_category: int
) -> None:
    loader = getattr(datasets, loader_name)
    dev, heldout = loader("dev"), loader("heldout")
    assert {s.id for s in dev}.isdisjoint({s.id for s in heldout})
    assert len(dev) + len(heldout) == len(loader())
    for part in (dev, heldout):
        for category in categories:
            assert (
                sum(1 for s in part if _metadata(s)["category"] == category)
                == per_category
            )


def test_load_geneturing_samples_rejects_schema_errors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "geneturing" / "geneturing.json"
    payload = _copy_fixture(monkeypatch, tmp_path, "geneturing/geneturing.json")
    assert isinstance(payload, dict)

    path.write_text(json.dumps(payload | {"unexpected category": {}}))
    with pytest.raises(datasets.DatasetFormatError, match="unexpected category"):
        datasets.load_geneturing_samples()

    path.write_text(json.dumps(payload | {"Gene alias": {"only one": "A"}}))
    with pytest.raises(datasets.DatasetFormatError, match="Gene alias.*exactly 50"):
        datasets.load_geneturing_samples()

    first = next(iter(payload["SNP location"]))
    path.write_text(
        json.dumps(payload | {"SNP location": payload["SNP location"] | {first: 7}})
    )
    with pytest.raises(datasets.DatasetFormatError, match="SNP location"):
        datasets.load_geneturing_samples()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"answer": "FMR1"}, "answer"),
        ({"prompt": "no trailer"}, "prompt"),
        ({"task_name": "other"}, "task_name"),
        ({"task_instance_id": "1"}, "task_instance_id"),
        (None, "exactly 50"),
    ],
)
def test_load_rare_samples_rejects_schema_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    change: dict[str, object] | None,
    message: str,
) -> None:
    payload = _copy_fixture(monkeypatch, tmp_path, "biomni/patient_gene_detection.json")
    assert isinstance(payload, list)
    broken = payload[1:] if change is None else [payload[0] | change, *payload[1:]]
    (tmp_path / "biomni" / "patient_gene_detection.json").write_text(json.dumps(broken))

    with pytest.raises(datasets.DatasetFormatError, match=message):
        datasets.load_rare_samples()


def test_every_suite_has_stable_unique_ids_across_splits() -> None:
    from gfbench import datasets

    for loader in (
        datasets.load_marrvel_samples,
        datasets.load_genehop_samples,
        datasets.load_geneturing_samples,
    ):
        ids = [sample.id for sample in loader()]
        assert None not in ids and len(set(ids)) == len(ids)
        halves = [s.id for split in ("dev", "heldout") for s in loader(split=split)]
        assert sorted(halves, key=str) == sorted(ids, key=str)
    assert [s.id for s in datasets.load_genehop_samples()] == list(range(1, 101))
    heldout = {s.id for s in datasets.load_genehop_samples(split="heldout")}
    assert not heldout & {51, 52, 53, 76}  # hand-traced items are never heldout


def test_rare_symbol_rendering_maps_every_candidate_one_to_one() -> None:
    from gfbench.datasets import load_rare_samples, rare_symbol_samples

    samples = load_rare_samples("all")
    rendered = rare_symbol_samples(samples)
    for before, after in zip(samples, rendered, strict=True):
        n = len(
            re.findall(r"ENSG\d{11}", str(before.input).split("Candidate genes:")[1])
        )
        assert after.metadata is not None
        assert len(after.metadata["candidates"]) == n
        assert after.target[0] in after.metadata["candidates"]
        assert (
            str(after.input).split("Candidate genes:")[0]
            == str(before.input).split("Candidate genes:")[0]
        )
