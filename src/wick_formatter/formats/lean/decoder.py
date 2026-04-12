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


_HEADER_RE = re.compile(r"^\[(\d+)\]:(.*)$")


def parse_header_and_body(text: str) -> tuple[int, list[str], list[str]]:
    """Split a tabular/semi-tabular document into (N, keys, body_lines).

    Raises LeanDecodeError on malformed headers.
    """
    lines = text.split("\n")
    if not lines:
        raise LeanDecodeError("empty document", line=1, column=1)
    m = _HEADER_RE.match(lines[0])
    if not m:
        raise LeanDecodeError(
            f"malformed header: {lines[0]!r}", line=1, column=1
        )
    try:
        n = int(m.group(1))
    except ValueError:
        raise LeanDecodeError(
            "header row count is not an integer",
            line=1,
            column=1,
        ) from None
    keys = m.group(2).split("\t")
    if keys == [""]:
        raise LeanDecodeError(
            "header has no columns", line=1, column=1
        )
    body = lines[1:]
    return n, keys, body


def parse_tabular(text: str) -> list[dict]:
    n, keys, body_lines = parse_header_and_body(text)
    if len(body_lines) != n:
        raise LeanDecodeError(
            f"row count mismatch: header says {n}, got {len(body_lines)}",
            line=1,
            column=1,
        )
    rows = []
    for idx, line in enumerate(body_lines, start=2):
        cells = line.split("\t")
        if len(cells) != len(keys):
            raise LeanDecodeError(
                f"column count mismatch on row {idx - 1}: "
                f"header has {len(keys)}, row has {len(cells)}",
                line=idx,
                column=1,
            )
        row = {
            k: parse_scalar(c, line=idx, column=1)
            for k, c in zip(keys, cells)
        }
        rows.append(row)
    return rows


def parse_semi_tabular(text: str) -> list[dict]:
    n, keys, body_lines = parse_header_and_body(text)
    if len(body_lines) != n:
        raise LeanDecodeError(
            f"row count mismatch: header says {n}, got {len(body_lines)}",
            line=1,
            column=1,
        )
    rows: list[dict] = []
    for idx, line in enumerate(body_lines, start=2):
        cells = line.split("\t")
        if len(cells) < len(keys):
            raise LeanDecodeError(
                f"too few cells on row {idx - 1}",
                line=idx,
                column=1,
            )
        common_cells = cells[: len(keys)]
        row: dict = {
            k: parse_scalar(c, line=idx, column=1)
            for k, c in zip(keys, common_cells)
        }
        remainder = cells[len(keys):]
        if remainder:
            if remainder[0] != "~":
                raise LeanDecodeError(
                    f"expected '~' marker on row {idx - 1}, "
                    f"got {remainder[0]!r}",
                    line=idx,
                    column=1,
                )
            for extra in remainder[1:]:
                if "=" not in extra:
                    raise LeanDecodeError(
                        f"malformed extra {extra!r} on row {idx - 1}",
                        line=idx,
                        column=1,
                    )
                k, _, v = extra.partition("=")
                row[k] = parse_scalar(v, line=idx, column=1)
        rows.append(row)
    return rows


def _set_dotted_path(root: dict, path: list[str], value: Any) -> None:
    """Set `value` at `path` in `root`, creating dicts/lists as needed."""
    cur: Any = root
    for i, seg in enumerate(path):
        is_last = i == len(path) - 1
        next_seg = path[i + 1] if not is_last else None
        next_is_index = next_seg is not None and next_seg.isdigit()

        if seg.isdigit():
            idx = int(seg)
            if not isinstance(cur, list):
                raise LeanDecodeError(
                    f"expected list at segment {seg!r}",
                    line=1,
                    column=1,
                )
            while len(cur) <= idx:
                cur.append(None)
            if is_last:
                cur[idx] = value
            else:
                if cur[idx] is None:
                    cur[idx] = [] if next_is_index else {}
                cur = cur[idx]
        else:
            if not isinstance(cur, dict):
                raise LeanDecodeError(
                    f"expected dict at segment {seg!r}",
                    line=1,
                    column=1,
                )
            if is_last:
                cur[seg] = value
            else:
                if seg not in cur:
                    cur[seg] = [] if next_is_index else {}
                cur = cur[seg]


def parse_dot_flatten(text: str) -> dict:
    """Parse a LEAN dot-flatten body into a nested dict."""
    root: dict = {}
    for idx, line in enumerate(text.split("\n"), start=1):
        if not line:
            continue
        key_part, sep, val_part = line.partition(": ")
        if not sep:
            raise LeanDecodeError(
                f"dot-flatten line missing ': ' separator: {line!r}",
                line=idx,
                column=1,
            )
        value = parse_scalar(val_part, line=idx, column=len(key_part) + 3)
        segments = key_part.split(".")
        _set_dotted_path(root, segments, value)
    return root


def decode(text: str) -> Any:
    """Placeholder top-level decode. Replaced in Task 15."""
    raise NotImplementedError(
        "LEAN decoder not yet complete - see Task 15"
    )
