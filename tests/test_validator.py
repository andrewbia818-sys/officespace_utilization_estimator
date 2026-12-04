# test semantic validation of normalized client data
from dataclasses import replace

import pytest

from domain.assumptions import AnalysisAssumptions
from domain.errors import ValidationError
from domain.normalization import normalize_client_input
from domain.validation import validate_client_data


def _client(data):
    assumptions = AnalysisAssumptions.from_dict(data.get("assumptions"))
    return normalize_client_input(data, assumptions).client_data


def test_validate_sample_data(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    validate_client_data(_client(sample_data), assumptions)  # should not raise


def test_percentage_out_of_range_is_rejected(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = replace(_client(sample_data), travel_percentage=150)

    with pytest.raises(ValidationError, match="travel_percentage"):
        validate_client_data(client, assumptions)


def test_hybrid_days_cannot_exceed_workdays(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = replace(_client(sample_data), hybrid_days=6)

    with pytest.raises(ValidationError, match="hybrid_days"):
        validate_client_data(client, assumptions)


def test_vacation_plus_sick_must_fit_in_year(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = replace(
        _client(sample_data), vacation_days=200, sick_days=100
    )

    with pytest.raises(ValidationError, match="vacation_days \\+ sick_days"):
        validate_client_data(client, assumptions)


def test_vacation_sick_and_travel_must_fit_in_year(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = replace(_client(sample_data), travel_percentage=100)

    with pytest.raises(ValidationError, match="travel days"):
        validate_client_data(client, assumptions)


def test_negative_sqft_is_rejected(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = replace(_client(sample_data), sqft=-1)

    with pytest.raises(ValidationError, match="sqft"):
        validate_client_data(client, assumptions)


def test_organization_name_must_not_be_blank(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = replace(_client(sample_data), organization_name="   ")

    with pytest.raises(ValidationError, match="organization_name"):
        validate_client_data(client, assumptions)


def test_meeting_hours_must_be_within_a_day(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = replace(_client(sample_data), meeting_hours=25)

    with pytest.raises(ValidationError, match="meeting_hours"):
        validate_client_data(client, assumptions)
