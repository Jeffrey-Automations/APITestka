"""``apitestka import``: turn an OpenAPI document or a Postman collection into an action file."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from je_api_testka.cli.cli_common import EXIT_OK, EXIT_USAGE
from je_api_testka.cli.import_specs import AUTO, SPEC_FORMATS, import_spec_file
from je_api_testka.utils.exception.exceptions import APITesterException


def _tell(message: str) -> None:
    print(f"apitestka import: {message}", file=sys.stderr)


def _write(path: str, content: Any) -> None:
    Path(path).write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")


def cmd_import(args: argparse.Namespace) -> int:
    """Return 0 when the file was written and 2 when the document could not be converted."""
    try:
        result = import_spec_file(args.input, args.format, args.base_url)
        _write(args.output, result.actions)
        if args.profile:
            _write(args.profile, result.variables)
    except (APITesterException, OSError, ValueError) as error:
        _tell(f"{args.input}: {error}")
        return EXIT_USAGE
    for note in result.notes:
        _tell(note)
    if result.variables and not args.profile:
        _tell("the collection has variables of its own; write them to a profile with --profile FILE")
    if result.unset_variables:
        _tell(f"set these variables for the run: {', '.join(result.unset_variables)}")
    return EXIT_OK


def configure_import_parser(parser: argparse.ArgumentParser) -> None:
    """Add the arguments of ``apitestka import``."""
    parser.add_argument("input", help="OpenAPI 3 document (JSON or YAML) or Postman 2.1 collection")
    parser.add_argument("output", help="Destination JSON file")
    parser.add_argument("--format", choices=SPEC_FORMATS, default=AUTO, help="Source format (default: auto)")
    parser.add_argument("--base-url", default="",
                        help="OpenAPI: use this instead of the document's server, e.g. '{{base}}'")
    parser.add_argument("--profile", metavar="FILE",
                        help="Postman: write the collection's variables here, for apitestka run --env")
    parser.set_defaults(func=cmd_import)
