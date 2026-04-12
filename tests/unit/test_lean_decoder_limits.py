"""Tests for LEAN decoder resource limits."""

import pytest

from wick_formatter.formats.lean.decoder import (
    decode,
    DecodeLimits,
    DEFAULT_LIMITS,
)
from wick_formatter.formats.lean.errors import LeanResourceLimitError


class TestInputSizeLimit:
    def test_default_limit_is_1gb(self):
        assert DEFAULT_LIMITS.max_input_bytes == 1024 * 1024 * 1024

    def test_small_input_passes(self):
        result = decode("hello", limits=DecodeLimits(max_input_bytes=1000))
        assert result == "hello"

    def test_input_exceeding_limit_raises(self):
        # 10 bytes limit, input is larger
        with pytest.raises(LeanResourceLimitError, match="input size .* exceeds limit"):
            decode("hello world", limits=DecodeLimits(max_input_bytes=5))

    def test_disabled_limit_allows_any_size(self):
        large_input = "x" * 10000
        result = decode(large_input, limits=DecodeLimits(max_input_bytes=None))
        assert result == large_input


class TestRecursionDepthLimit:
    def test_default_limit_is_100(self):
        assert DEFAULT_LIMITS.max_recursion_depth == 100

    def test_shallow_nesting_passes(self):
        text = "a:\n\tb: 1"
        result = decode(text, limits=DecodeLimits(max_recursion_depth=10))
        assert result == {"a": {"b": 1}}

    def test_deep_nesting_raises(self):
        # Create deeply nested structure: a:\n\tb:\n\t\tc:\n\t\t\td: 1
        lines = []
        for i in range(15):
            indent = "\t" * i
            lines.append(f"{indent}level{i}:")
        lines.append("\t" * 15 + "1")
        text = "\n".join(lines)

        with pytest.raises(LeanResourceLimitError, match="recursion depth .* exceeds limit"):
            decode(text, limits=DecodeLimits(max_recursion_depth=10))

    def test_disabled_limit_allows_deep_nesting(self):
        lines = []
        for i in range(50):
            indent = "\t" * i
            lines.append(f"{indent}level{i}:")
        lines.append("\t" * 50 + "leaf")
        text = "\n".join(lines)

        result = decode(text, limits=DecodeLimits(max_recursion_depth=None))
        # Verify we got a deeply nested structure
        current = result
        for i in range(50):
            assert f"level{i}" in current
            current = current[f"level{i}"]
        assert current == "leaf"


class TestCollectionSizeLimit:
    def test_default_limit_is_10_million(self):
        assert DEFAULT_LIMITS.max_collection_size == 10_000_000

    def test_small_list_passes(self):
        text = "[3]:\n\t1\n\t2\n\t3"
        result = decode(text, limits=DecodeLimits(max_collection_size=100))
        assert result == [1, 2, 3]

    def test_list_exceeding_limit_raises(self):
        text = "[100]:\n" + "\n".join("\t" + str(i) for i in range(100))
        with pytest.raises(LeanResourceLimitError, match="list size .* exceeds limit"):
            decode(text, limits=DecodeLimits(max_collection_size=10))

    def test_tabular_exceeding_limit_raises(self):
        rows = "\n".join(f"{i}\t{i}" for i in range(100))
        text = f"[100]:a\tb\n{rows}"
        with pytest.raises(LeanResourceLimitError, match="row count .* exceeds limit"):
            decode(text, limits=DecodeLimits(max_collection_size=10))

    def test_disabled_limit_allows_large_collections(self):
        text = "[1000]:\n" + "\n".join("\t" + str(i) for i in range(1000))
        result = decode(text, limits=DecodeLimits(max_collection_size=None))
        assert len(result) == 1000


class TestLimitsInteraction:
    def test_all_limits_disabled(self):
        no_limits = DecodeLimits(
            max_input_bytes=None,
            max_recursion_depth=None,
            max_collection_size=None,
        )
        text = "[5]:\n\t1\n\t2\n\t3\n\t4\n\t5"
        result = decode(text, limits=no_limits)
        assert result == [1, 2, 3, 4, 5]

    def test_default_limits_used_when_none_passed(self):
        # Should use DEFAULT_LIMITS which allows reasonable input
        result = decode("hello")
        assert result == "hello"
