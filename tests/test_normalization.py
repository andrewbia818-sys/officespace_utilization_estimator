# test raw client input normalization
import pytest

from domain.assumptions import AnalysisAssumptions
from domain.errors import NormalizationError
from domain.normalization import normalize_client_input


def _assumptions(data):
    return AnalysisAssumptions.from_dict(data.get("assumptions"))


def _normalize(data):
    return normalize_client_input(data, _assumptions(data))


def test_canonical_input_passes_through_unchanged(sample_data):
    result = _normalize(sample_data)

    assert result.client_data.sqft == 120000
    assert result.client_data.travel_percentage == 10
    assert result.client_data.vpn_usage_percentage == 35
    assert result.client_data.peak_login_percentage == 55
    assert result.client_data.meeting_hours == 3.5
    assert result.client_data.hybrid_days == 2
    assert result.warnings == ()
    assert result.provenance["sqft"] == "provided"


def test_anonymized_sample_is_derived(anonymized_data):
    result = _normalize(anonymized_data)
    client = result.client_data

    assert client.organization_name == "Anonymized Client LLC"
    assert client.employees == 960
    assert client.sqft == pytest.approx(120000)
    assert client.travel_percentage == pytest.approx(10)
    assert client.vpn_usage_percentage == pytest.approx(35)
    assert client.peak_login_percentage == pytest.approx(55)
    assert client.meeting_hours == pytest.approx(3.5)
    assert client.hybrid_days == pytest.approx(2)

    assert any("sqft derived" in warning for warning in result.warnings)
    assert any(
        "vpn_usage_percentage derived from avg_daily_vpn_users" in warning
        for warning in result.warnings
    )
    assert any(
        "peak_login_percentage derived from peak_office_network_users"
        in warning
        for warning in result.warnings
    )
    assert any(
        "travel_percentage derived from travel_days_per_year" in warning
        for warning in result.warnings
    )
    assert any(
        "meeting_hours derived" in warning for warning in result.warnings
    )


def test_network_counts_are_derived_from_employee_counts(anonymized_data):
    result = _normalize(anonymized_data)

    assert result.client_data.vpn_usage_percentage == pytest.approx(35)
    assert result.client_data.peak_login_percentage == pytest.approx(55)
    assert (
        result.provenance["vpn_usage_percentage"]
        == "derived from avg_daily_vpn_users"
    )
    assert (
        result.provenance["peak_login_percentage"]
        == "derived from peak_office_network_users"
    )


def test_usable_area_is_used_directly(anonymized_data):
    data = {
        **anonymized_data,
        "area": {"basis": "usable", "usable_sqft": 120000},
    }

    result = _normalize(data)

    assert result.client_data.sqft == 120000
    assert result.provenance["sqft"] == "provided (usable)"


def test_rented_area_can_use_actual_sqft(anonymized_data):
    data = {
        **anonymized_data,
        "area": {
            "basis": "rented",
            "rented_sqft": 152400,
            "actual_usable_sqft": 120000,
        },
    }

    result = _normalize(data)

    assert result.client_data.sqft == 120000
    assert result.provenance["sqft"] == "provided (actual usable)"
    assert any("actual_usable_sqft" in warning for warning in result.warnings)


def test_rented_area_warns_when_loss_factor_and_actual_disagree(anonymized_data):
    data = {
        **anonymized_data,
        "area": {
            "basis": "rented",
            "rented_sqft": 138000,
            "loss_factor": 15,
            "actual_usable_sqft": 100000,
        },
    }

    result = _normalize(data)

    assert result.client_data.sqft == 100000
    assert any("disagree" in warning for warning in result.warnings)


def test_zero_loss_factor_uses_rented_sqft_as_usable(anonymized_data):
    data = {
        **anonymized_data,
        "area": {
            "basis": "rented",
            "rented_sqft": 120000,
            "loss_factor": 0,
        },
    }

    result = _normalize(data)

    assert result.client_data.sqft == 120000
    assert result.provenance["sqft"] == "derived (rented / loss factor)"


def test_negative_loss_factor_is_rejected(anonymized_data):
    data = {
        **anonymized_data,
        "area": {
            "basis": "rented",
            "rented_sqft": 138000,
            "loss_factor": -1,
        },
    }

    with pytest.raises(NormalizationError, match="between 0 and 100"):
        _normalize(data)


