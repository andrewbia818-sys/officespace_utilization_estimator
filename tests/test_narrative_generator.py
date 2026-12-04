# test the infrastructure narrative adapter and its factory
from application.estimate import run_estimation
from application.narrative import SYSTEM_PROMPT
from infrastructure.config import LLMConfig
from infrastructure.narrative import (
    LLMNarrativeGenerator,
    build_narrative_generator,
)


def _config(enabled=True):
    return LLMConfig(
        base_url="https://api.deepseek.com",
        model="deepseek-flash",
        api_key="test-key" if enabled else "",
        enabled=enabled,
    )


def test_disabled_config_returns_no_generator():
    assert build_narrative_generator(_config(enabled=False)) is None


def test_enabled_config_returns_llm_generator():
    generator = build_narrative_generator(_config(enabled=True))

    assert isinstance(generator, LLMNarrativeGenerator)


def test_llm_generator_sends_prompt_and_returns_content(
    sample_data, monkeypatch
):
    result = run_estimation(sample_data)
    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            captured["kwargs"] = kwargs

        def complete(self, system_prompt, user_prompt):
            captured["system_prompt"] = system_prompt
            captured["user_prompt"] = user_prompt
            return "Generated interpretation."

    monkeypatch.setattr("infrastructure.narrative.LLMClient", FakeClient)

    generator = build_narrative_generator(_config(enabled=True))
    assert generator is not None
    text = generator.generate(result)

    assert text == "Generated interpretation."
    assert captured["system_prompt"] == SYSTEM_PROMPT
    assert "Organization: Dewey Cheatem & Howe LLP" in captured["user_prompt"]
    assert captured["kwargs"]["max_tokens"] == 300
