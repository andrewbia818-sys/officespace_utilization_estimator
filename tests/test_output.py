# test pure output serialization
from application.estimate import run_estimation
from infrastructure.config import LLMConfig
from presentation.output import build_output


def _disabled_config():
    return LLMConfig(
        base_url="https://api.deepseek.com",
        model="deepseek-flash",
        api_key="",
        enabled=False,
    )


def test_build_output(sample_data):
    result = run_estimation(sample_data, _disabled_config())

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


def test_build_output_is_pure(sample_data, capsys):
    result = run_estimation(sample_data, _disabled_config())
    capsys.readouterr()  # discard anything produced while building the result

    build_output(result)

    assert capsys.readouterr().out == ""
