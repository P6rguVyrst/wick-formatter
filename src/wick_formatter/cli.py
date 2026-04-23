"""wick-formatter CLI entry point."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from wick_formatter import get, list_formats
from wick_formatter.formats.lean.errors import LeanError
from wick_formatter._version import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wick-formatter",
        description=(
            "Compact text formats for feeding structured data "
            "into LLM contexts."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"wick-formatter {__version__}",
    )
    parser.add_argument(
        "--list-formats",
        action="store_true",
        dest="list_formats",
        help="List registered formats and exit.",
    )
    parser.add_argument(
        "--format",
        default="lean",
        help="Format to use for encode/decode (default: lean).",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=["encode", "decode", "benchmark"],
        help="Subcommand to run.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Max WTQ items for benchmark (default: 50).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_formats:
        for fmt in list_formats():
            print(f"{fmt.name} ({fmt.version}) — {fmt.description}")
        return 0

    if args.command is None:
        parser.error("no subcommand given (expected encode, decode, or benchmark)")
        return 2  # unreachable

    if args.command == "benchmark":
        from wick_formatter.benchmark import run
        return run(limit=args.limit)

    try:
        fmt = get(args.format)
    except ValueError as exc:
        print(f"wick-formatter: {exc}", file=sys.stderr)
        return 1

    input_text = sys.stdin.read()

    try:
        if args.command == "encode":
            try:
                value = json.loads(input_text)
            except json.JSONDecodeError as exc:
                print(
                    f"wick-formatter: invalid JSON input: {exc.msg}",
                    file=sys.stderr,
                )
                return 1
            sys.stdout.write(fmt.encode(value))
            if not sys.stdout.isatty():
                sys.stdout.write("\n")
            return 0
        else:  # decode
            value = fmt.decode(input_text.rstrip("\n"))
            sys.stdout.write(json.dumps(value))
            sys.stdout.write("\n")
            return 0
    except LeanError as exc:
        print(f"wick-formatter: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # defensive boundary
        print(
            f"wick-formatter: unexpected error: {exc}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
