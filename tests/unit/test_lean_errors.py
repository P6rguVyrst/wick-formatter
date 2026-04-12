import pytest

from wick_formatter.formats.lean.errors import (
    LeanError,
    LeanEncodeError,
    LeanDecodeError,
)


def test_encode_error_stores_path():
    err = LeanEncodeError("bad", path=("a", 0, "b"))
    assert err.path == ("a", 0, "b")
    assert "bad" in str(err)


def test_decode_error_stores_line_column():
    err = LeanDecodeError("bad", line=3, column=5)
    assert err.line == 3
    assert err.column == 5
    assert "bad" in str(err)


def test_encode_error_is_lean_error():
    assert issubclass(LeanEncodeError, LeanError)


def test_decode_error_is_lean_error():
    assert issubclass(LeanDecodeError, LeanError)


def test_lean_error_is_exception():
    assert issubclass(LeanError, Exception)
