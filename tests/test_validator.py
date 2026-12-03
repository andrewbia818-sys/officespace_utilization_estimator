# test input validation
import pytest

from domain.assumptions import AnalysisAssumptions
from domain.errors import ValidationError
from domain.validation import validate_data


def _validate(data):
    assumptions = AnalysisAssumptions.from_dict(data.get("assumptions"))
    validate_data(data, assumptions)


def test_validate_sample_data(sample_data):
    _validate(sample_data)  # should not raise


def test_missing_key_is_reported(sample_data):
    data = dict(sample_data)
    del data["employees"]

    with pytest.raises(ValidationError, match="Missing required key: employees"):
        _validate(data)


def test_percentage_out_of_range_is_rejected(sample_data):
    data = {**sample_data, "travel_percentage": 150}

    with pytest.raises(ValidationError, match="travel_percentage"):
        _validate(data)


def test_hybrid_days_cannot_exceed_workdays(sample_data):
    data = {**sample_data, "hybrid_days": 6}

    with pytest.raises(ValidationError, match="hybrid_days"):
        _validate(data)


def test_vacation_plus_sick_must_fit_in_year(sample_data):
    data = {**sample_data, "vacation_days": 200, "sick_days": 100}

    with pytest.raises(ValidationError, match="vacation_days \\+ sick_days"):
        _validate(data)


def test_negative_sqft_is_rejected(sample_data):
    data = {**sample_data, "sqft": -1}

    with pytest.raises(ValidationError, match="sqft"):
        _validate(data)


def test_organization_name_must_not_be_blank(sample_data):
    data = {**sample_data, "organization_name": "   "}

    with pytest.raises(ValidationError, match="organization_name"):
        _validate(data)
