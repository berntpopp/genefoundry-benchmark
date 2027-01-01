"""OpenRouter provider pinning (W4 M4), checked offline: no call is made."""

import importlib

import pytest

from gfbench.tasks import common


def test_provider_pin_values() -> None:
    assert common.provider_pin("") == {}
    assert common.provider_pin("Anthropic") == {
        "provider": {"order": ["Anthropic"], "allow_fallbacks": False}
    }
    assert common.provider_pin(" OpenAI , Azure ")["provider"]["order"] == [
        "OpenAI",
        "Azure",
    ]


def test_generation_config_carries_the_pin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GFBENCH_PROVIDER_ORDER", "Anthropic")
    pinned = importlib.reload(common)
    try:
        assert pinned.GENERATION_CONFIG.extra_body == {
            "provider": {"order": ["Anthropic"], "allow_fallbacks": False}
        }
        assert pinned.GENERATION_CONFIG.temperature == 0
    finally:
        monkeypatch.delenv("GFBENCH_PROVIDER_ORDER")
        importlib.reload(common)
    assert common.GENERATION_CONFIG.extra_body is None
