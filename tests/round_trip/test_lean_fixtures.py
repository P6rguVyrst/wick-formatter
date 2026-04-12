"""File-based LEAN round-trip tests.

For each fixture pair (name.lean + name.json):
  1. Decode the .lean file and compare to the .json expected value.
  2. Re-encode the expected value and verify decode(encode(json)) == json.
"""

import json
import pathlib

import pytest

from wick_formatter.formats.lean.decoder import decode
from wick_formatter.formats.lean.encoder import encode

_FIXTURES_DIR = pathlib.Path(__file__).parent / "fixtures"

_FIXTURE_NAMES = [
    "config_flat",
    "table_users",
    "nested_api",
    "semi_tabular",
]


def _load_fixture(name: str) -> tuple[str, object]:
    lean_text = (_FIXTURES_DIR / f"{name}.lean").read_text(encoding="utf-8")
    expected = json.loads((_FIXTURES_DIR / f"{name}.json").read_text(encoding="utf-8"))
    return lean_text, expected


@pytest.mark.parametrize("name", _FIXTURE_NAMES)
def test_decode_matches_expected(name: str) -> None:
    lean_text, expected = _load_fixture(name)
    actual = decode(lean_text)
    assert actual == expected, (
        f"Fixture {name!r}: decode(.lean) != .json\n"
        f"  decoded:  {actual!r}\n"
        f"  expected: {expected!r}"
    )


@pytest.mark.parametrize("name", _FIXTURE_NAMES)
def test_encode_decode_round_trip(name: str) -> None:
    _, expected = _load_fixture(name)
    encoded = encode(expected)
    decoded = decode(encoded)
    assert decoded == expected, (
        f"Fixture {name!r}: decode(encode(json)) != json\n"
        f"  json:    {expected!r}\n"
        f"  encoded: {encoded!r}\n"
        f"  decoded: {decoded!r}"
    )
