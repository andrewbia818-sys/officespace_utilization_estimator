"""Command-line interface."""
import argparse
import json
import logging
import os
from importlib.metadata import PackageNotFoundError, version
from importlib.resources import files
from pathlib import Path

from application.estimate import run_estimation
from domain.errors import EstimatorError
from infrastructure.config import load_llm_config
from infrastructure.narrative import build_narrative_generator
from infrastructure.parser import parse_json_file
from presentation.output import build_output

DEFAULT_INPUT = files("data").joinpath("sample_client_anonymized.json")
FALLBACK_VERSION = "0.2.0"
logger = logging.getLogger(__name__)


def _package_version() -> str:
    try:
        return version("officespace-utilization-estimator")
    except PackageNotFoundError:
        return FALLBACK_VERSION


def _configure_logging(verbose):
    level_name = "DEBUG" if verbose else os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(levelname)s %(name)s: %(message)s",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="officespace-estimator",
        description=(
            "Estimate office space utilization from organizational proxy data."
        ),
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
        "-o",
        "--output",
        type=Path,
        help="write the JSON result to this file instead of stdout",
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        help="include normalization provenance in the JSON output",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="enable debug logging",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {_package_version()}",
    )
    args = parser.parse_args(argv)

    _configure_logging(args.verbose)

    try:
        data = parse_json_file(args.input_file)
        config = load_llm_config()
        narrative_generator = (
            None if args.no_llm else build_narrative_generator(config)
        )
        result = run_estimation(data, narrative_generator)
    except EstimatorError as error:
        logger.error("%s", error)
        return 1
    except Exception:
        logger.exception("Unexpected error")
        return 1

    output = build_output(result, include_provenance=args.audit)
    rendered = json.dumps(output, indent=2)

    if args.output is None:
        print(rendered)
        return 0

    try:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    except OSError as error:
        logger.error("Could not write %s: %s", args.output, error)
        return 1

    logger.info("Wrote result to %s", args.output)
    return 0
