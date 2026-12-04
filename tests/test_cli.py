# test the command-line interface
import json

from presentation.cli import main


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


def test_cli_missing_file_returns_failure(tmp_path):
    exit_code = main([str(tmp_path / "missing.json")])

    assert exit_code == 1
