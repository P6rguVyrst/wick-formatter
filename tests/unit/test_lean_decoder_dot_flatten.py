from wick_formatter.formats.lean.decoder import parse_dot_flatten


def test_flat_dict():
    result = parse_dot_flatten("a: 1\nb: 2")
    assert result == {"a": 1, "b": 2}


def test_nested_dict():
    result = parse_dot_flatten(
        "user.name: alice\nuser.age: 30\nversion: 2"
    )
    assert result == {
        "user": {"name": "alice", "age": 30},
        "version": 2,
    }


def test_list_via_index_segments():
    result = parse_dot_flatten(
        "items.0: 1\nitems.1: 2\nitems.2: 3"
    )
    assert result == {"items": [1, 2, 3]}


def test_string_value_quoted():
    result = parse_dot_flatten('email: "alice@example.com"')
    assert result == {"email": "alice@example.com"}
