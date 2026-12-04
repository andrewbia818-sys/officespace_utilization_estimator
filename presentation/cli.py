"""Command-line interface."""
import argparse
from dataclasses import replace
from importlib.resources import files
import json
import logging
import os

from application.estimate import run_estimation
from domain.errors import EstimatorError
from infrastructure.config import load_llm_config
from infrastructure.parser import parse_json_file
from presentation.output import build_output

DEFAULT_INPUT = files("data").joinpath("sample_client_anonymized.json")
logger = logging.getLogger(__name__)


def _configure_logging(verbose):
    level_name = "DEBUG" if verbose else os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(levelname)s %(name)s: %(message)s",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Estimate office space utilization from organizational proxy data."
    )
    parser.add_argument(
        "input_file",
        nargs="?",
        default=DEFAULT_INPUT,
        help=f"path to the client JSON file (default: {DEFAULT_INPUT})",
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="skip the LLM and use the deterministic interpretation template",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="enable debug logging",
    )
    args = parser.parse_args(argv)

    _configure_logging(args.verbose)

    try:
        data = parse_json_file(args.input_file)
        config = load_llm_config()
        if args.no_llm:
            config = replace(config, enabled=False)
        result = run_estimation(data, config)
    except EstimatorError as error:
        logger.error("%s", error)
        return 1
    except Exception:
        logger.exception("Unexpected error")
        return 1

    print(json.dumps(build_output(result), indent=2))
    return 0
