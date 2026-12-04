# test the estimation use case end to end
import pytest

from application.estimate import run_estimation
from domain.errors import AnalysisError, ValidationError
from infrastructure.config import LLMConfig


def _disabled_config():
    return LLMConfig(
        base_url="https://api.deepseek.com",
        model="deepseek-flash",
        api_key="",
        enabled=False,
    )


def test_default_assumptions_produce_expected_result(sample_data):
    result = run_estimation(sample_data, _disabled_config())

    assert result.util_data.sqft_per_employee == 125.0
    assert result.util_data.estimated_min_sqft_per_employee == 154.76
    assert result.util_data.estimated_max_sqft_per_employee == 306.6
    assert result.util_data.confidence_measure_1 == "Medium"
    assert result.util_data.confidence_measure_2 == "Medium"
    assert result.assumptions.working_days_per_year == 260
    assert result.warnings == ()


def test_anonymized_sample_matches_canonical(sample_data, anonymized_data):
    canonical = run_estimation(sample_data, _disabled_config())
    anonymized = run_estimation(anonymized_data, _disabled_config())

    assert anonymized.proxy_data == canonical.proxy_data
    assert anonymized.util_data == canonical.util_data
    assert canonical.warnings == ()
    assert any("sqft derived" in warning for warning in anonymized.warnings)


def test_client_assumptions_override_confidence(sample_data):
    data = {
        **sample_data,
        "assumptions": {"high_confidence_office_average": 65},
    }

    result = run_estimation(data, _disabled_config())

    assert result.util_data.confidence_measure_1 == "High"
    assert result.util_data.confidence_measure_2 == "High"
    # Unspecified values still come from the global defaults.
    assert result.assumptions.medium_confidence_office_average == 70


def test_client_assumptions_change_the_math(sample_data):
    data = {
        **sample_data,
        "assumptions": {"working_days_per_year": 200},
    }

    result = run_estimation(data, _disabled_config())

    assert result.proxy_data.baseline_working == 88.0
    assert result.proxy_data.in_office_max == 78.0
    assert result.proxy_data.in_office_min == 38.0
    assert result.util_data.estimated_min_sqft_per_employee == 160.26
    assert result.util_data.estimated_max_sqft_per_employee == 328.95


def test_unknown_assumption_is_rejected(sample_data):
    data = {**sample_data, "assumptions": {"not_a_setting": 1}}

    with pytest.raises(ValidationError, match="Unknown assumption"):
        run_estimation(data, _disabled_config())


def test_excess_travel_is_rejected(sample_data):
    data = {**sample_data, "travel_percentage": 100}

    with pytest.raises(ValidationError, match="travel days"):
        run_estimation(data, _disabled_config())


def test_zero_in_office_max_is_rejected(sample_data):
    data = {**sample_data, "travel_percentage": 90.77}

    with pytest.raises(AnalysisError, match="In-office maximum"):
        run_estimation(data, _disabled_config())


def test_zero_in_office_min_is_rejected(sample_data):
    data = {**sample_data, "hybrid_days": 5}

    with pytest.raises(AnalysisError, match="In-office minimum"):
        run_estimation(data, _disabled_config())
