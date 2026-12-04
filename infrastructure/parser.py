"""JSON input adapter."""
import json

from domain.errors import InputError


def parse_json_file(file_path):
    """Read and parse a JSON file or package resource.

    ``file_path`` may be a filesystem path or an ``importlib.resources``
    traversable, which is how the packaged default sample is supplied.
    """
    try:
        if hasattr(file_path, "read_text"):
            text = file_path.read_text(encoding="utf-8")
            return json.loads(text)
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError as error:
        raise InputError(f"File not found: {file_path}") from error
    except json.JSONDecodeError as error:
        raise InputError(f"Invalid JSON in {file_path}: {error}") from error
    except OSError as error:
        raise InputError(f"Could not read {file_path}: {error}") from error
