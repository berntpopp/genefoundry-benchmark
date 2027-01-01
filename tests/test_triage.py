from gfbench.triage import classify


def _kw(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "error": False, "limit": "", "data_calls": 2, "tool_errors": 0,
        "gold_keys": ["Q5VZR2"], "keys_in_trace": [],
    }  # fmt: skip
    return base | overrides


def test_classify_orders_infrastructure_model_tools_dataset() -> None:
    assert classify(**_kw(error=True)) == "infrastructure"  # type: ignore[arg-type]
    assert classify(**_kw(data_calls=0)) == "model:no_tool_use"  # type: ignore[arg-type]
    assert (
        classify(**_kw(keys_in_trace=["Q5VZR2"], limit="message"))  # type: ignore[arg-type]
        == "model:loop_with_answer_in_trace"
    )
    assert classify(**_kw(keys_in_trace=["Q5VZR2"])) == "model:synthesis_or_grader"  # type: ignore[arg-type]
    assert classify(**_kw(tool_errors=1)) == "tools:error_or_upstream"  # type: ignore[arg-type]
    assert classify(**_kw()) == "dataset_or_tools:gold_not_returned"  # type: ignore[arg-type]
    assert classify(**_kw(gold_keys=[])) == "unclassified:non_identifier_gold"  # type: ignore[arg-type]
