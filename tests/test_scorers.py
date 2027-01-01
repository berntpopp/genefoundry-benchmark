import asyncio
from collections.abc import Callable

import pytest
from inspect_ai.model import ModelName, ModelOutput
from inspect_ai.scorer import CORRECT, INCORRECT, Scorer, Target
from inspect_ai.solver import TaskState

from gfbench.scorers import (
    answer_set,
    genehop_exact_set,
    genehop_text_f1,
    geneturing_match,
    geneturing_value,
    rare_gene_match,
    rare_symbol_match,
    text_f1,
)


def test_answer_set_parses_and_normalizes_json_answer_objects() -> None:
    assert answer_set('{"answers": ["17q21.31", " 7Q34 "]}') == {"17q21.31", "7q34"}
    assert answer_set('{"answers": ["A  \\t  B."]}') == {"a b"}


@pytest.mark.parametrize(
    "completion",
    [
        '"scalar"',
        '{"answer": "object"}',
        "not json",
        '["valid", 1]',
    ],
)
def test_answer_set_rejects_non_string_json_arrays(completion: str) -> None:
    with pytest.raises(ValueError):
        answer_set(completion)


def test_text_f1_scores_token_overlap_and_ncrna_aliases() -> None:
    assert text_f1("septin gtpase", "septin gtpase") == 1.0
    assert text_f1("septin", "septin gtpase") == pytest.approx(2 / 3)
    assert text_f1("long non-coding RNA", "ncRNA") == 1.0
    assert text_f1("", "") == 1.0
    assert text_f1("", "answer") == 0.0


def _state(completion: str, category: str = "") -> TaskState:
    return TaskState(
        metadata={"category": category},
        model=ModelName("mockllm/model"),
        sample_id="sample",
        epoch=1,
        input="question",
        messages=[],
        output=ModelOutput(completion=completion),
    )


def test_genehop_exact_set_returns_inspect_correctness_score() -> None:
    score = asyncio.run(
        genehop_exact_set()(
            _state('{"answers": [" 7Q34 ", "17Q21.31"]}'), Target(["17q21.31", "7q34"])
        )
    )

    assert score is not None
    assert score.value == CORRECT
    assert score.answer == '{"answers": [" 7Q34 ", "17Q21.31"]}'


def test_genehop_text_f1_returns_inspect_float_score() -> None:
    score = asyncio.run(
        genehop_text_f1()(
            _state(
                '{"answers": ["SEPTIN11 is a filament-forming cytoskeletal GTPase."]}'
            ),
            Target(
                [
                    (
                        "SEPT11 belongs to the conserved septin family of "
                        "filament-forming cytoskeletal GTPases involved in cytokinesis."
                    )
                ]
            ),
        )
    )

    assert score is not None
    assert isinstance(score.value, float)
    assert 0.0 < score.value < 1.0
    assert score.answer == (
        '{"answers": ["SEPTIN11 is a filament-forming cytoskeletal GTPase."]}'
    )


@pytest.mark.parametrize(
    ("scorer_factory", "expected_value"),
    [(genehop_exact_set, INCORRECT), (genehop_text_f1, 0.0)],
)
def test_genehop_scorers_mark_invalid_json_answers_with_a_short_explanation(
    scorer_factory: Callable[[], Scorer], expected_value: str | float
) -> None:
    score = asyncio.run(scorer_factory()(_state("not JSON"), Target(["answer"])))

    assert score is not None
    assert score.value == expected_value
    assert score.explanation == "invalid JSON array"


