"""Minimal client for OpenAI-compatible chat completion endpoints.

The project deliberately avoids a vendor SDK: every request is a plain JSON
``POST`` to ``<base_url>/chat/completions``. This keeps the runtime
dependency-free and lets the same client talk to the DeepSeek API or the
OpenCode gateway by changing configuration only.
"""
import json
import logging
import math
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from domain.errors import EstimatorError
from infrastructure.config import (
    DEFAULT_MAX_TOKENS,
    MAX_RETRIES_LIMIT,
    MAX_TOKENS_LIMIT,
)

logger = logging.getLogger(__name__)

Transport = Callable[
    [str, dict[str, str], dict[str, Any], float], dict[str, Any]
]


class LLMError(EstimatorError):
    """Raised when an LLM request fails or returns an unusable response."""


def _default_transport(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: float,
) -> dict[str, Any]:
    """Perform an HTTP POST and return the decoded JSON response body."""
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read().decode("utf-8")
    try:
        return json.loads(body)
    except json.JSONDecodeError as error:
        raise LLMError(f"LLM returned a non-JSON response: {error}") from error


@dataclass(frozen=True)
class LLMClient:
    base_url: str
    api_key: str
    model: str
    timeout: float = 30.0
    max_retries: int = 2
    max_tokens: int = DEFAULT_MAX_TOKENS
    transport: Transport = _default_transport

    def __post_init__(self):
        if (
            not isinstance(self.base_url, str)
            or not self.base_url.startswith(("http://", "https://"))
        ):
            raise ValueError(
                "base_url must start with http:// or https://"
            )
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model must be a non-empty string")
        if not isinstance(self.api_key, str) or not self.api_key.strip():
            raise ValueError("api_key must be a non-empty string")
        if (
            not isinstance(self.timeout, (int, float))
            or isinstance(self.timeout, bool)
            or not math.isfinite(self.timeout)
            or self.timeout <= 0
        ):
            raise ValueError("timeout must be a positive finite number")
        if (
            not isinstance(self.max_retries, int)
            or isinstance(self.max_retries, bool)
            or not 0 <= self.max_retries <= MAX_RETRIES_LIMIT
        ):
            raise ValueError(
                "max_retries must be an integer between 0 and "
                f"{MAX_RETRIES_LIMIT}"
            )
        if (
            not isinstance(self.max_tokens, int)
            or isinstance(self.max_tokens, bool)
            or not 0 < self.max_tokens <= MAX_TOKENS_LIMIT
        ):
            raise ValueError(
                "max_tokens must be an integer between 1 and "
                f"{MAX_TOKENS_LIMIT}"
            )

    def _endpoint(self) -> str:
        return f"{self.base_url.rstrip('/')}/chat/completions"

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.transport(
                    self._endpoint(), headers, payload, self.timeout
                )
                return self._extract_content(response)
            except urllib.error.HTTPError as error:
                last_error = error
                # Retry only on rate limiting and server-side failures.
                if error.code not in {429, 500, 502, 503, 504}:
                    raise LLMError(
                        f"LLM request failed with HTTP {error.code}"
                    ) from error
            except (urllib.error.URLError, TimeoutError) as error:
                last_error = error
            except LLMError as error:
                last_error = error
            except ValueError as error:
                raise LLMError(
                    f"LLM request configuration is invalid: {error}"
                ) from error

            if attempt < self.max_retries:
                logger.warning(
                    "LLM request failed (%s); retrying (%s/%s)",
                    last_error,
                    attempt + 1,
                    self.max_retries,
                )
                time.sleep(2 ** attempt)

        raise LLMError(
            f"LLM request failed after {self.max_retries + 1} attempts: "
            f"{last_error}"
        )

    @staticmethod
    def _extract_content(response: dict[str, Any]) -> str:
        try:
            content = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise LLMError("LLM response did not contain a message") from error

        if not isinstance(content, str) or not content.strip():
            raise LLMError("LLM response contained empty content")
        return content.strip()
