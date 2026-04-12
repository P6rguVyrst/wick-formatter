"""Regression tests for bugs found during hypothesis property-based testing.

Each test here was discovered by the hypothesis round-trip suite
(tests/round_trip/test_hypothesis.py) and then minimised to the smallest
reproducer.  The tests are kept in the unit suite so they run fast and without
hypothesis overhead, while the property-based suite continues to guard against
new regressions.
"""

from wick_formatter.formats.lean.encoder import encode
from wick_formatter.formats.lean.decoder import decode


def test_mixed_inline_nested():
    """Dict inside a list where one key is scalar (inline) and another is a list (block).

    Hypothesis found that the decoder mis-attributed the nested list to the wrong
    parent when a single dict contained both an inline-encoded scalar value and a
    block-encoded list value.
    """
    value = [{'b': None, 'a': [None]}]
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_two_single_key_dicts():
    """Two successive single-key dicts with different keys in a list.

    Hypothesis found that the tabular encoder collapsed the two dicts into a
    single-column table, causing the decoder to merge them into one dict.
    """
    value = [{'a': None}, {'b': None}]
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_string_looks_like_float():
    """String whose content matches Python scientific-notation float syntax.

    Hypothesis found that strings like '0e0' were decoded as the float 0.0
    instead of being returned as strings, because the scalar decoder applied
    float-coercion before checking whether the original token was quoted.
    """
    value = '0e0'
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_dict_with_empty_and_nested_list():
    """Dict with one empty-list value and one multi-element list value.

    Hypothesis found that the block decoder dropped the empty list entirely,
    replacing it with None, when the same dict also contained a non-empty
    block-encoded list.
    """
    value = {'a': [], 'a00000': [None, None]}
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_list_with_dict_and_list():
    """Top-level list containing a dict followed by a bare list.

    Hypothesis found that the dispatcher confused the bare list sibling with
    a continuation of the dict's block-encoded value, merging them incorrectly.
    """
    value = [{'a': [None]}, [None, None]]
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_list_with_scalar_and_dicts():
    """List with a leading scalar followed by dicts that share a key.

    Hypothesis found that the semi-tabular encoder skipped the leading scalar
    when constructing the header row, causing the decoder to misalign columns
    and lose the scalar element.
    """
    value = [None, {'b': None}, {'a': None, 'b': None}]
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_list_with_nested_and_scalar_same_key():
    """Two dicts sharing a key where the first value is a list and the second is scalar.

    Hypothesis found that the decoder assumed a key's type was uniform across
    all rows of a block section, and coerced the second (scalar) value to a
    list when it encountered the same key that was block-encoded in the first row.
    """
    value = [{'a': [None]}, {'a': None}]
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_string_value_is_colon():
    """Dict where one value is the string ':' and another is a nested list.

    Hypothesis found that when encoding a dict with mixed inline and block values,
    a quoted string containing ':' was misidentified as a dict entry by the decoder
    because it contained a colon character.
    """
    value = [{'a': ':', 'b': [None]}]
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_string_colon_space_scalar():
    """Top-level string containing ': ' (the key-value separator pattern).

    Hypothesis found that the decoder's dispatch logic used `': ' in text` to
    detect dot-flatten format, causing quoted strings containing ': ' to be
    misrouted. Fixed by checking for leading quote before assuming ': '
    indicates a key-value pattern.
    """
    value = ': '
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_string_colon_space_in_list():
    """List containing a string with ': ' (the key-value separator pattern).

    Hypothesis found that block list parsing used `': ' in content` to detect
    dict entries, causing quoted strings containing ': ' to be misidentified
    as dicts. Fixed by checking for leading quote.
    """
    value = [': ']
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value


def test_string_with_embedded_colon_space():
    """String with ': ' embedded in the middle.

    Ensures strings like 'key: value' round-trip correctly as strings,
    not as dicts.
    """
    value = 'a: b'
    encoded = encode(value)
    decoded = decode(encoded)
    assert decoded == value
