from wick_formatter.formats.lean.decoder import decode


def test_decode_scalar_root():
    assert decode("42") == 42
    assert decode("alice") == "alice"
    assert decode("T") is True
    assert decode("_") is None


def test_decode_empty_containers():
    assert decode("{}") == {}
    assert decode("[]") == []


def test_decode_tabular():
    text = "[3]:id\tname\n1\talice\n2\tbob\n3\tcarol"
    assert decode(text) == [
        {"id": 1, "name": "alice"},
        {"id": 2, "name": "bob"},
        {"id": 3, "name": "carol"},
    ]


def test_decode_semi_tabular():
    text = (
        "[3]:id\tname\n"
        "1\talice\t~\trole=admin\n"
        "2\tbob\n"
        "3\tcarol\t~\tteam=eng"
    )
    assert decode(text) == [
        {"id": 1, "name": "alice", "role": "admin"},
        {"id": 2, "name": "bob"},
        {"id": 3, "name": "carol", "team": "eng"},
    ]


def test_decode_dot_flatten():
    text = "user.name: alice\nuser.age: 30"
    assert decode(text) == {"user": {"name": "alice", "age": 30}}


def test_decode_block():
    text = "outer:\n\tinner: 1"
    assert decode(text) == {"outer": {"inner": 1}}


def test_decode_trailing_newline_tolerated():
    assert decode("a: 1\n") == {"a": 1}
