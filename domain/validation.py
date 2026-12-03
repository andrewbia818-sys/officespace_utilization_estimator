"""Input validation against types, ranges, and cross-field consistency."""
from domain.assumptions import AnalysisAssumptions
from domain.errors import ValidationError

REQUIRED_KEYS = [
    "organization_name",
    "employees",
    "sqft",
    "vacation_days",
    "sick_days",
    "travel_percentage",
    "vpn_usage_percentage",
    "peak_login_percentage",
    "meeting_hours",
    "hybrid_days",
]


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _read_number(data, key, errors):
    value = data.get(key)
    if not _is_number(value):
        errors.append(f"{key} must be a number")
        return None
    return value


def validate_data(data, assumptions):
    if not isinstance(data, dict):
        raise ValidationError("Data must be a dictionary")

    errors = []
    for key in REQUIRED_KEYS:
        if key not in data:
            errors.append(f"Missing required key: {key}")
    if errors:
        raise ValidationError("; ".join(errors))

    if not isinstance(data["organization_name"], str) or not data[
        "organization_name"
    ].strip():
        errors.append("organization_name must be a non-empty string")

    employees = data["employees"]
    if not isinstance(employees, int) or isinstance(employees, bool) or employees <= 0:
        errors.append("employees must be a positive integer")

    sqft = data["sqft"]
    if not isinstance(sqft, int) or isinstance(sqft, bool) or sqft <= 0:
        errors.append("sqft must be a positive integer")

    vacation_days = _read_number(data, "vacation_days", errors)
    sick_days = _read_number(data, "sick_days", errors)
    travel_percentage = _read_number(data, "travel_percentage", errors)
    vpn_usage_percentage = _read_number(data, "vpn_usage_percentage", errors)
    peak_login_percentage = _read_number(data, "peak_login_percentage", errors)
    meeting_hours = _read_number(data, "meeting_hours", errors)
    hybrid_days = _read_number(data, "hybrid_days", errors)

    if vacation_days is not None and vacation_days < 0:
        errors.append("vacation_days must be 0 or greater")
    if sick_days is not None and sick_days < 0:
        errors.append("sick_days must be 0 or greater")
    if vacation_days is not None and sick_days is not None:
        if vacation_days + sick_days >= assumptions.working_days_per_year:
            errors.append(
                "vacation_days + sick_days must be less than "
                "working_days_per_year"
            )

    for key, value in [
        ("travel_percentage", travel_percentage),
        ("vpn_usage_percentage", vpn_usage_percentage),
        ("peak_login_percentage", peak_login_percentage),
    ]:
        if value is not None and not 0 <= value <= 100:
            errors.append(f"{key} must be between 0 and 100")

    if meeting_hours is not None and not 0 <= meeting_hours <= 24:
        errors.append("meeting_hours must be between 0 and 24")

    if hybrid_days is not None and not 0 <= hybrid_days <= assumptions.workdays_per_week:
        errors.append(
            f"hybrid_days must be between 0 and {assumptions.workdays_per_week}"
        )

    if errors:
        raise ValidationError("; ".join(errors))
