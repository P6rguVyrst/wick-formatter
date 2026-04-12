"""ZON format integration (optional).

Requires: pip install wick-formatter[zon]

ZON (Zero Overhead Notation) is a token-efficient format optimized for
tabular data. This module provides a thin wrapper that registers ZON
as a wick-formatter format.
"""

try:
    import zon as _zon
except ImportError:
    # zon-format not installed, skip registration
    FORMAT = None
else:
    from wick_formatter.registry import Format, register

    FORMAT = Format(
        name="zon",
        version=_zon.__version__,
        description="ZON format: token-efficient tabular encoding with dictionary/delta compression.",
        encode=_zon.encode,
        decode=_zon.decode,
    )

    register(FORMAT)
