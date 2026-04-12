"""Temporary debug tests."""

from wick_formatter.formats.lean.encoder import encode
from wick_formatter.formats.lean.decoder import decode


def test_mixed_inline_nested():
    """Dict with both inline and nested values in a list."""
    value = [{'b': None, 'a': [None]}]
    encoded = encode(value)
    print(f"\nInput: {value!r}")
    print(f"Encoded:\n{encoded!r}")
    print(f"Visual:\n{encoded}")
    decoded = decode(encoded)
    assert decoded == value


def test_two_single_key_dicts():
    """Two single-key dicts with different keys."""
    value = [{'a': None}, {'b': None}]
    encoded = encode(value)
    print(f"\nInput: {value!r}")
    print(f"Encoded:\n{encoded!r}")
    print(f"Visual:\n{encoded}")
    decoded = decode(encoded)
    assert decoded == value


def test_string_looks_like_float():
    """String that looks like scientific notation."""
    value = '0e0'
    encoded = encode(value)
    print(f"\nInput: {value!r}")
    print(f"Encoded:\n{encoded!r}")
    decoded = decode(encoded)
    assert decoded == value


def test_dict_with_empty_and_nested_list():
    """Dict with empty list and nested list."""
    value = {'a': [], 'a00000': [None, None]}
    encoded = encode(value)
    print(f"\nInput: {value!r}")
    print(f"Encoded:\n{encoded!r}")
    print(f"Visual:\n{encoded}")
    decoded = decode(encoded)
    assert decoded == value


def test_list_with_dict_and_list():
    """List containing a dict and another list."""
    value = [{'a': [None]}, [None, None]]
    encoded = encode(value)
    print(f"\nInput: {value!r}")
    print(f"Encoded:\n{encoded!r}")
    print(f"Visual:\n{encoded}")
    decoded = decode(encoded)
    assert decoded == value


def test_list_with_scalar_and_dicts():
    """List with scalar, then two dicts with overlapping keys."""
    value = [None, {'b': None}, {'a': None, 'b': None}]
    encoded = encode(value)
    print(f"\nInput: {value!r}")
    print(f"Encoded:\n{encoded!r}")
    print(f"Visual:\n{encoded}")
    decoded = decode(encoded)
    assert decoded == value


def test_list_with_nested_and_scalar_same_key():
    """Two dicts with same key, first nested, second scalar."""
    value = [{'a': [None]}, {'a': None}]
    encoded = encode(value)
    print(f"\nInput: {value!r}")
    print(f"Encoded:\n{encoded!r}")
    print(f"Visual:\n{encoded}")
    decoded = decode(encoded)
    assert decoded == value
