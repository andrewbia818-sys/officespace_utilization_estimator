"""Operational configuration (provider, API key, timeouts).

Business assumptions live in :mod:`domain.assumptions`; only infrastructure
concerns belong here.
"""
from dataclasses import dataclass
import logging
import math
import os

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_MAX_TOKENS = 300
MAX_RETRIES_LIMIT = 10
MAX_TOKENS_LIMIT = 4096

logger = logging.getLogger(__name__)


def _load_dotenv():
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def _env_flag(name, default=True):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() not in {"0", "false", "no", "off", ""}


def _env_positive_float(name, default):
    raw = os.getenv(name)
    if raw is None:
        return default

    try:
        value = float(raw)
    except ValueError:
        logger.warning(
            "Invalid %s=%r; using default %s", name, raw, default
        )
        return default

    if not math.isfinite(value) or value <= 0:
        logger.warning(
            "Invalid %s=%r; using default %s", name, raw, default
        )
        return default
    return value


def _env_bounded_int(name, default, minimum, maximum):
    raw = os.getenv(name)
    if raw is None:
        return default

    try:
        value = int(raw)
    except ValueError:
        logger.warning(
            "Invalid %s=%r; using default %s", name, raw, default
        )
        return default

    if value < minimum or value > maximum:
        logger.warning(
            "Out-of-range %s=%r; using default %s", name, raw, default
        )
        return default
    return value


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    model: str
    api_key: str
    timeout: float = DEFAULT_TIMEOUT
    max_retries: int = DEFAULT_MAX_RETRIES
    max_tokens: int = DEFAULT_MAX_TOKENS
    enabled: bool = True

    def __post_init__(self):
        if not isinstance(self.base_url, str) or not self.base_url.strip():
            raise ValueError("base_url must be a non-empty string")
        if not self.base_url.startswith(("http://", "https://")):
            raise ValueError("base_url must start with http:// or https://")
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model must be a non-empty string")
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


def load_llm_config():
    """Build an :class:`LLMConfig` from the current environment.

    The LLM is only considered enabled when it has not been explicitly
    disabled and an API key is available. Invalid environment values fall back
    to safe defaults rather than preventing the estimator from running.
    """
    _load_dotenv()

    base_url = (
        os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URL
    ).strip().rstrip("/")
    if not base_url.startswith(("http://", "https://")):
        logger.warning(
            "Invalid LLM_BASE_URL=%r; using default %s",
            base_url,
            DEFAULT_BASE_URL,
        )
        base_url = DEFAULT_BASE_URL

    model = (os.getenv("LLM_MODEL") or DEFAULT_MODEL).strip() or DEFAULT_MODEL
    api_key = (
        os.getenv("LLM_API_KEY") or os.getenv("DEEPSEEK_API_KEY") or ""
    ).strip()

    timeout = _env_positive_float("LLM_TIMEOUT", DEFAULT_TIMEOUT)
    max_retries = _env_bounded_int(
        "LLM_MAX_RETRIES", DEFAULT_MAX_RETRIES, 0, MAX_RETRIES_LIMIT
    )
    max_tokens = _env_bounded_int(
        "LLM_MAX_TOKENS", DEFAULT_MAX_TOKENS, 1, MAX_TOKENS_LIMIT
    )

    enabled = _env_flag("LLM_ENABLED", default=True) and bool(api_key)

    return LLMConfig(
        base_url=base_url,
        model=model,
        api_key=api_key,
        timeout=timeout,
        max_retries=max_retries,
        max_tokens=max_tokens,
        enabled=enabled,
    )
