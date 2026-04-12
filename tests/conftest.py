"""Shared pytest fixtures for wick-formatter tests."""

import pytest

from wick_formatter.registry import _REGISTRY


@pytest.fixture(autouse=True)
def _reset_registry():
    """Each test starts with an empty registry.

    Saves the current state, clears, yields, then restores.
    This prevents test-registered dummy formats from leaking
    across test boundaries.
    """
    saved = dict(_REGISTRY)
    _REGISTRY.clear()
    yield
    _REGISTRY.clear()
    _REGISTRY.update(saved)