def test_loss_factor_above_typical_maximum_warns(anonymized_data):
    data = {
        **anonymized_data,
        "area": {
            "basis": "rented",
            "rented_sqft": 138000,
            "loss_factor": 30,
        },
    }

    result = _normalize(data)

    assert any("27%" in warning for warning in result.warnings)


def test_fraction_loss_factor_is_converted(anonymized_data):
    data = {
        **anonymized_data,
        "percentage_format": "fraction",
        "travel_percentage": 0.1,
        "area": {
            "basis": "rented",
            "rented_sqft": 152400,
            "loss_factor": 0.27,
        },
    }
    data.pop("travel_days_per_year")

    result = _normalize(data)

    assert result.client_data.sqft == pytest.approx(120000)


def test_area_and_sqft_cannot_both_be_provided(anonymized_data):
    data = {**anonymized_data, "sqft": 120000}

    with pytest.raises(NormalizationError, match="not both"):
        _normalize(data)


def test_missing_area_is_rejected(anonymized_data):
    data = {
        key: value
        for key, value in anonymized_data.items()
        if key != "area"
    }

    with pytest.raises(NormalizationError, match="area \\(or sqft\\)"):
        _normalize(data)


def test_travel_can_be_derived_from_days(sample_data):
    data = {
        **sample_data,
        "travel_days_per_year": 26,
    }
    data.pop("travel_percentage")

    result = _normalize(data)

    assert result.client_data.travel_percentage == pytest.approx(10)
    assert any(
        "travel_percentage derived" in warning
        for warning in result.warnings
    )


def test_fraction_percentage_format_is_converted(anonymized_data):
    data = {
        **anonymized_data,
        "percentage_format": "fraction",
        "travel_percentage": 0.1,
        "area": {"basis": "usable", "usable_sqft": 120000},
    }
    data.pop("travel_days_per_year")

    result = _normalize(data)

    assert result.client_data.travel_percentage == pytest.approx(10)


def test_fraction_percentage_out_of_range_is_rejected(anonymized_data):
    data = {
        **anonymized_data,
        "percentage_format": "fraction",
        "travel_percentage": 10,
    }
    data.pop("travel_days_per_year")

    with pytest.raises(NormalizationError, match="between 0 and 1"):
        _normalize(data)


def test_unknown_percentage_format_is_rejected(anonymized_data):
    data = {**anonymized_data, "percentage_format": "ratio"}

    with pytest.raises(NormalizationError, match="percentage_format"):
        _normalize(data)


def test_direct_and_derived_source_together_is_rejected(sample_data):
    data = {
        **sample_data,
        "travel_days_per_year": 26,
    }

    with pytest.raises(NormalizationError, match="not both"):
        _normalize(data)


def test_missing_required_field_is_rejected(anonymized_data):
    data = dict(anonymized_data)
    del data["vacation_days"]

    with pytest.raises(
        NormalizationError, match="Missing required field: vacation_days"
    ):
        _normalize(data)


def test_numeric_strings_are_coerced(sample_data):
    data = {
        **sample_data,
        "employees": "960",
        "sqft": "120,000",
    }

    result = _normalize(data)

    assert result.client_data.employees == 960
    assert result.client_data.sqft == 120000


def test_unknown_fields_are_reported(anonymized_data):
    data = {**anonymized_data, "mystery_field": 1}

    result = _normalize(data)

    assert any(
        "Ignoring unknown field(s): mystery_field" in warning
        for warning in result.warnings
    )


def test_network_counts_cannot_exceed_employees(anonymized_data):
    vpn_data = {**anonymized_data, "avg_daily_vpn_users": 961}

    with pytest.raises(
        NormalizationError,
        match="avg_daily_vpn_users cannot exceed employees",
    ):
        _normalize(vpn_data)

    office_data = {**anonymized_data, "peak_office_network_users": 961}

    with pytest.raises(
        NormalizationError,
        match="peak_office_network_users cannot exceed employees",
    ):
        _normalize(office_data)


def test_unsupported_schema_version_is_rejected(anonymized_data):
    data = {**anonymized_data, "schema_version": "3.0"}

    with pytest.raises(NormalizationError, match="schema_version"):
        _normalize(data)


def test_missing_schema_version_is_rejected(anonymized_data):
    data = dict(anonymized_data)
    del data["schema_version"]

    with pytest.raises(NormalizationError, match="schema_version"):
        _normalize(data)
