"""Expected application errors.

Presentation layers map these to exit codes or HTTP responses; callers should
not need to inspect arbitrary exception types.
"""


class EstimatorError(Exception):
    """Base class for all expected estimator errors."""


class InputError(EstimatorError):
    """Raised when an input file cannot be read or parsed."""


class NormalizationError(EstimatorError):
    """Raised when raw client input is missing, ambiguous, or malformed."""


class ValidationError(EstimatorError):
    """Raised when client input or assumptions are invalid."""


class AnalysisError(EstimatorError):
    """Raised when valid input cannot produce a meaningful analysis."""
