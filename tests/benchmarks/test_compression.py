"""Compression gate: LEAN must produce >=30% fewer chars than JSON.

Runs on every pytest invocation when benchmark deps are installed.
No Ollama or --run-benchmarks flag needed — this is a pure
encode-and-measure test.
"""

import pytest

from wick_formatter import get, decode


@pytest.fixture(scope="module")
def lean():
    return get("lean")


@pytest.fixture(scope="module")
def json_fmt():
    return get("json")


@pytest.fixture(scope="module")
def zon():
    try:
        return get("zon")
    except ValueError:
        pytest.skip("zon-format not installed")


def _compression_ratio(lean, json_fmt, items):
    """Compute 1 - (lean_chars / json_chars) over a list of WTQItems."""
    total_json = 0
    total_lean = 0
    for item in items:
        json_enc = json_fmt.encode(item.table)
        lean_enc = lean.encode(item.table)
        total_json += len(json_enc)
        total_lean += len(lean_enc)
    if total_json == 0:
        pytest.skip("no items to measure")
    return 1 - (total_lean / total_json)


def test_roundtrip_lossless(lean, all_items):
    """HARD GATE: Every benchmark item must round-trip losslessly.

    This is the core guarantee that separates LEAN from lossy compression.
    If this fails, nothing else matters.
    """
    failures = []
    for item in all_items:
        encoded = lean.encode(item.table)
        decoded = decode(encoded)
        if decoded != item.table:
            failures.append(item.id)
    assert not failures, (
        f"ROUND-TRIP GATE FAILED: {len(failures)}/{len(all_items)} items "
        f"did not round-trip losslessly. IDs: {failures}"
    )


def test_lean_encodes_without_error(lean, all_items):
    """Smoke test: every benchmark item encodes without raising."""
    for item in all_items:
        lean.encode(item.table)


def test_compression_ratio_wtq(lean, json_fmt, wtq_items):
    """WTQ corpus alone should show significant compression."""
    ratio = _compression_ratio(lean, json_fmt, wtq_items)
    assert ratio >= 0.20, (
        f"WTQ compression ratio {ratio:.3f} is below 0.20 — "
        f"investigate before running full gate"
    )


def test_compression_ratio_custom(lean, json_fmt, custom_items):
    """Custom corpus alone should show positive compression."""
    if not custom_items:
        pytest.skip("no custom items")
    ratio = _compression_ratio(lean, json_fmt, custom_items)
    assert ratio > 0.0, (
        f"Custom corpus compression ratio {ratio:.3f} is non-positive"
    )


def test_compression_gate_combined(lean, json_fmt, all_items):
    """The actual v0.1.0 gate: combined corpus >= 30%."""
    ratio = _compression_ratio(lean, json_fmt, all_items)
    assert ratio >= 0.30, (
        f"COMPRESSION GATE FAILED: ratio {ratio:.3f} < 0.30"
    )


def _zon_compression_ratio(zon, json_fmt, items):
    """Compute 1 - (zon_chars / json_chars) over a list of WTQItems."""
    total_json = 0
    total_zon = 0
    for item in items:
        json_enc = json_fmt.encode(item.table)
        zon_enc = zon.encode(item.table)
        total_json += len(json_enc)
        total_zon += len(zon_enc)
    if total_json == 0:
        pytest.skip("no items to measure")
    return 1 - (total_zon / total_json)


def test_zon_roundtrip(zon, all_items):
    """Informational: ZON round-trip (external dep, warns only)."""
    failures = []
    for item in all_items:
        encoded = zon.encode(item.table)
        decoded = zon.decode(encoded)
        if decoded != item.table:
            failures.append(item.id)
    if failures:
        import warnings
        warnings.warn(
            f"ZON round-trip issues: {len(failures)}/{len(all_items)} items. "
            f"IDs: {failures[:5]}{'...' if len(failures) > 5 else ''}"
        )


def test_zon_encodes_without_error(zon, all_items):
    """Smoke test: every benchmark item encodes without raising."""
    for item in all_items:
        zon.encode(item.table)


def test_zon_compression_ratio(zon, json_fmt, all_items):
    """ZON compression on combined corpus."""
    ratio = _zon_compression_ratio(zon, json_fmt, all_items)
    assert ratio >= 0.10, f"ZON compression ratio {ratio:.3f} is below 0.10"


def test_format_comparison(lean, zon, json_fmt, all_items):
    """Compare LEAN and ZON compression (informational)."""
    lean_ratio = _compression_ratio(lean, json_fmt, all_items)
    zon_ratio = _zon_compression_ratio(zon, json_fmt, all_items)
    print(f"\n  LEAN compression: {lean_ratio:.1%}")
    print(f"  ZON compression:  {zon_ratio:.1%}")
    print(f"  Difference:       {lean_ratio - zon_ratio:+.1%} (LEAN {'better' if lean_ratio > zon_ratio else 'worse'})")