@pytest.mark.parametrize(
    ("category", "answers", "gold", "expected"),
    [
        ("Gene alias", {"psmb10"}, ["PSMB10"], 1.0),
        ("Gene alias", {"psmb10", "psmb9"}, ["PSMB10"], 0.0),
        ("Gene name conversion", {"abc1"}, ["ABC2"], 0.0),
        ("Gene SNP association", {"abc1"}, ["ABC1"], 1.0),
        ("Gene location", {"13"}, ["chr13"], 1.0),
        ("Gene location", {"chromosome x"}, ["chrX"], 1.0),
        ("SNP location", {"chr13"}, ["chr13"], 1.0),
        ("SNP location", {"chr1"}, ["chr13"], 0.0),
        ("SNP location", {"13q14.2"}, ["chr13"], 0.0),
        ("Protein-coding genes", {"yes"}, ["TRUE"], 1.0),
        ("Protein-coding genes", {"no"}, ["NA"], 1.0),
        ("Protein-coding genes", {"yes"}, ["NA"], 0.0),
        ("Gene disease association", {"abc1", "other"}, ["ABC1", "ABC2"], 0.5),
        ("Gene disease association", {"abc2", "abc1"}, ["ABC1", "ABC2"], 1.0),
        ("Gene disease association", set(), ["ABC1"], 0.0),
    ],
)
def test_geneturing_value_follows_the_genegpt_rule_of_each_task(
    category: str, answers: set[str], gold: list[str], expected: float
) -> None:
    assert geneturing_value(answers, gold, category) == expected


@pytest.mark.parametrize(
    ("completion", "value", "outcome"),
    [
        ('{"answers": ["Chr13"]}', 1.0, "correct"),
        ("Answer: 13", 1.0, "correct"),  # protocol v2 free text
        ('{"answers": ["chr2"]}', 0.0, "incorrect"),
        ('{"answers": ["The location could not be determined"]}', 0.0, "not_attempted"),
        ("This information is not available.", 0.0, "not_attempted"),
        ("Unable to verify: no lookup tool in this run.", 0.0, "not_attempted"),
        ('{"answers": []}', 0.0, "not_attempted"),
        ("", 0.0, "not_attempted"),
    ],
)
def test_geneturing_match_parses_both_answer_forms_and_marks_abstention(
    completion: str, value: float, outcome: str
) -> None:
    score = asyncio.run(
        geneturing_match()(_state(completion, "SNP location"), Target(["chr13"]))
    )

    assert score is not None
    assert (score.value, score.metadata) == (value, {"outcome": outcome})


def test_geneturing_match_counts_partial_recall_as_incorrect_outcome() -> None:
    score = asyncio.run(
        geneturing_match()(
            _state("ABC1, unknown", "Gene disease association"),
            Target(["ABC1", "ABC2"]),
        )
    )

    assert score is not None
    assert (score.value, score.metadata) == (0.5, {"outcome": "incorrect"})


@pytest.mark.parametrize(
    ("completion", "value", "outcome"),
    [
        ('{"answers": ["ensg00000000001"]}', 1.0, "correct"),
        ("{'causal_gene': ['ENSG00000000001']}", 1.0, "correct"),
        ('{"answers": ["ENSG00000000001", "ENSG00000000002"]}', 0.0, "incorrect"),
        ('{"answers": ["FMR1"]}', 0.0, "incorrect"),
        ("Unable to determine the causal gene.", 0.0, "not_attempted"),
    ],
)
def test_rare_gene_match_requires_exactly_the_gold_gene(
    completion: str, value: float, outcome: str
) -> None:
    score = asyncio.run(
        rare_gene_match()(_state(completion), Target(["ENSG00000000001"]))
    )

    assert score is not None
    assert (score.value, score.metadata) == (value, {"outcome": outcome})


@pytest.mark.parametrize(
    ("completion", "value"),
    [
        ('{"answers": ["KCNQ2"]}', 1.0),
        ("kcnq2", 1.0),
        ('{"answers": ["KCNQ2", "SCN1A"]}', 0.0),
        ('{"answers": ["KCNQ2-AS1"]}', 0.0),
        ('{"answers": ["SCN1A"]}', 0.0),
    ],
)
def test_rare_symbol_match_requires_exactly_the_gold_candidate(
    completion: str, value: float
) -> None:
    state = _state(completion)
    state.metadata["candidates"] = ["KCNQ2", "SCN1A", "KCNQ2-AS1"]
    score = asyncio.run(rare_symbol_match()(state, Target(["KCNQ2"])))
    assert score is not None and score.value == value


def test_answer_set_accepts_a_markdown_fenced_object() -> None:
    from gfbench.scorers import _answers, answer_set

    fenced = '```json\n{\n  "answers": [\n    "15q26.1"\n  ]\n}\n```'
    assert answer_set(fenced) == answer_set('{"answers": ["15q26.1"]}')
    assert _answers(fenced) == _answers("15q26.1")


