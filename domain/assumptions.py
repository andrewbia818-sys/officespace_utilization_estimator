"""Business assumptions used by the estimation.

These are deliberately separate from operational configuration (API keys,
timeouts). Global defaults live here; a client may override any subset with an
``assumptions`` object in its input JSON.
"""
from dataclasses import asdict, dataclass, fields

from domain.errors import ValidationError


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


@dataclass(frozen=True)
class AnalysisAssumptions:
    # Net of holidays and other non-working days.
    working_days_per_year: float = 260
    hours_per_workday: float = 8
    workdays_per_week: float = 5
    target_sqft_per_employee: float = 100
    meeting_density_cap: float = 100
    high_confidence_office_average: float = 60
    medium_confidence_office_average: float = 70
    high_confidence_meeting_density: float = 30

    @classmethod
    def from_dict(cls, overrides=None):
        """Merge optional per-client overrides onto the global defaults."""
        if overrides is None:
            return cls()
        if not isinstance(overrides, dict):
            raise ValidationError("'assumptions' must be an object")

        allowed = {field.name for field in fields(cls)}
        unknown = sorted(set(overrides) - allowed)
        if unknown:
            raise ValidationError(
                f"Unknown assumption(s): {', '.join(unknown)}"
            )

        values = asdict(cls())
        values.update(overrides)
        _validate_values(values)
        return cls(**values)

    def to_dict(self):
        return asdict(self)


def _validate_values(values):
    errors = []

    for name, value in values.items():
        if not _is_number(value):
            errors.append(f"{name} must be a number")

    if errors:
        raise ValidationError("; ".join(errors))

    if not 0 < values["working_days_per_year"] <= 366:
        errors.append("working_days_per_year must be between 0 and 366")
    if not 0 < values["hours_per_workday"] <= 24:
        errors.append("hours_per_workday must be between 0 and 24")
    if not 0 < values["workdays_per_week"] <= 7:
        errors.append("workdays_per_week must be between 0 and 7")
    if values["target_sqft_per_employee"] <= 0:
        errors.append("target_sqft_per_employee must be greater than 0")
    if not 0 < values["meeting_density_cap"] <= 100:
        errors.append("meeting_density_cap must be between 0 and 100")
    if not 0 <= values["high_confidence_office_average"] <= 100:
        errors.append("high_confidence_office_average must be between 0 and 100")
    if not 0 <= values["medium_confidence_office_average"] <= 100:
        errors.append("medium_confidence_office_average must be between 0 and 100")
    if values["high_confidence_office_average"] > values["medium_confidence_office_average"]:
        errors.append(
            "high_confidence_office_average must not exceed "
            "medium_confidence_office_average"
        )
    if not 0 <= values["high_confidence_meeting_density"] <= 100:
        errors.append("high_confidence_meeting_density must be between 0 and 100")

    if errors:
        raise ValidationError("; ".join(errors))
