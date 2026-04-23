"""wick-formatter — compact text formats for LLM contexts."""

from wick_formatter.registry import Format, get, list_formats  # noqa: F401

# Import bundled format modules for side-effect registration.
from wick_formatter.formats import json, lean  # noqa: F401

# Import optional format modules (silently skip if dependencies missing).
try:
    from wick_formatter.formats import zon  # noqa: F401
except ImportError:
    pass

# Export decoder for round-trip verification.
from wick_formatter.formats.lean.decoder import decode  # noqa: F401

# Export version.
from wick_formatter._version import __version__  # noqa: F401
