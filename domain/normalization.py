"""Normalize raw client input into canonical, analysis-ready data.

The client contract is intentionally explicit: values are either provided in a
documented form or derived from an unambiguous source. Missing or conflicting
values raise :class:`NormalizationError` rather than being silently imputed.
"""
import math

from domain.assumptions import AnalysisAssumptions
from domain.errors import NormalizationError
from domain.models import ClientData, NormalizationResult

KNOWN_FIELDS = {
    "schema_version",
    "organization_name",
    "percentage_format",
    "assumptions",
    "employees",
    "sqft",
    "area",
    "vacation_days",
    "sick_days",
    "travel_percentage",
    "travel_days_per_year",
    "vpn_usage_percentage",
    "avg_daily_vpn_users",
    "peak_login_percentage",
    "peak_office_network_users",
    "meeting_hours",
    "meeting_hours_per_week",
    "hybrid_days",
    "remote_days_per_week",
}

SCHEMA_VERSION = "2.0"

DIRECT_PERCENTAGE_FIELDS = (
    "travel_percentage",
    "vpn_usage_percentage",
    "peak_login_percentage",
)


def normalize_client_input(raw, assumptions: AnalysisAssumptions):
    """Return canonical :class:`ClientData` plus warnings and provenance."""
    if not isinstance(raw, dict):
        raise NormalizationError("Client input must be an object")

    warnings: list[str] = []
    provenance: dict[str, str] = {}

    _check_schema_version(raw)
    _warn_unknown_fields(raw, warnings)

    organization_name = _require_string(
        _get_required(raw, "organization_name", "organization_name"),
        "organization_name",
    )
    provenance["organization_name"] = "provided"

    employees = _require_positive_int(
        _get_required(raw, "employees", "employees"), "employees"
    )
    provenance["employees"] = "provided"

    percentage_format = _percentage_format(raw, warnings)

    sqft = _normalize_area(raw, percentage_format, warnings, provenance)

    vacation_days = _require_number(
        _get_required(raw, "vacation_days", "vacation_days"), "vacation_days"
    )
    provenance["vacation_days"] = "provided"

    sick_days = _require_number(
        _get_required(raw, "sick_days", "sick_days"), "sick_days"
    )
    provenance["sick_days"] = "provided"

    travel_percentage = _normalize_travel(
        raw, assumptions, percentage_format, warnings, provenance
    )
    vpn_usage_percentage = _normalize_percentage_or_count(
        raw,
        direct_key="vpn_usage_percentage",
        count_key="avg_daily_vpn_users",
        employees=employees,
        percentage_format=percentage_format,
        warnings=warnings,
        provenance=provenance,
    )
    peak_login_percentage = _normalize_percentage_or_count(
        raw,
        direct_key="peak_login_percentage",
        count_key="peak_office_network_users",
        employees=employees,
        percentage_format=percentage_format,
        warnings=warnings,
        provenance=provenance,
    )
    meeting_hours = _normalize_meeting(
        raw, assumptions, warnings, provenance
    )
    hybrid_days = _normalize_hybrid(raw, warnings, provenance)

    client_data = ClientData(
        organization_name=organization_name,
        employees=employees,
        sqft=sqft,
        vacation_days=vacation_days,
        sick_days=sick_days,
        travel_percentage=travel_percentage,
        vpn_usage_percentage=vpn_usage_percentage,
        peak_login_percentage=peak_login_percentage,
        meeting_hours=meeting_hours,
        hybrid_days=hybrid_days,
    )
    return NormalizationResult(
        client_data=client_data,
        warnings=tuple(warnings),
        provenance=provenance,
    )


def _check_schema_version(raw):
    version = raw.get("schema_version")
    if version is None:
        raise NormalizationError(
            "Missing required field: schema_version "
            f"(expected '{SCHEMA_VERSION}')"
        )

    version = str(version).strip()
    if version != SCHEMA_VERSION:
        raise NormalizationError(
            f"Unsupported schema_version '{version}'; "
            f"expected '{SCHEMA_VERSION}'."
        )


def _warn_unknown_fields(raw, warnings):
    unknown = sorted(set(raw) - KNOWN_FIELDS)
    if unknown:
        warnings.append(f"Ignoring unknown field(s): {', '.join(unknown)}.")


def _get_required(container, key, field):
    if key not in container or container[key] is None:
        raise NormalizationError(f"Missing required field: {field}")
    return container[key]


def _require_string(value, field):
    if not isinstance(value, str) or not value.strip():
        raise NormalizationError(f"{field} must be a non-empty string")
    return value.strip()


