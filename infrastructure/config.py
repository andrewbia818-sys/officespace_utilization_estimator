"""Operational configuration (provider, API key, timeouts).

Business assumptions live in :mod:`domain.assumptions`; only infrastructure
concerns belong here.
"""
from dataclasses import dataclass
import os

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2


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


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    model: str
    api_key: str
    timeout: float = DEFAULT_TIMEOUT
    max_retries: int = DEFAULT_MAX_RETRIES
    enabled: bool = True


def load_llm_config():
    """Build an :class:`LLMConfig` from the current environment.

    The LLM is only considered enabled when it has not been explicitly
    disabled and an API key is available. Callers fall back to the
    deterministic template when ``enabled`` is ``False``.
    """
    _load_dotenv()

    base_url = (os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    model = os.getenv("LLM_MODEL") or DEFAULT_MODEL
    api_key = os.getenv("LLM_API_KEY") or os.getenv("DEEPSEEK_API_KEY") or ""

    try:
        timeout = float(os.getenv("LLM_TIMEOUT", DEFAULT_TIMEOUT))
    except ValueError:
        timeout = DEFAULT_TIMEOUT

    try:
        max_retries = int(os.getenv("LLM_MAX_RETRIES", DEFAULT_MAX_RETRIES))
    except ValueError:
        max_retries = DEFAULT_MAX_RETRIES

    enabled = _env_flag("LLM_ENABLED", default=True) and bool(api_key)

    return LLMConfig(
        base_url=base_url,
        model=model,
        api_key=api_key,
        timeout=timeout,
        max_retries=max_retries,
        enabled=enabled,
    )
