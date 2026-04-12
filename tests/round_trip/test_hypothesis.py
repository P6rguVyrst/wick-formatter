"""Hypothesis property-based round-trip tests.

Generates arbitrary JSON-serializable values (subject to the
SPEC section 3.2 exclusions) and asserts decode(encode(v)) == v.
"""

import math

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from wick_formatter.formats.lean.encoder import encode
from wick_formatter.formats.lean.decoder import decode


# Build a recursive strategy for JSON-serializable values that
# satisfy the round-trip contract of SPEC section 3.2.

# Keys must match [A-Za-z_][A-Za-z0-9_-]*
_KEY_ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
_KEY_FIRST = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_"

_keys = st.builds(
    lambda first, rest: first + rest,
    st.sampled_from(_KEY_FIRST),
    st.text(alphabet=_KEY_ALPHABET, min_size=0, max_size=8),
)

# Strings: any Unicode except embedded nulls (json.dumps handles
# the rest).
_strings = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
    min_size=0,
    max_size=20,
)

# Floats: finite only (no NaN, no Infinity).
_floats = st.floats(allow_nan=False, allow_infinity=False, width=64)

# Integers: bounded to keep the search space reasonable.
_ints = st.integers(min_value=-(2**32), max_value=2**32)

_scalars = st.one_of(
    st.none(),
    st.booleans(),
    _ints,
    _floats,
    _strings,
)


def _json_values(max_depth: int = 3) -> st.SearchStrategy:
    return st.recursive(
        _scalars,
        lambda children: st.one_of(
            st.lists(children, max_size=6),
            st.dictionaries(
                keys=_keys,
                values=children,
                max_size=6,
            ),
        ),
        max_leaves=20,
    )


@given(value=_json_values())
@settings(
    max_examples=200,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)
def test_round_trip_property(value):
    encoded = encode(value)
    decoded = decode(encoded)
    _assert_value_equal(decoded, value)


def _assert_value_equal(a, b):
    """Custom equality that tolerates float repr() round-trip jitter."""
    if isinstance(a, float) and isinstance(b, float):
        # Python repr() is designed to round-trip exactly, but be
        # defensive in case of platform edge cases.
        if math.isnan(a) and math.isnan(b):
            return
        assert a == b, f"float mismatch: {a!r} != {b!r}"
        return
    if isinstance(a, dict) and isinstance(b, dict):
        assert set(a.keys()) == set(b.keys()), (
            f"dict key sets differ: {set(a.keys())} vs {set(b.keys())}"
        )
        for k in a:
            _assert_value_equal(a[k], b[k])
        return
    if isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), (
            f"list length differs: {len(a)} vs {len(b)}"
        )
        for x, y in zip(a, b):
            _assert_value_equal(x, y)
        return
    assert a == b, f"mismatch: {a!r} != {b!r}"