def _coerce_number(value, field):
    if isinstance(value, bool) or value is None:
        raise NormalizationError(f"{field} must be a number")

    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        text = value.strip().replace(",", "")
        if text.endswith("%"):
            text = text[:-1].strip()
        try:
            number = float(text)
        except ValueError as error:
            raise NormalizationError(f"{field} must be a number") from error
    else:
        raise NormalizationError(f"{field} must be a number")

    if not math.isfinite(number):
        raise NormalizationError(f"{field} must be a finite number")
    return number


def _require_number(value, field):
    return _coerce_number(value, field)


def _require_positive_int(value, field):
    if isinstance(value, bool) or value is None:
        raise NormalizationError(f"{field} must be a positive integer")

    if isinstance(value, int):
        number = value
    elif isinstance(value, float):
        if not value.is_integer():
            raise NormalizationError(f"{field} must be a positive integer")
        number = int(value)
    elif isinstance(value, str):
        try:
            number = int(value.strip().replace(",", ""))
        except ValueError as error:
            raise NormalizationError(
                f"{field} must be a positive integer"
            ) from error
    else:
        raise NormalizationError(f"{field} must be a positive integer")

    if number <= 0:
        raise NormalizationError(f"{field} must be a positive integer")
    return number


def _positive_number(value, field):
    number = _coerce_number(value, field)
    if number <= 0:
        raise NormalizationError(f"{field} must be greater than 0")
    return number


def _percentage_format(raw, warnings):
    fmt = raw.get("percentage_format")
    if fmt is None:
        area = raw.get("area")
        has_loss_factor = isinstance(area, dict) and "loss_factor" in area
        if has_loss_factor or any(
            key in raw for key in DIRECT_PERCENTAGE_FIELDS
        ):
            warnings.append(
                "percentage_format not provided; assuming 'percent'."
            )
        return "percent"
    if not isinstance(fmt, str) or fmt not in {"percent", "fraction"}:
        raise NormalizationError(
            "percentage_format must be 'percent' or 'fraction'"
        )
    return fmt


def _normalize_percentage(value, percentage_format, field):
    number = _coerce_number(value, field)

    if percentage_format == "fraction":
        if not 0 <= number <= 1:
            raise NormalizationError(
                f"{field} must be between 0 and 1 when percentage_format "
                "is 'fraction'"
            )
        number *= 100
    else:
        if not 0 <= number <= 100:
            raise NormalizationError(f"{field} must be between 0 and 100")

    return round(number, 2)


def _normalize_area(raw, percentage_format, warnings, provenance):
    if "area" in raw and "sqft" in raw:
        raise NormalizationError(
            "Provide either 'area' or 'sqft', not both."
        )

    if "sqft" in raw:
        sqft = _positive_number(raw["sqft"], "sqft")
        provenance["sqft"] = "provided"
        return round(sqft, 2)

    if "area" not in raw:
        raise NormalizationError("Missing required field: area (or sqft)")

    area = raw["area"]
    if not isinstance(area, dict):
        raise NormalizationError("area must be an object")

    basis = area.get("basis")
    if basis == "usable":
        sqft = _positive_number(
            _get_required(area, "usable_sqft", "area.usable_sqft"),
            "area.usable_sqft",
        )
        provenance["sqft"] = "provided (usable)"
        return round(sqft, 2)

    if basis == "rented":
        rented_sqft = _positive_number(
            _get_required(area, "rented_sqft", "area.rented_sqft"),
            "area.rented_sqft",
        )
        has_loss_factor = "loss_factor" in area
        has_actual = "actual_usable_sqft" in area
        if not has_loss_factor and not has_actual:
            raise NormalizationError(
                "area requires 'loss_factor' or 'actual_usable_sqft' "
                "when basis is 'rented'."
            )

        divisor = None
        if has_loss_factor:
            loss_percentage = _normalize_percentage(
                area["loss_factor"],
                percentage_format,
                "area.loss_factor",
            )
            if loss_percentage > 27:
                warnings.append(
                    "area.loss_factor is above the typical NYC maximum "
                    "of 27%; verify the lease basis."
                )
            divisor = 1 + loss_percentage / 100

        if has_actual:
            actual = _positive_number(
                area["actual_usable_sqft"], "area.actual_usable_sqft"
            )
            if divisor is not None:
                derived = rented_sqft / divisor
                if abs(derived - actual) / actual > 0.01:
                    warnings.append(
                        "area.loss_factor and area.actual_usable_sqft "
                        "disagree by more than 1%; using actual_usable_sqft."
                    )
            else:
                warnings.append(
                    "sqft provided as area.actual_usable_sqft."
                )
            provenance["sqft"] = "provided (actual usable)"
            return round(actual, 2)

        derived = round(rented_sqft / divisor, 2)
        warnings.append(
            "sqft derived from rented_sqft and loss_factor "
            f"({rented_sqft:g} / {divisor:g} = {derived:g})."
        )
        provenance["sqft"] = "derived (rented / loss factor)"
        return derived

    raise NormalizationError("area.basis must be 'usable' or 'rented'")


