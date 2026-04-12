import pytest

from wick_formatter.formats.lean.decoder import parse_scalar
from wick_formatter.formats.lean.errors import LeanDecodeError


def test_reserved_tokens():
    assert parse_scalar("T") is True
    assert parse_scalar("F") is False
    assert parse_scalar("_") is None


def test_decimal_integer():
    assert parse_scalar("42") == 42
    assert parse_scalar("-1") == -1
    assert parse_scalar("0") == 0


def test_hex_integer():
    assert parse_scalar("0xFF") == 255
    assert parse_scalar("-0xFF") == -255


def test_octal_integer():
    assert parse_scalar("0o17") == 15


def test_float():
    assert parse_scalar("3.14") == 3.14
    assert parse_scalar("-0.5") == -0.5
    assert parse_scalar("1e10") == 1e10


def test_bare_string():
    assert parse_scalar("alice") == "alice"
    assert parse_scalar("hello_world") == "hello_world"
    assert parse_scalar("abc-123") == "abc-123"


def test_quoted_string():
    assert parse_scalar('"alice"') == "alice"
    assert parse_scalar('"hello world"') == "hello world"
    assert parse_scalar('""') == ""
    assert parse_scalar('"a\\nb"') == "a\nb"
    assert parse_scalar('"a\\tb"') == "a\tb"
    assert parse_scalar('"a\\"b"') == 'a"b'


def test_empty_container_literals():
    assert parse_scalar("{}") == {}
    assert parse_scalar("[]") == []


def test_unterminated_quoted_string_raises():
    with pytest.raises(LeanDecodeError, match="unterminated"):
        parse_scalar('"unterminated')


def test_invalid_leading_plus_raises():
    with pytest.raises(LeanDecodeError):
        parse_scalar("+42")
