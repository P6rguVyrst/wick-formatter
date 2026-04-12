import json as stdlib_json

import pytest

import wick_formatter
from wick_formatter.registry import get, list_formats


def test_json_format_registered_after_import():
    fmt = get("json")
    assert fmt.name == "json"


def test_json_encode_matches_stdlib():
    fmt = get("json")
    value = {"a": 1, "b": [True, None, "x"]}
    assert fmt.encode(value) == stdlib_json.dumps(value)


def test_json_round_trip():
    fmt = get("json")
    value = {"a": 1, "b": [True, None, "x"], "c": 1.5}
    assert fmt.decode(fmt.encode(value)) == value


def test_list_formats_includes_json():
    names = [f.name for f in list_formats()]
    assert "json" in names
