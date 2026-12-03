"""Minimal client for OpenAI-compatible chat completion endpoints.

The project deliberately avoids a vendor SDK: every request is a plain JSON
``POST`` to ``<base_url>/chat/completions``. This keeps the runtime
dependency-free and lets the same client talk to the DeepSeek API or the
OpenCode gateway by changing configuration only.
"""
from dataclasses import dataclass
import json
import logging
import time
import urllib.error
import urllib.request

from domain.errors import EstimatorError

logger = logging.getLogger(__name__)


class LLMError(EstimatorError):
    """Raised when an LLM request fails or returns an unusable response."""


def _default_transport(url, headers, payload, timeout):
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


@dataclass
class LLMClient:
    base_url: str
    api_key: str
    model: str
    timeout: float = 30.0
    max_retries: int = 2
    transport: object = _default_transport

    def _endpoint(self):
        return f"{self.base_url.rstrip('/')}/chat/completions"

    def complete(self, system_prompt, user_prompt, temperature=0.2):
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        last_error = None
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
    def _extract_content(response):
        try:
            content = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise LLMError("LLM response did not contain a message") from error

        if not isinstance(content, str) or not content.strip():
            raise LLMError("LLM response contained empty content")
        return content.strip()
