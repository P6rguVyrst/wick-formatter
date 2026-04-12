import pytest

from wick_formatter.registry import (
    Format,
    get,
    list_formats,
    register,
)


def _dummy_encode(v):
    return "dummy"


def _dummy_decode(s):
    return None


def test_format_is_frozen_dataclass():
    fmt = Format(
        name="dummy",
        version="0.1.0",
        description="dummy",
        encode=_dummy_encode,
        decode=_dummy_decode,
    )
    with pytest.raises(Exception):
        fmt.name = "other"  # frozen


def test_register_and_get():
    fmt = Format("dummy", "0.1.0", "d", _dummy_encode, _dummy_decode)
    register(fmt)
    assert get("dummy") is fmt


def test_get_unknown_raises():
    with pytest.raises(ValueError, match="unknown format"):
        get("nope")


def test_duplicate_register_raises():
    fmt = Format("dummy", "0.1.0", "d", _dummy_encode, _dummy_decode)
    register(fmt)
    with pytest.raises(ValueError, match="already registered"):
        register(fmt)


def test_list_formats_sorted():
    a = Format("aaa", "0.1.0", "a", _dummy_encode, _dummy_decode)
    z = Format("zzz", "0.1.0", "z", _dummy_encode, _dummy_decode)
    register(z)
    register(a)
    names = [f.name for f in list_formats()]
    # Expect the two registered formats plus any bundled formats (e.g., json)
    assert "aaa" in names and "zzz" in names
    assert names == sorted(names)
