import pytest

from wick_formatter.formats.lean.encoder import encode_dot_flatten
from wick_formatter.formats.lean.errors import LeanEncodeError


def test_flat_dict():
    result = encode_dot_flatten({"a": 1, "b": 2})
    assert result == "a: 1\nb: 2"


def test_nested_dict():
    result = encode_dot_flatten(
        {"user": {"name": "alice", "age": 30}, "version": 2}
    )
    assert result == (
        "user.name: alice\n"
        "user.age: 30\n"
        "version: 2"
    )


def test_dict_with_list_uses_index_segments():
    result = encode_dot_flatten({"items": [1, 2, 3]})
    assert result == "items.0: 1\nitems.1: 2\nitems.2: 3"


def test_string_value_quoted_when_needed():
    result = encode_dot_flatten({"email": "alice@example.com"})
    assert result == 'email: "alice@example.com"'


def test_invalid_key_raises():
    with pytest.raises(LeanEncodeError, match="invalid key"):
        encode_dot_flatten({"bad key": 1})


def test_empty_dict_returns_empty_string():
    assert encode_dot_flatten({}) == ""
