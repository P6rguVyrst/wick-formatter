from wick_formatter.formats.lean.encoder import (
    encode_semi_tabular,
    is_semi_tabular_shape,
)


def test_partial_overlap_is_semi_tabular():
    rows = [
        {"id": 1, "name": "alice", "role": "admin"},
        {"id": 2, "name": "bob"},
        {"id": 3, "name": "carol", "team": "eng"},
    ]
    assert is_semi_tabular_shape(rows) is True


def test_exact_match_is_not_semi_tabular():
    rows = [{"a": 1}, {"a": 2}]
    # Tabular strictly better.
    assert is_semi_tabular_shape(rows) is False


def test_no_common_keys_not_semi_tabular():
    rows = [{"a": 1}, {"b": 2}]
    assert is_semi_tabular_shape(rows) is False


def test_extras_with_container_not_semi_tabular():
    rows = [
        {"id": 1, "meta": {"k": "v"}},
        {"id": 2},
    ]
    assert is_semi_tabular_shape(rows) is False


def test_semi_tabular_encoding():
    rows = [
        {"id": 1, "name": "alice", "role": "admin"},
        {"id": 2, "name": "bob"},
        {"id": 3, "name": "carol", "team": "eng"},
    ]
    result = encode_semi_tabular(rows)
    assert result == (
        "[3]:id\tname\n"
        "1\talice\t~\trole=admin\n"
        "2\tbob\n"
        "3\tcarol\t~\tteam=eng"
    )


def test_multiple_extras_per_row():
    rows = [
        {"id": 1, "name": "alice"},
        {"id": 2, "name": "bob", "team": "eng", "level": "senior"},
    ]
    result = encode_semi_tabular(rows)
    assert result == (
        "[2]:id\tname\n"
        "1\talice\n"
        "2\tbob\t~\tteam=eng\tlevel=senior"
    )
