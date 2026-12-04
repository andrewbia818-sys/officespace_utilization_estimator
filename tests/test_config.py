# test operational configuration loading
import pytest

from infrastructure.config import (
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RETRIES,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    DEFAULT_TIMEOUT,
    LLMConfig,
    MAX_RETRIES_LIMIT,
    MAX_TOKENS_LIMIT,
    load_llm_config,
)


def _clear_llm_env(monkeypatch):
    monkeypatch.setattr("infrastructure.config._load_dotenv", lambda: None)
    for name in [
        "LLM_BASE_URL",
        "LLM_MODEL",
        "LLM_API_KEY",
        "DEEPSEEK_API_KEY",
        "LLM_ENABLED",
        "LLM_TIMEOUT",
        "LLM_MAX_RETRIES",
        "LLM_MAX_TOKENS",
    ]:
        monkeypatch.delenv(name, raising=False)


def test_config_defaults_and_disabled_without_key(monkeypatch):
    _clear_llm_env(monkeypatch)

    config = load_llm_config()

    assert config.base_url == DEFAULT_BASE_URL
    assert config.model == DEFAULT_MODEL
    assert config.timeout == DEFAULT_TIMEOUT
    assert config.max_retries == DEFAULT_MAX_RETRIES
    assert config.max_tokens == DEFAULT_MAX_TOKENS
    assert config.enabled is False


def test_config_reads_overrides(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("LLM_BASE_URL", "https://opencode.ai/inference/openai/v1/")
    monkeypatch.setenv("LLM_MODEL", "deepseek-v4.1-flash")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_TIMEOUT", "5")
    monkeypatch.setenv("LLM_MAX_RETRIES", "0")
    monkeypatch.setenv("LLM_MAX_TOKENS", "128")

    config = load_llm_config()

    assert config.base_url == "https://opencode.ai/inference/openai/v1"
    assert config.model == "deepseek-v4.1-flash"
    assert config.api_key == "test-key"
    assert config.timeout == 5
    assert config.max_retries == 0
    assert config.max_tokens == 128
    assert config.enabled is True


def test_deepseek_api_key_is_accepted(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-key")

    config = load_llm_config()

    assert config.api_key == "deepseek-key"
    assert config.enabled is True


def test_config_can_be_disabled_with_key_present(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_ENABLED", "false")

    assert load_llm_config().enabled is False


def test_invalid_config_values_fall_back_to_defaults(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("LLM_BASE_URL", "ftp://example.com")
    monkeypatch.setenv("LLM_TIMEOUT", "-5")
    monkeypatch.setenv("LLM_MAX_RETRIES", "-1")
    monkeypatch.setenv("LLM_MAX_TOKENS", "0")

    config = load_llm_config()

    assert config.base_url == DEFAULT_BASE_URL
    assert config.timeout == DEFAULT_TIMEOUT
    assert config.max_retries == DEFAULT_MAX_RETRIES
    assert config.max_tokens == DEFAULT_MAX_TOKENS


def test_out_of_range_config_values_fall_back_to_defaults(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("LLM_MAX_RETRIES", str(MAX_RETRIES_LIMIT + 1))
    monkeypatch.setenv("LLM_MAX_TOKENS", str(MAX_TOKENS_LIMIT + 1))

    config = load_llm_config()

    assert config.max_retries == DEFAULT_MAX_RETRIES
    assert config.max_tokens == DEFAULT_MAX_TOKENS


def test_api_key_is_stripped(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("LLM_API_KEY", "  test-key  ")

    config = load_llm_config()

    assert config.api_key == "test-key"
    assert config.enabled is True


def test_direct_config_validation():
    with pytest.raises(ValueError, match="timeout"):
        LLMConfig(
            base_url=DEFAULT_BASE_URL,
            model=DEFAULT_MODEL,
            api_key="",
            timeout=0,
        )

    with pytest.raises(ValueError, match="max_retries"):
        LLMConfig(
            base_url=DEFAULT_BASE_URL,
            model=DEFAULT_MODEL,
            api_key="",
            max_retries=-1,
        )

    with pytest.raises(ValueError, match="max_tokens"):
        LLMConfig(
            base_url=DEFAULT_BASE_URL,
            model=DEFAULT_MODEL,
            api_key="",
            max_tokens=0,
        )
