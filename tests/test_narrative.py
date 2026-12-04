# test executive narrative generation and fallback behaviour
from application.estimate import run_estimation
from application.narrative import (
    build_user_prompt,
    fallback_interpretation,
    generate_interpretation,
)
from infrastructure.config import LLMConfig
from infrastructure.llm_client import LLMError


def _config(enabled=True):
    return LLMConfig(
        base_url="https://api.deepseek.com",
        model="deepseek-flash",
        api_key="test-key" if enabled else "",
        enabled=enabled,
    )


def _result(sample_data):
    return run_estimation(sample_data, _config(enabled=False))


def test_build_user_prompt_contains_computed_metrics(sample_data):
    result = _result(sample_data)

    prompt = build_user_prompt(result)

    assert "Organization: Dewey Cheatem & Howe LLP" in prompt
    assert "Current sqft per employee: 125.0" in prompt
    assert "Estimated minimum effective sqft per employee: 154.76" in prompt
    assert "Estimated maximum effective sqft per employee: 306.6" in prompt
    assert "Target sqft per employee threshold: 100" in prompt


def test_disabled_config_uses_fallback_without_calling_llm(
    sample_data, monkeypatch
):
    result = _result(sample_data)

    def fail(*args, **kwargs):
        raise AssertionError("LLM should not be called when disabled")

    monkeypatch.setattr("application.narrative.LLMClient", fail)

    text = generate_interpretation(result, _config(enabled=False))

    assert text == fallback_interpretation(result)


def test_enabled_config_returns_llm_text(sample_data, monkeypatch):
    result = _result(sample_data)

    class FakeClient:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            assert kwargs["max_tokens"] == 300

        def complete(self, system_prompt, user_prompt):
            assert "do not recalculate" in system_prompt.lower()
            assert "Dewey Cheatem & Howe LLP" in user_prompt
            return "LLM written interpretation."

    monkeypatch.setattr("application.narrative.LLMClient", FakeClient)

    text = generate_interpretation(result, _config(enabled=True))

    assert text == "LLM written interpretation."


def test_invalid_client_configuration_uses_fallback(sample_data, monkeypatch):
    result = _result(sample_data)

    class InvalidClient:
        def __init__(self, **kwargs):
            raise ValueError("invalid configuration")

    monkeypatch.setattr("application.narrative.LLMClient", InvalidClient)

    text = generate_interpretation(result, _config(enabled=True))

    assert text == fallback_interpretation(result)


def test_llm_failure_uses_fallback(sample_data, monkeypatch):
    result = _result(sample_data)

    class FailingClient:
        def __init__(self, **kwargs):
            pass

        def complete(self, system_prompt, user_prompt):
            raise LLMError("boom")

    monkeypatch.setattr("application.narrative.LLMClient", FailingClient)

    text = generate_interpretation(result, _config(enabled=True))

    assert text == fallback_interpretation(result)