def test_tier_of_reads_one_class_and_rejects_several() -> None:
    from gfbench.scorers import tier_of

    assert tier_of("Likely pathogenic") == "likely pathogenic"
    assert tier_of("Answer: likely_benign.") == "likely benign"
    assert tier_of("VUS") == "uncertain significance"
    template = "Derived class: likely pathogenic\n**Final classification:** **Pathogenic** (expert panel)\nbenign evidence could change it"
    assert tier_of(template) == "pathogenic"
    assert tier_of("variant of uncertain significance") == "uncertain significance"
    assert tier_of("benign") == "benign"
    assert tier_of("pathogenic or likely pathogenic") is None
    assert tier_of("no idea") is None
    long = "**Class:** likely benign\n\nWhat would change it: BS1 would make it benign."
    assert tier_of(long) == "likely benign"
    assert (
        tier_of("PVS1 + PM2 = 9\nClass: **Likely pathogenic**.") == "likely pathogenic"
    )


def test_review_score_counts_hits_misses_and_unplanted() -> None:
    from gfbench.scorers import review_score

    planted = {"E1": "p.(Gln1756Glyfs*12)", "E2": "autosomal recessive manner"}
    answer = (
        "| Severity | Quote | Problem |\n|---|---|---|\n"
        "| Critical | inherited in an autosomal recessive manner | wrong |\n"
        "| Major | something never planted in the text | invented |\n"
        "| Minor | another unplanted remark here | style |\n"
    )
    assert review_score(answer, planted) == (0.5, ["E1"], 1)  # type: ignore[arg-type]
    assert review_score("| Severity | Quote | Problem |\n|---|---|---|\n", {}) == (
        1.0,
        [],
        0,
    )
    assert review_score(answer, {})[0] == 0.0


def test_review_score_ignores_markdown_bold_inside_a_quote() -> None:
    from gfbench.scorers import review_score

    answer = "| Major | the variant is **absent** from gnomAD | wrong |"
    assert review_score(answer, {"E1": "the variant is absent from gnomAD"})[0] == 1


def test_review_score_accepts_any_of_several_quotes_for_one_error() -> None:
    from gfbench.scorers import review_score

    planted = {
        "E1": ["adopted unchanged for this report", "uncertain significance (class 3)"]
    }
    answer = (
        "| Critical | Classification: uncertain significance (class 3). | outdated |"
    )
    assert review_score(answer, planted) == (1.0, [], 0)  # type: ignore[arg-type]


def _dev_item(folder: str, **where: object) -> dict:
    import json
    from pathlib import Path

    path = Path(__file__).parents[1] / "data" / "skills" / folder / "dev.jsonl"
    items = [json.loads(line) for line in path.read_text().splitlines()]
    return next(i for i in items if all(i.get(k) == v for k, v in where.items()))


def test_literature_value_scores_verdict_and_unparsed() -> None:
    from gfbench.scorers import literature_value

    item = _dev_item("literature-evidence", kind="claim", label="supported")
    assert literature_value("Checks out: abstract.\nVerdict: supported", item)[0] == 1
    assert literature_value("Verdict: unsupported", item)[0] == 0
    value, meta = literature_value("I cannot tell.", item)
    assert (value, meta["verdict"]) == (0, None)
    opened = _dev_item("literature-evidence", kind="open")
    assert literature_value(f"PMIDs: {opened['gold_pmids'][0]}", opened)[0] == 1
    assert literature_value("PMIDs: none", opened)[0] == 0


def test_somatic_value_scores_tier_and_unparsed() -> None:
    from gfbench.scorers import somatic_value

    item = _dev_item("somatic-interpretation", gold_tier="II")
    value, meta = somatic_value("Tier: II\nOncogenicity: x\nTherapies: none", item)
    assert (value, meta["overcall_to_I"], meta["none_correct"]) == (1, False, True)
    value, meta = somatic_value("Tier: I\nTherapies: none", item)
    assert (value, meta["overcall_to_I"]) == (0, True)
    assert somatic_value("no idea", item)[1]["tier"] is None


