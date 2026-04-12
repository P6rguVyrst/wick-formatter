import math

import pytest

from wick_formatter.formats.lean.encoder import encode_scalar
from wick_formatter.formats.lean.errors import LeanEncodeError


def test_true_false_none():
    assert encode_scalar(True) == "T"
    assert encode_scalar(False) == "F"
    assert encode_scalar(None) == "_"


def test_integer():
    assert encode_scalar(42) == "42"
    assert encode_scalar(-1) == "-1"
    assert encode_scalar(0) == "0"


def test_float():
    assert encode_scalar(3.14) == "3.14"
    assert encode_scalar(-0.5) == "-0.5"
    assert encode_scalar(1.0) == "1.0"


def test_float_nan_raises():
    with pytest.raises(LeanEncodeError, match="NaN"):
        encode_scalar(math.nan)


def test_float_infinity_raises():
    with pytest.raises(LeanEncodeError, match="Infinity"):
        encode_scalar(math.inf)
    with pytest.raises(LeanEncodeError, match="Infinity"):
        encode_scalar(-math.inf)


def test_bare_string_allowed():
    assert encode_scalar("alice") == "alice"
    assert encode_scalar("hello_world") == "hello_world"
    assert encode_scalar("abc-123") == "abc-123"


def test_string_that_looks_like_int_quoted():
    assert encode_scalar("42") == '"42"'


def test_string_that_looks_like_float_quoted():
    assert encode_scalar("3.14") == '"3.14"'


def test_reserved_tokens_quoted():
    assert encode_scalar("T") == '"T"'
    assert encode_scalar("F") == '"F"'
    assert encode_scalar("_") == '"_"'


def test_string_with_special_chars_quoted():
    assert encode_scalar("hello world") == '"hello world"'
    assert encode_scalar("a@b") == '"a@b"'
    assert encode_scalar("") == '""'


def test_string_with_newline_escaped():
    assert encode_scalar("a\nb") == '"a\\nb"'


def test_string_with_tab_escaped():
    assert encode_scalar("a\tb") == '"a\\tb"'


def test_string_with_backslash_escaped():
    assert encode_scalar("a\\b") == '"a\\\\b"'


def test_string_with_double_quote_escaped():
    assert encode_scalar('a"b') == '"a\\"b"'


def test_empty_dict_literal():
    assert encode_scalar({}) == "{}"


def test_empty_list_literal():
    assert encode_scalar([]) == "[]"


def test_unsupported_type_raises():
    with pytest.raises(LeanEncodeError, match="unsupported type"):
        encode_scalar(b"bytes")
