"""Shared pytest fixtures for wick-formatter tests."""

import pytest

from wick_formatter.registry import _REGISTRY


@pytest.fixture(autouse=True)
def _reset_registry():
    """Each test starts with bundled formats but no test-registered formats.

    Saves the current state, clears non-bundled formats, yields, then restores.
    This prevents test-registered dummy formats from leaking across test boundaries,
    while ensuring bundled formats (like JSON) are always available.
    """
    saved = dict(_REGISTRY)
    # Identify bundled formats by checking which ones are present at startup
    # (includes optional formats like zon if installed)
    bundled_names = {"json", "lean", "zon"}
    bundled = {k: v for k, v in _REGISTRY.items() if k in bundled_names}
    _REGISTRY.clear()
    _REGISTRY.update(bundled)
    yield
    _REGISTRY.clear()
    _REGISTRY.update(saved)
