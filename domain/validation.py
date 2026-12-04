"""Semantic validation of normalized client data.

Structural normalization (coercion, unit conversion, derivations) happens in
:mod:`domain.normalization`. This module checks that the resulting values are
within sensible ranges and consistent with the analysis assumptions.
"""
from domain.assumptions import AnalysisAssumptions
from domain.errors import ValidationError
from domain.models import ClientData


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_client_data(client: ClientData, assumptions: AnalysisAssumptions):
    errors = []

    if not isinstance(client.organization_name, str) or not client.organization_name.strip():
        errors.append("organization_name must be a non-empty string")

    if (
        not isinstance(client.employees, int)
        or isinstance(client.employees, bool)
        or client.employees <= 0
    ):
        errors.append("employees must be a positive integer")

    if not _is_number(client.sqft) or client.sqft <= 0:
        errors.append("sqft must be greater than 0")

    for field in ("vacation_days", "sick_days"):
        value = getattr(client, field)
        if not _is_number(value) or value < 0:
            errors.append(f"{field} must be 0 or greater")

    if _is_number(client.vacation_days) and _is_number(client.sick_days):
        if client.vacation_days + client.sick_days >= assumptions.working_days_per_year:
            errors.append(
                "vacation_days + sick_days must be less than "
                "working_days_per_year"
            )

    if (
        _is_number(client.vacation_days)
        and _is_number(client.sick_days)
        and _is_number(client.travel_percentage)
    ):
        travel_days = (
            client.travel_percentage
            / 100
            * assumptions.working_days_per_year
        )
        total_absence_days = (
            client.vacation_days + client.sick_days + travel_days
        )
        if total_absence_days > assumptions.working_days_per_year + 0.05:
            errors.append(
                "vacation_days + sick_days + travel days must not exceed "
                "working_days_per_year"
            )

    for field in (
        "travel_percentage",
        "vpn_usage_percentage",
        "peak_login_percentage",
    ):
        value = getattr(client, field)
        if not _is_number(value) or not 0 <= value <= 100:
            errors.append(f"{field} must be between 0 and 100")

    if not _is_number(client.meeting_hours) or not 0 <= client.meeting_hours <= 24:
        errors.append("meeting_hours must be between 0 and 24")

    if (
        not _is_number(client.hybrid_days)
        or not 0 <= client.hybrid_days <= assumptions.workdays_per_week
    ):
        errors.append(
            f"hybrid_days must be between 0 and "
            f"{assumptions.workdays_per_week}"
        )

    if errors:
        raise ValidationError("; ".join(errors))
