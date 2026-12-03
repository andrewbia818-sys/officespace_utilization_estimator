"""JSON input adapter."""
import json

from domain.errors import InputError


def parse_json_file(file_path):
    """Read and parse a JSON file, raising :class:`InputError` on failure."""
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError as error:
        raise InputError(f"File not found: {file_path}") from error
    except json.JSONDecodeError as error:
        raise InputError(f"Invalid JSON in {file_path}: {error}") from error
    except OSError as error:
        raise InputError(f"Could not read {file_path}: {error}") from error
