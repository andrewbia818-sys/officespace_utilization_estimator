# test pure output serialization
from application.estimate import run_estimation
from presentation.output import build_output


def test_build_output(sample_data):
    result = run_estimation(sample_data)

    output = build_output(result)

    assert output["schema_version"] == "1.0"
    assert output["organization_name"] == "Dewey Cheatem & Howe LLP"
    assert output["sqft_per_employee"] == 125.0
    assert output["estimated_min_sqft_per_employee"] == 154.76
    assert output["estimated_max_sqft_per_employee"] == 306.6
    assert output["confidence_measure_1"] == "Medium"
    assert output["confidence_measure_2"] == "Medium"
    assert "Dewey Cheatem & Howe LLP" in output["executive_interpretation"]
    assert output["assumptions"]["working_days_per_year"] == 260
    assert output["warnings"] == []
    assert output["proxy_metrics"] == {
        "baseline_working": 90.77,
        "in_office_max": 80.77,
        "in_office_min": 40.77,
        "meeting_density": 43.75,
        "peak_login_percentage": 55,
        "vpn_usage_percentage": 35,
    }
    assert "provenance" not in output


def test_build_output_can_include_provenance(sample_data):
    result = run_estimation(sample_data)

    output = build_output(result, include_provenance=True)

    assert output["provenance"]["sqft"] == "provided"
    assert output["provenance"]["travel_percentage"] == "provided"


def test_build_output_is_pure(sample_data, capsys):
    result = run_estimation(sample_data)
    capsys.readouterr()  # discard anything produced while building the result

    build_output(result)

    assert capsys.readouterr().out == ""
