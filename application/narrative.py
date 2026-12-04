"""Executive narrative generation.

The numeric calculations stay in the domain layer. The LLM is only asked to
explain already-computed metrics, never to calculate them, so a bad model
response cannot silently change the reported numbers.
"""
import logging

from application.ports import NarrativeGenerator
from domain.errors import EstimatorError
from domain.models import EstimationResult

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a workplace utilization analyst writing for a facilities and "
    "real estate audience. You will receive a set of already-calculated "
    "metrics. Explain what they mean for the organization in one or two short "
    "paragraphs of plain text. Use only the numbers provided; do not "
    "recalculate, estimate, or invent any figures. Do not use markdown, "
    "headings, or bullet lists. Keep the tone professional and note that the "
    "estimate is directional decision-support rather than a precise occupancy "
    "measurement."
)


def build_user_prompt(result: EstimationResult) -> str:
    client = result.client_data
    proxy = result.proxy_data
    util = result.util_data

    return (
        f"Organization: {client.organization_name}\n"
        f"Employees: {client.employees}\n"
        f"Total office space (sqft): {client.sqft}\n"
        f"Current sqft per employee: {util.sqft_per_employee}\n"
        f"Estimated minimum effective sqft per employee: "
        f"{util.estimated_min_sqft_per_employee}\n"
        f"Estimated maximum effective sqft per employee: "
        f"{util.estimated_max_sqft_per_employee}\n"
        f"Confidence in real estate reduction (absences): {util.confidence_measure_1}\n"
        f"Confidence in real estate reduction (meeting density): {util.confidence_measure_2}\n"
        f"Baseline working percentage: {proxy.baseline_working}\n"
        f"In-office maximum percentage: {proxy.in_office_max}\n"
        f"In-office minimum percentage: {proxy.in_office_min}\n"
        f"Meeting density percentage: {proxy.meeting_density}\n"
        f"Peak login percentage: {proxy.peak_login_percentage}\n"
        f"VPN usage percentage: {proxy.vpn_usage_percentage}\n"
        f"Travel percentage: {client.travel_percentage}\n"
        f"Hybrid remote days per week: {client.hybrid_days}\n"
        f"Target sqft per employee threshold: "
        f"{result.assumptions.target_sqft_per_employee}\n"
    )


def fallback_interpretation(result: EstimationResult) -> str:
    util = result.util_data
    client = result.client_data
    target = result.assumptions.target_sqft_per_employee

    return (
        f"Based on the analysis, {client.organization_name} allocates "
        f"{util.sqft_per_employee:.2f} sqft per employee. However, because of "
        f"systemic absences the effective sqft per employee is between "
        f"{util.estimated_min_sqft_per_employee:.2f} and "
        f"{util.estimated_max_sqft_per_employee:.2f} sqft. If these figures are "
        f"above {target:.0f} sqft per employee, real estate reduction by a "
        f"similar factor can be estimated using unassigned workspace. Factoring "
        f"systemic absences there is a {util.confidence_measure_1} confidence "
        f"that real estate reduction is achievable, and based on the meeting "
        f"density there is a {util.confidence_measure_2} confidence that real "
        f"estate reduction is achievable. This is directional decision-support, "
        f"not a precise occupancy measurement."
    )


def generate_interpretation(
    result: EstimationResult,
    generator: NarrativeGenerator | None = None,
) -> str:
    """Return a generated interpretation, or the deterministic fallback.

    The application layer never constructs a provider client itself. The
    composition root injects a generator; when none is supplied (or it fails),
    the deterministic template is used.
    """
    if generator is None:
        return fallback_interpretation(result)

    try:
        text = generator.generate(result)
    except (EstimatorError, OSError, ValueError, TypeError) as error:
        logger.warning(
            "Narrative generation unavailable (%s); using template", error
        )
        return fallback_interpretation(result)

    if not isinstance(text, str) or not text.strip():
        logger.warning("Narrative generator returned empty content; using template")
        return fallback_interpretation(result)
    return text.strip()
