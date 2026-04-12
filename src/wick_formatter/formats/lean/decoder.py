"""LEAN decoder.

Grows across Tasks 11-15:
- Task 11: parse_scalar (this task).
- Task 12: parse_tabular / parse_semi_tabular.
- Task 13: parse_dot_flatten.
- Task 14: parse_block.
- Task 15: top-level decode() dispatch.
"""

import json
import re
from typing import Any

from wick_formatter.formats.lean.errors import LeanDecodeError

_INT_LITERAL_RE = re.compile(r"^-?(0x[0-9A-Fa-f]+|0o[0-7]+|\d+)$")
_FLOAT_LITERAL_RE = re.compile(r"^-?\d+\.\d+([eE][+-]?\d+)?$")
_FLOAT_EXP_RE = re.compile(r"^-?\d+([eE][+-]?\d+)$")
_BARE_STRING_RE = re.compile(r"^[A-Za-z0-9_\-]+$")
_RESERVED = {"T": True, "F": False, "_": None}


def parse_scalar(token: str, line: int = 1, column: int = 1) -> Any:
    """Parse a single scalar token (no embedded tabs or newlines).

    Empty-container literals {} and [] are also recognised here.
    """
    if token == "":
        raise LeanDecodeError("empty token", line, column)

    if token in _RESERVED:
        return _RESERVED[token]

    if token == "{}":
        return {}
    if token == "[]":
        return []

    if token.startswith('"'):
        if not token.endswith('"') or len(token) < 2:
            raise LeanDecodeError(
                "unterminated quoted string",
                line,
                column,
            )
        try:
            return json.loads(token)
        except json.JSONDecodeError as exc:
            raise LeanDecodeError(
                f"invalid quoted string: {exc.msg}",
                line,
                column,
            ) from None

    if token.startswith("+"):
        raise LeanDecodeError(
            "leading '+' is not accepted in integer literals",
            line,
            column,
        )

    if _INT_LITERAL_RE.match(token):
        if token.startswith("-0x") or token.startswith("0x"):
            return int(token, 16)
        if token.startswith("-0o") or token.startswith("0o"):
            return int(token, 8)
        return int(token)

    if _FLOAT_LITERAL_RE.match(token) or _FLOAT_EXP_RE.match(token):
        return float(token)

    if _BARE_STRING_RE.match(token):
        return token

    raise LeanDecodeError(
        f"invalid scalar token {token!r}",
        line,
        column,
    )


def decode(text: str) -> Any:
    """Placeholder top-level decode. Replaced in Task 15."""
    raise NotImplementedError(
        "LEAN decoder not yet complete - see Task 15"
    )
