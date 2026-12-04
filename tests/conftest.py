import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PATH = ROOT / "tests" / "fixtures" / "sample_client.json"
ANONYMIZED_PATH = ROOT / "data" / "sample_client_anonymized.json"


@pytest.fixture
def sample_path():
    return SAMPLE_PATH


@pytest.fixture
def sample_data():
    return json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def anonymized_path():
    return ANONYMIZED_PATH


@pytest.fixture
def anonymized_data():
    return json.loads(ANONYMIZED_PATH.read_text(encoding="utf-8"))
