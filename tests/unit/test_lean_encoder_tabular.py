from wick_formatter.formats.lean.encoder import (
    encode_tabular,
    is_tabular_shape,
)


def test_uniform_list_of_dicts_is_tabular():
    rows = [
        {"id": 1, "name": "alice"},
        {"id": 2, "name": "bob"},
        {"id": 3, "name": "carol"},
    ]
    assert is_tabular_shape(rows) is True


def test_different_keys_not_tabular():
    rows = [{"id": 1}, {"name": "bob"}]
    assert is_tabular_shape(rows) is False


def test_different_key_order_not_tabular():
    # Same key set, different insertion order — NOT tabular per
    # §2.2.3 of SPEC.md.
    rows = [{"a": 1, "b": 2}, {"b": 2, "a": 1}]
    assert is_tabular_shape(rows) is False


def test_empty_list_not_tabular():
    assert is_tabular_shape([]) is False


def test_list_of_scalars_not_tabular():
    assert is_tabular_shape([1, 2, 3]) is False


def test_tabular_encoding():
    rows = [
        {"id": 1, "name": "alice"},
        {"id": 2, "name": "bob"},
        {"id": 3, "name": "carol"},
    ]
    result = encode_tabular(rows)
    assert result == (
        "[3]:id\tname\n"
        "1\talice\n"
        "2\tbob\n"
        "3\tcarol"
    )


def test_tabular_with_boolean():
    rows = [{"a": True}, {"a": False}]
    result = encode_tabular(rows)
    assert result == "[2]:a\nT\nF"
