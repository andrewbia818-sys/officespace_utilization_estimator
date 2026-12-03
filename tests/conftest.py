import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PATH = ROOT / "data" / "sample_client.json"


@pytest.fixture
def sample_path():
    return SAMPLE_PATH


@pytest.fixture
def sample_data():
    return json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