def _normalize_travel(raw, assumptions, percentage_format, warnings, provenance):
    has_direct = "travel_percentage" in raw
    has_days = "travel_days_per_year" in raw

    if has_direct and has_days:
        raise NormalizationError(
            "Provide either 'travel_percentage' or "
            "'travel_days_per_year', not both."
        )
    if has_direct:
        provenance["travel_percentage"] = "provided"
        return _normalize_percentage(
            raw["travel_percentage"], percentage_format, "travel_percentage"
        )
    if has_days:
        days = _require_number(
            raw["travel_days_per_year"], "travel_days_per_year"
        )
        if days < 0:
            raise NormalizationError(
                "travel_days_per_year must be 0 or greater"
            )
        percentage = round(
            days / assumptions.working_days_per_year * 100, 2
        )
        warnings.append(
            "travel_percentage derived from travel_days_per_year."
        )
        provenance["travel_percentage"] = "derived from travel_days_per_year"
        return percentage

    raise NormalizationError(
        "Missing required field: travel_days_per_year "
        "(or travel_percentage)"
    )


def _normalize_percentage_or_count(
    raw,
    direct_key,
    count_key,
    employees,
    percentage_format,
    warnings,
    provenance,
):
    has_direct = direct_key in raw
    has_count = count_key in raw

    if has_direct and has_count:
        raise NormalizationError(
            f"Provide either '{direct_key}' or '{count_key}', not both."
        )
    if has_direct:
        provenance[direct_key] = "provided"
        return _normalize_percentage(
            raw[direct_key], percentage_format, direct_key
        )
    if has_count:
        count = _require_number(raw[count_key], count_key)
        if count < 0:
            raise NormalizationError(f"{count_key} must be 0 or greater")
        if count > employees:
            raise NormalizationError(
                f"{count_key} cannot exceed employees ({employees})"
            )
        percentage = round(count / employees * 100, 2)
        warnings.append(f"{direct_key} derived from {count_key}.")
        provenance[direct_key] = f"derived from {count_key}"
        return percentage

    raise NormalizationError(
        f"Missing required field: {count_key} (or {direct_key})"
    )


def _normalize_meeting(raw, assumptions, warnings, provenance):
    has_direct = "meeting_hours" in raw
    has_weekly = "meeting_hours_per_week" in raw

    if has_direct and has_weekly:
        raise NormalizationError(
            "Provide either 'meeting_hours' or 'meeting_hours_per_week', "
            "not both."
        )
    if has_direct:
        provenance["meeting_hours"] = "provided"
        return _require_number(raw["meeting_hours"], "meeting_hours")
    if has_weekly:
        weekly = _require_number(
            raw["meeting_hours_per_week"], "meeting_hours_per_week"
        )
        if weekly < 0:
            raise NormalizationError(
                "meeting_hours_per_week must be 0 or greater"
            )
        hours = round(weekly / assumptions.workdays_per_week, 2)
        warnings.append("meeting_hours derived from meeting_hours_per_week.")
        provenance["meeting_hours"] = "derived from meeting_hours_per_week"
        return hours

    raise NormalizationError(
        "Missing required field: meeting_hours_per_week "
        "(or meeting_hours)"
    )


def _normalize_hybrid(raw, warnings, provenance):
    has_direct = "hybrid_days" in raw
    has_remote = "remote_days_per_week" in raw

    if has_direct and has_remote:
        raise NormalizationError(
            "Provide either 'hybrid_days' or 'remote_days_per_week', not both."
        )
    if has_direct:
        provenance["hybrid_days"] = "provided"
        return _require_number(raw["hybrid_days"], "hybrid_days")
    if has_remote:
        days = _require_number(
            raw["remote_days_per_week"], "remote_days_per_week"
        )
        if days < 0:
            raise NormalizationError(
                "remote_days_per_week must be 0 or greater"
            )
        warnings.append("hybrid_days derived from remote_days_per_week.")
        provenance["hybrid_days"] = "derived from remote_days_per_week"
        return days

    raise NormalizationError(
        "Missing required field: remote_days_per_week (or hybrid_days)"
    )
