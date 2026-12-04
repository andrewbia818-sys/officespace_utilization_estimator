# test the command-line interface
import json

import pytest

from presentation.cli import _package_version, main


def test_cli_outputs_complete_json(sample_path, capsys):
    exit_code = main(["--no-llm", str(sample_path)])

    captured = capsys.readouterr()
    assert exit_code == 0

    payload = json.loads(captured.out)
    assert payload["schema_version"] == "1.0"
    assert payload["organization_name"] == "Dewey Cheatem & Howe LLP"
    assert payload["sqft_per_employee"] == 125.0
    assert payload["assumptions"]["workdays_per_week"] == 5
    assert "executive_interpretation" in payload


def test_cli_default_input_works_outside_repo(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    exit_code = main(["--no-llm"])

    captured = capsys.readouterr()
    assert exit_code == 0

    payload = json.loads(captured.out)
    assert payload["organization_name"] == "Anonymized Client LLC"
    assert payload["warnings"]


def test_cli_includes_normalization_warnings(anonymized_path, capsys):
    exit_code = main(["--no-llm", str(anonymized_path)])

    captured = capsys.readouterr()
    assert exit_code == 0

    payload = json.loads(captured.out)
    assert payload["warnings"]
    assert any("sqft derived" in warning for warning in payload["warnings"])


def test_cli_audit_includes_provenance(sample_path, capsys):
    exit_code = main(["--no-llm", "--audit", str(sample_path)])

    captured = capsys.readouterr()
    assert exit_code == 0

    payload = json.loads(captured.out)
    assert payload["provenance"]["sqft"] == "provided"
    assert "proxy_metrics" in payload


def test_cli_missing_file_returns_failure(tmp_path):
    exit_code = main([str(tmp_path / "missing.json")])

    assert exit_code == 1


def test_cli_reports_version(capsys):
    with pytest.raises(SystemExit) as error:
        main(["--version"])

    assert error.value.code == 0
    assert f"officespace-estimator {_package_version()}" in capsys.readouterr().out


def test_cli_writes_output_file(sample_path, tmp_path, capsys):
    output_path = tmp_path / "result.json"

    exit_code = main(
        ["--no-llm", "--output", str(output_path), str(sample_path)]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == ""

    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload["organization_name"] == "Dewey Cheatem & Howe LLP"
    assert payload["sqft_per_employee"] == 125.0


def test_cli_output_write_failure_returns_failure(sample_path, tmp_path):
    missing_parent = tmp_path / "missing" / "result.json"

    exit_code = main(
        ["--no-llm", "--output", str(missing_parent), str(sample_path)]
    )

    assert exit_code == 1