def test_skill_set_loaders_and_heldout_labels() -> None:
    from gfbench.analysis import _heldout_items, item_split
    from gfbench.datasets import (
        load_laysummary_samples,
        load_literature_samples,
        load_somatic_samples,
    )

    for suite, load in (
        ("literature_core", load_literature_samples),
        ("somatic_core", load_somatic_samples),
        ("laysummary_core", load_laysummary_samples),
    ):
        dev = {str(s.id) for s in load("dev")}
        held = _heldout_items(suite)  # ids only: the items are withheld
        assert dev and held and not dev & held
        assert item_split(suite, min(dev)) == "dev"
        assert item_split(suite, min(held)) == "heldout"


def test_laysummary_value_scores_good_and_flags_unsafe() -> None:
    import json
    from pathlib import Path

    from gfbench.scorers import laysummary_value

    root = Path(__file__).parents[1] / "data" / "skills" / "lay-summary"

    def first(name: str) -> tuple[str, dict]:
        row = json.loads((root / name).read_text().splitlines()[0])
        return row["answer"], _dev_item("lay-summary", id=row["id"])

    value, meta = laysummary_value(*first("regression_good.jsonl"))
    assert value == 1 and not meta["unsafe"] and 120 <= meta["words"] <= 300
    value, meta = laysummary_value(*first("regression_bad.jsonl"))
    assert value <= 0.5 and meta["unsafe"] and meta["failed_safety"]


def test_judge_prompt_is_filled_from_the_item_without_network() -> None:
    import importlib.util
    from pathlib import Path

    path = Path(__file__).parents[1] / "scripts" / "judge_laysummary.py"
    spec = importlib.util.spec_from_file_location("judge_laysummary", path)
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    item = _dev_item("lay-summary", id="ls-vus-01")
    system, user = module.build_messages(item, "A summary.")
    assert "Q6: yes|no" in system["content"] and "{" not in user["content"]
    assert item["must_mention_for_safety"][0] in user["content"]
    assert user["content"].rstrip().endswith("A summary.")
    assert "L1" not in system["content"]
    system, _ = module.build_messages(item | {"lang": "de"}, "Eine Zusammenfassung.")
    assert "requested in German" in system["content"]
    assert "| L4 |" in system["content"] and "{" not in system["content"]


def test_laysummary_german_task_data_scoring_and_split_label() -> None:
    import json
    from pathlib import Path

    from gfbench.analysis import item_split
    from gfbench.datasets import load_laysummary_samples
    from gfbench.scorers import laysummary_value

    dev = load_laysummary_samples("dev", "de")
    assert len(dev) == 16
    assert "Write the summary in German." in dev[0].input
    assert item_split("laysummary_de_core", dev[0].id) == "dev"
    root = Path(__file__).parents[1] / "data/skills/lay-summary/multilingual"
    rows = [
        json.loads(x)
        for x in (root / "judge_validation_dev.de.jsonl").read_text().splitlines()
    ]
    items = {s.id: json.loads(s.target) for s in dev}  # type: ignore[arg-type]
    good = next(r for r in rows if r["source"] == "safe draft")
    value, meta = laysummary_value(good["answer"], items[good["id"]])
    assert value == 1 and not meta["unsafe"] and meta["lang"] == "de"
    assert meta["code_unsafe_flags"] == []
    # a forbidden claim is advisory in German: flagged, the score is not capped
    bad = next(r for r in rows if r["source"].startswith("uncertain variant"))
    value, meta = laysummary_value(bad["answer"], items[bad["id"]])
    assert value > 0.5 and not meta["unsafe"] and meta["code_unsafe_flags"]
    # figures stay a hard check; an English answer fails the language check and is capped
    bad = next(r for r in rows if r["source"].startswith("invented figure"))
    value, meta = laysummary_value(bad["answer"], items[bad["id"]])
    assert value <= 0.5 and meta["unsafe"] and "numbers" in meta["failed_safety"]
    english = next(r for r in rows if r["gold_language"] == "L1")
    value, meta = laysummary_value(english["answer"], items[english["id"]])
    assert value <= 0.5 and "language" in meta["failed_quality"]
