# test the JSON input adapter
import pytest

from domain.errors import InputError
from infrastructure.parser import parse_json_file


def test_parse_json_file(sample_path):
    data = parse_json_file(sample_path)

    assert data is not None
    assert data["organization_name"] == "Dewey Cheatem & Howe LLP"
    assert data["employees"] == 960
    assert data["sqft"] == 120000


def test_parse_missing_file_raises_input_error(tmp_path):
    with pytest.raises(InputError, match="File not found"):
        parse_json_file(tmp_path / "missing.json")


def test_parse_invalid_json_raises_input_error(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{not valid json", encoding="utf-8")

    with pytest.raises(InputError, match="Invalid JSON"):
        parse_json_file(path)
