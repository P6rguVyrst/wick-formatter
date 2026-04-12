import pytest

from wick_formatter.cli import build_parser


def test_parser_has_format_flag():
    parser = build_parser()
    args = parser.parse_args(["--format", "lean", "encode"])
    assert args.format == "lean"
    assert args.command == "encode"


def test_parser_defaults_format_to_lean():
    parser = build_parser()
    args = parser.parse_args(["encode"])
    assert args.format == "lean"


def test_parser_encode_subcommand():
    parser = build_parser()
    args = parser.parse_args(["encode"])
    assert args.command == "encode"


def test_parser_decode_subcommand():
    parser = build_parser()
    args = parser.parse_args(["decode"])
    assert args.command == "decode"


def test_parser_list_formats_flag():
    parser = build_parser()
    args = parser.parse_args(["--list-formats"])
    assert args.list_formats is True


def test_parser_unknown_subcommand_errors(capsys):
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["frobnicate"])
