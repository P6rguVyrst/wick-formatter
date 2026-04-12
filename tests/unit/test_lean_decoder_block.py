from wick_formatter.formats.lean.decoder import parse_block


def test_flat_dict_block():
    assert parse_block("a: 1\nb: 2") == {"a": 1, "b": 2}


def test_nested_dict_block():
    text = "outer:\n\tinner: 1"
    assert parse_block(text) == {"outer": {"inner": 1}}


def test_deeply_nested_dict_block():
    text = "a:\n\tb:\n\t\tc: 1"
    assert parse_block(text) == {"a": {"b": {"c": 1}}}


def test_list_block():
    text = "[3]:\n\t1\n\t2\n\t3"
    assert parse_block(text) == [1, 2, 3]


def test_list_of_dicts_block():
    text = "[2]:\n\ta: 1\n\ta: 2"
    # Note: this is a quirky block list where each element is a
    # one-key dict encoded in-line. The decoder accepts it.
    assert parse_block(text) == [{"a": 1}, {"a": 2}]


def test_dict_with_list_value_block():
    text = "items:\n\t[2]:\n\t\t1\n\t\t2"
    assert parse_block(text) == {"items": [1, 2]}
