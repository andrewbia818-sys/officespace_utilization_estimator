"""Estimation use case.

This is the single entry point for producing a result, so the CLI today and an
API, report generator, or batch job later all run the same pipeline.
"""
from dataclasses import replace
import logging

from application.narrative import generate_interpretation
from domain.analysis import analyze_proxy_features
from domain.assumptions import AnalysisAssumptions
from domain.errors import ValidationError
from domain.models import EstimationResult
from domain.normalization import normalize_client_input
from domain.proxies import calculate_proxy_features
from domain.validation import validate_client_data

logger = logging.getLogger(__name__)


def run_estimation(data, llm_config=None):
    """Normalize, validate, and analyze client input."""
    if not isinstance(data, dict):
        raise ValidationError("Data must be a dictionary")

    assumptions = AnalysisAssumptions.from_dict(data.get("assumptions"))

    normalization = normalize_client_input(data, assumptions)
    client = normalization.client_data
    validate_client_data(client, assumptions)

    proxy = calculate_proxy_features(client, assumptions)
    util = analyze_proxy_features(client, proxy, assumptions)

    logger.debug(
        "Analyzed %s: sqft/employee=%s, in-office=%s-%s%%",
        client.organization_name,
        util.sqft_per_employee,
        proxy.in_office_min,
        proxy.in_office_max,
    )

    result = EstimationResult(
        client_data=client,
        proxy_data=proxy,
        util_data=util,
        assumptions=assumptions,
        executive_interpretation="",
        warnings=normalization.warnings,
    )
    interpretation = generate_interpretation(result, llm_config)
    return replace(result, executive_interpretation=interpretation)
