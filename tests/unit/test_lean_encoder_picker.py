from wick_formatter.formats.lean.encoder import encode


def test_scalar_root():
    assert encode(42) == "42"
    assert encode("alice") == "alice"
    assert encode(True) == "T"
    assert encode(None) == "_"


def test_empty_containers_root():
    assert encode({}) == "{}"
    assert encode([]) == "[]"


def test_flat_dict_prefers_dot_flatten_or_block_by_length():
    # For a flat dict, dot-flatten and block have identical
    # output; ties go to dot-flatten.
    result = encode({"a": 1, "b": 2})
    assert result == "a: 1\nb: 2"


def test_nested_dict_picks_shorter():
    # Block is shorter here (27 chars vs 29 for dot-flatten) due to
    # the prefix repetition in dot-flatten being longer than the
    # indent overhead in block.
    result = encode({"user": {"name": "alice", "age": 30}})
    assert result == "user:\n\tname: alice\n\tage: 30"


def test_uniform_list_of_dicts_picks_tabular():
    result = encode([{"id": 1, "name": "a"}, {"id": 2, "name": "b"}])
    assert result == "[2]:id\tname\n1\ta\n2\tb"


def test_partial_overlap_picks_semi_tabular():
    result = encode(
        [
            {"id": 1, "name": "alice", "role": "admin"},
            {"id": 2, "name": "bob"},
        ]
    )
    assert result == (
        "[2]:id\tname\n"
        "1\talice\t~\trole=admin\n"
        "2\tbob"
    )


def test_heterogeneous_list_picks_block():
    result = encode([1, "two", True, None])
    assert result == "[4]:\n\t1\n\ttwo\n\tT\n\t_"


def test_lean_format_registered():
    import wick_formatter

    fmt = wick_formatter.get("lean")
    assert fmt.name == "lean"
    assert fmt.encode({"a": 1}) == "a: 1"
