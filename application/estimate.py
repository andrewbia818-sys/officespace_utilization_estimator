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
from domain.models import ClientData, EstimationResult
from domain.proxies import calculate_proxy_features
from domain.validation import validate_data

logger = logging.getLogger(__name__)


def _build_client_data(data):
    return ClientData(
        organization_name=data["organization_name"],
        employees=data["employees"],
        sqft=data["sqft"],
        vacation_days=data["vacation_days"],
        sick_days=data["sick_days"],
        travel_percentage=data["travel_percentage"],
        vpn_usage_percentage=data["vpn_usage_percentage"],
        peak_login_percentage=data["peak_login_percentage"],
        meeting_hours=data["meeting_hours"],
        hybrid_days=data["hybrid_days"],
    )


def run_estimation(data, llm_config=None):
    """Validate input and return a complete :class:`EstimationResult`."""
    if not isinstance(data, dict):
        raise ValidationError("Data must be a dictionary")

    assumptions = AnalysisAssumptions.from_dict(data.get("assumptions"))
    validate_data(data, assumptions)

    client = _build_client_data(data)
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
    )
    interpretation = generate_interpretation(result, llm_config)
    return replace(result, executive_interpretation=interpretation)
