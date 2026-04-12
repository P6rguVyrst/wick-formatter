from tests.benchmarks.scoring import normalized_exact_match, normalise


def test_identical():
    assert normalized_exact_match("42", "42") is True


def test_case_insensitive():
    assert normalized_exact_match("Alice", "alice") is True


def test_whitespace_collapsed():
    assert normalized_exact_match(" 42 ", "42") is True
    assert normalized_exact_match("Alice  Bob", "Alice Bob") is True


def test_punctuation_stripped():
    assert normalized_exact_match("42.", "42") is True
    assert normalized_exact_match("alice!", "alice") is True


def test_different_values():
    assert normalized_exact_match("42", "43") is False
    assert normalized_exact_match("alice", "bob") is False


def test_normalise_empty():
    assert normalise("") == ""
    assert normalise("   ") == ""
