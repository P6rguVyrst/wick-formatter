"""LEAN format registration."""

from wick_formatter.registry import Format, register
from wick_formatter.formats.lean.encoder import encode

# Decoder is imported lazily; see Task 11 onwards.
from wick_formatter.formats.lean.decoder import decode  # noqa: E501

FORMAT = Format(
    name="lean",
    version="0.1.0",
    description="LLM-Efficient Adaptive Notation: tabular / semi-tabular / dot-flatten / block.",
    encode=encode,
    decode=decode,
)

register(FORMAT)
