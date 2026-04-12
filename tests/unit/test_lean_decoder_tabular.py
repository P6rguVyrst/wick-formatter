import pytest

from wick_formatter.formats.lean.decoder import (
    parse_tabular,
    parse_semi_tabular,
    parse_header_and_body,
)
from wick_formatter.formats.lean.errors import LeanDecodeError


def test_parse_header_and_body_tabular():
    text = "[3]:id\tname\n1\talice\n2\tbob\n3\tcarol"
    header_n, keys, body_lines = parse_header_and_body(text)
    assert header_n == 3
    assert keys == ["id", "name"]
    assert body_lines == ["1\talice", "2\tbob", "3\tcarol"]


def test_parse_tabular_basic():
    text = "[3]:id\tname\n1\talice\n2\tbob\n3\tcarol"
    result = parse_tabular(text)
    assert result == [
        {"id": 1, "name": "alice"},
        {"id": 2, "name": "bob"},
        {"id": 3, "name": "carol"},
    ]


def test_parse_tabular_row_count_mismatch():
    text = "[3]:id\n1\n2"
    with pytest.raises(LeanDecodeError, match="row count"):
        parse_tabular(text)


def test_parse_tabular_column_count_mismatch():
    text = "[1]:id\tname\n1"
    with pytest.raises(LeanDecodeError, match="column count"):
        parse_tabular(text)


def test_parse_semi_tabular_basic():
    text = (
        "[3]:id\tname\n"
        "1\talice\t~\trole=admin\n"
        "2\tbob\n"
        "3\tcarol\t~\tteam=eng"
    )
    result = parse_semi_tabular(text)
    assert result == [
        {"id": 1, "name": "alice", "role": "admin"},
        {"id": 2, "name": "bob"},
        {"id": 3, "name": "carol", "team": "eng"},
    ]


def test_parse_semi_tabular_multiple_extras():
    text = (
        "[2]:id\tname\n"
        "1\talice\n"
        "2\tbob\t~\tteam=eng\tlevel=senior"
    )
    result = parse_semi_tabular(text)
    assert result == [
        {"id": 1, "name": "alice"},
        {"id": 2, "name": "bob", "team": "eng", "level": "senior"},
    ]
