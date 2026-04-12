"""JSON format — a thin wrapper around stdlib json for benchmarking."""

import json
from typing import Any

from wick_formatter.registry import Format, register


def _encode(value: Any) -> str:
    return json.dumps(value)


def _decode(text: str) -> Any:
    return json.loads(text)


FORMAT = Format(
    name="json",
    version="0.1.0",
    description="Standard JSON via the Python stdlib. Baseline for benchmarking.",
    encode=_encode,
    decode=_decode,
)

register(FORMAT)
