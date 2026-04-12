from wick_formatter.formats.lean.encoder import encode_block


def test_flat_dict_block():
    result = encode_block({"a": 1, "b": 2})
    assert result == "a: 1\nb: 2"


def test_nested_dict_block():
    result = encode_block({"outer": {"inner": 1}})
    assert result == "outer:\n\tinner: 1"


def test_deeply_nested_dict_block():
    result = encode_block({"a": {"b": {"c": 1}}})
    assert result == "a:\n\tb:\n\t\tc: 1"


def test_list_block():
    result = encode_block([1, 2, 3])
    assert result == "[3]:\n\t1\n\t2\n\t3"


def test_list_of_dicts_block():
    # Note: tabular is NOT used here because we call encode_block
    # directly. The picker will choose tabular when called from
    # the top level.
    result = encode_block([{"a": 1}, {"a": 2}])
    assert result == "[2]:\n\ta: 1\n\ta: 2"


def test_dict_with_list_value_block():
    result = encode_block({"items": [1, 2]})
    assert result == "items:\n\t[2]:\n\t\t1\n\t\t2"


def test_empty_dict_block():
    assert encode_block({}) == "{}"


def test_empty_list_block():
    assert encode_block([]) == "[]"
