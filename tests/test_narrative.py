# test executive narrative generation and fallback behaviour
from application.estimate import run_estimation
from application.narrative import (
    build_user_prompt,
    fallback_interpretation,
    generate_interpretation,
)
from domain.errors import EstimatorError


class _FakeGenerator:
    def __init__(self, text=None, error=None):
        self.text = text
        self.error = error
        self.calls = 0

    def generate(self, result):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.text


def _result(sample_data):
    return run_estimation(sample_data)


def test_build_user_prompt_contains_computed_metrics(sample_data):
    result = _result(sample_data)

    prompt = build_user_prompt(result)

    assert "Organization: Dewey Cheatem & Howe LLP" in prompt
    assert "Current sqft per employee: 125.0" in prompt
    assert "Estimated minimum effective sqft per employee: 154.76" in prompt
    assert "Estimated maximum effective sqft per employee: 306.6" in prompt
    assert "Target sqft per employee threshold: 100" in prompt


def test_no_generator_uses_fallback(sample_data):
    result = _result(sample_data)

    text = generate_interpretation(result)

    assert text == fallback_interpretation(result)


def test_generator_returns_text(sample_data):
    result = _result(sample_data)
    generator = _FakeGenerator(text="LLM written interpretation.")

    text = generate_interpretation(result, generator)

    assert text == "LLM written interpretation."
    assert generator.calls == 1


def test_generator_error_uses_fallback(sample_data):
    result = _result(sample_data)
    generator = _FakeGenerator(error=EstimatorError("boom"))

    text = generate_interpretation(result, generator)

    assert text == fallback_interpretation(result)


def test_invalid_generator_configuration_uses_fallback(sample_data):
    result = _result(sample_data)
    generator = _FakeGenerator(error=ValueError("invalid configuration"))

    text = generate_interpretation(result, generator)

    assert text == fallback_interpretation(result)


def test_empty_generator_response_uses_fallback(sample_data):
    result = _result(sample_data)
    generator = _FakeGenerator(text="   ")

    text = generate_interpretation(result, generator)

    assert text == fallback_interpretation(result)
