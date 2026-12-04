"""Infrastructure adapter for narrative generation.

The application layer defines the :class:`~application.ports.NarrativeGenerator`
port. This module implements it with the OpenAI-compatible LLM client, and the
CLI/composition root decides whether to inject it.
"""
import logging
from dataclasses import dataclass

from application.narrative import SYSTEM_PROMPT, build_user_prompt
from domain.models import EstimationResult
from infrastructure.config import LLMConfig
from infrastructure.llm_client import LLMClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LLMNarrativeGenerator:
    """Generate narratives through an OpenAI-compatible chat endpoint."""

    config: LLMConfig

    def generate(self, result: EstimationResult) -> str:
        client = LLMClient(
            base_url=self.config.base_url,
            api_key=self.config.api_key,
            model=self.config.model,
            timeout=self.config.timeout,
            max_retries=self.config.max_retries,
            max_tokens=self.config.max_tokens,
        )
        return client.complete(SYSTEM_PROMPT, build_user_prompt(result))


def build_narrative_generator(
    config: LLMConfig,
) -> LLMNarrativeGenerator | None:
    """Return an LLM generator when enabled, otherwise ``None``."""
    if not config.enabled:
        return None
    return LLMNarrativeGenerator(config)
