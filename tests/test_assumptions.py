# test global defaults and per-client assumption overrides
import pytest

from domain.assumptions import AnalysisAssumptions
from domain.errors import ValidationError


def test_defaults():
    assumptions = AnalysisAssumptions.from_dict(None)

    assert assumptions.working_days_per_year == 260
    assert assumptions.hours_per_workday == 8
    assert assumptions.workdays_per_week == 5
    assert assumptions.target_sqft_per_employee == 100
    assert assumptions.high_confidence_office_average == 60
    assert assumptions.medium_confidence_office_average == 70
    assert assumptions.high_confidence_meeting_density == 30


def test_partial_overrides_merge_with_defaults():
    assumptions = AnalysisAssumptions.from_dict(
        {"working_days_per_year": 200}
    )

    assert assumptions.working_days_per_year == 200
    assert assumptions.hours_per_workday == 8
    assert assumptions.target_sqft_per_employee == 100


def test_unknown_assumption_is_rejected():
    with pytest.raises(ValidationError, match="Unknown assumption"):
        AnalysisAssumptions.from_dict({"working_days": 200})


def test_assumptions_must_be_an_object():
    with pytest.raises(ValidationError, match="must be an object"):
        AnalysisAssumptions.from_dict([260])


def test_high_threshold_cannot_exceed_medium():
    with pytest.raises(
        ValidationError, match="must not exceed medium_confidence"
    ):
        AnalysisAssumptions.from_dict(
            {
                "high_confidence_office_average": 80,
                "medium_confidence_office_average": 70,
            }
        )


def test_non_numeric_assumption_is_rejected():
    with pytest.raises(ValidationError, match="must be a number"):
        AnalysisAssumptions.from_dict({"workdays_per_week": "5"})
