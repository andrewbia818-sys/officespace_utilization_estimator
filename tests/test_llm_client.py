# test the OpenAI-compatible LLM client without making network calls
import urllib.error

import pytest

from infrastructure.llm_client import LLMClient, LLMError


def _client(transport, max_retries=0):
    return LLMClient(
        base_url="https://api.deepseek.com/",
        api_key="test-key",
        model="deepseek-flash",
        timeout=5,
        max_retries=max_retries,
        transport=transport,
    )


def test_complete_builds_request_and_returns_content():
    captured = {}

    def transport(url, headers, payload, timeout):
        captured["url"] = url
        captured["headers"] = headers
        captured["payload"] = payload
        captured["timeout"] = timeout
        return {"choices": [{"message": {"content": "  Summary text.  "}}]}

    result = _client(transport).complete("system", "user")

    assert result == "Summary text."
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["payload"]["model"] == "deepseek-flash"
    assert captured["payload"]["max_tokens"] == 300
    assert captured["payload"]["messages"] == [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "user"},
    ]


def test_client_rejects_invalid_configuration():
    with pytest.raises(ValueError, match="timeout"):
        LLMClient(
            base_url="https://api.deepseek.com",
            api_key="test-key",
            model="deepseek-flash",
            timeout=0,
        )

    with pytest.raises(ValueError, match="max_retries"):
        LLMClient(
            base_url="https://api.deepseek.com",
            api_key="test-key",
            model="deepseek-flash",
            max_retries=-1,
        )

    with pytest.raises(ValueError, match="max_tokens"):
        LLMClient(
            base_url="https://api.deepseek.com",
            api_key="test-key",
            model="deepseek-flash",
            max_tokens=0,
        )

    with pytest.raises(ValueError, match="api_key"):
        LLMClient(
            base_url="https://api.deepseek.com",
            api_key="",
            model="deepseek-flash",
        )


def test_complete_raises_on_missing_message():
    def transport(url, headers, payload, timeout):
        return {"choices": []}

    with pytest.raises(LLMError, match="did not contain a message"):
        _client(transport).complete("system", "user")


def test_complete_raises_on_empty_content():
    def transport(url, headers, payload, timeout):
        return {"choices": [{"message": {"content": "   "}}]}

    with pytest.raises(LLMError, match="empty content"):
        _client(transport).complete("system", "user")


def test_complete_retries_server_error(monkeypatch):
    calls = {"count": 0}

    def transport(url, headers, payload, timeout):
        calls["count"] += 1
        if calls["count"] == 1:
            raise urllib.error.HTTPError(url, 503, "unavailable", None, None)
        return {"choices": [{"message": {"content": "Recovered."}}]}

    # Avoid the real backoff delay in tests.
    monkeypatch.setattr("infrastructure.llm_client.time.sleep", lambda _: None)

    result = _client(transport, max_retries=1).complete("system", "user")

    assert result == "Recovered."
    assert calls["count"] == 2
