"""Application-layer ports implemented by infrastructure adapters."""
from typing import Protocol

from domain.models import EstimationResult


class NarrativeGenerator(Protocol):
    """Generate an executive narrative from a completed estimation."""

    def generate(self, result: EstimationResult) -> str:
        """Return narrative text, or raise if generation is unavailable."""
        ...
