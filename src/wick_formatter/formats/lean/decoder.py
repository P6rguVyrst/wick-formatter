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
from dataclasses import dataclass
from typing import Any

from wick_formatter.formats.lean.errors import LeanDecodeError, LeanResourceLimitError


@dataclass(frozen=True)
class DecodeLimits:
    """Resource limits for LEAN decoding to prevent DoS.

    All limits can be set to None to disable the check.
    """

    max_input_bytes: int | None = 1024 * 1024 * 1024  # 1 GB
    max_recursion_depth: int | None = 100
    max_collection_size: int | None = 10_000_000


DEFAULT_LIMITS = DecodeLimits()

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


def parse_tabular(
    text: str, limits: DecodeLimits | None = None
) -> list[dict]:
    if limits is None:
        limits = DEFAULT_LIMITS
    n, keys, body_lines = parse_header_and_body(text)
    if limits.max_collection_size is not None and n > limits.max_collection_size:
        raise LeanResourceLimitError(
            f"row count {n} exceeds limit of {limits.max_collection_size}"
        )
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


def parse_semi_tabular(
    text: str, limits: DecodeLimits | None = None
) -> list[dict]:
    if limits is None:
        limits = DEFAULT_LIMITS
    n, keys, body_lines = parse_header_and_body(text)
    if limits.max_collection_size is not None and n > limits.max_collection_size:
        raise LeanResourceLimitError(
            f"row count {n} exceeds limit of {limits.max_collection_size}"
        )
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


_BLOCK_LIST_HEADER_RE = re.compile(r"^\[(\d+)\]:$")


def _indent_level(line: str) -> int:
    level = 0
    for ch in line:
        if ch == "\t":
            level += 1
        else:
            break
    return level


def parse_block(text: str, limits: DecodeLimits | None = None) -> Any:
    """Parse a LEAN block-encoded document into the original value.

    Uses a recursive indent-aware parser.
    """
    if limits is None:
        limits = DEFAULT_LIMITS
    lines = text.split("\n")
    # Strip trailing blank lines but not inner blanks.
    while lines and lines[-1] == "":
        lines.pop()
    if not lines:
        raise LeanDecodeError("empty block", line=1, column=1)
    parsed, consumed = _parse_block_value(lines, 0, base_indent=0, limits=limits, depth=0)
    if consumed != len(lines):
        raise LeanDecodeError(
            f"trailing lines after block parse: {lines[consumed]!r}",
            line=consumed + 1,
            column=1,
        )
    return parsed


def _parse_single_dict_item(
    lines: list[str],
    start: int,
    base_indent: int,
    limits: DecodeLimits,
    depth: int,
) -> tuple[dict, int]:
    """Parse exactly one dict from a list item context.

    Unlike _parse_block_value's dict mode, this stops after parsing
    one complete dict - it doesn't continue to the next list item.
    """
    result: dict = {}
    i = start
    while i < len(lines):
        line = lines[i]
        level = _indent_level(line)
        # Stop if we're back to the list's indent level or less
        if level < base_indent:
            break
        # Skip blank lines but treat them as potential item separators
        if line.strip() == "":
            break
        # Only process lines at exactly our indent level
        if level > base_indent:
            # This shouldn't happen if called correctly
            raise LeanDecodeError(
                f"unexpected indent at line {i + 1}",
                line=i + 1,
                column=1,
            )
        content = line[base_indent:]
        if ":" not in content:
            # Not a dict entry - we've reached the end of this dict
            break
        # A list header at our indent level means we've reached the next
        # list item, not a dict key.
        if _BLOCK_LIST_HEADER_RE.match(content):
            break
        if content.endswith(":"):
            key = content[:-1]
            # Key repetition means new dict item in the list
            if key in result:
                break
            value, i = _parse_block_value(
                lines, i + 1, base_indent + 1, limits=limits, depth=depth + 1
            )
            result[key] = value
            continue
        key, _, val_part = content.partition(": ")
        # Key repetition means new dict item in the list
        if key in result:
            break
        result[key] = parse_scalar(
            val_part, line=i + 1, column=level + len(key) + 3
        )
        i += 1
    return result, i


def _parse_block_value(
    lines: list[str],
    start: int,
    base_indent: int,
    limits: DecodeLimits,
    depth: int,
) -> tuple[Any, int]:
    """Return (parsed_value, next_line_index).

    Heuristics:
    - If the first line at base_indent starts with "[N]:" alone,
      this is a list.
    - Otherwise it is a dict (lines of form "key: value" or
      "key:" with nested content).
    """
    if limits.max_recursion_depth is not None and depth > limits.max_recursion_depth:
        raise LeanResourceLimitError(
            f"recursion depth {depth} exceeds limit of {limits.max_recursion_depth}"
        )

    if start >= len(lines):
        raise LeanDecodeError(
            "unexpected end of block", line=start + 1, column=1
        )
    first = lines[start][base_indent:]

    # Check for scalar value (not a list header, not a dict entry).
    # This handles cases like:
    #   key:
    #       _
    # where the nested value is a single scalar. Also handles empty
    # container literals {} and [], and quoted strings (which may
    # contain colons but are still scalars).
    if (
        first in ("{}", "[]")
        or first.startswith('"')
        or (":" not in first and not first.startswith("["))
    ):
        return parse_scalar(first, line=start + 1, column=base_indent + 1), start + 1

    m = _BLOCK_LIST_HEADER_RE.match(first)
    if m:
        n = int(m.group(1))
        if limits.max_collection_size is not None and n > limits.max_collection_size:
            raise LeanResourceLimitError(
                f"list size {n} exceeds limit of {limits.max_collection_size}"
            )
        items: list[Any] = []
        i = start + 1
        for _ in range(n):
            # Skip blank lines (used as item separators)
            while i < len(lines) and lines[i].strip() == "":
                i += 1
            if i >= len(lines):
                raise LeanDecodeError(
                    "unexpected end of list",
                    line=i + 1,
                    column=1,
                )
            item_line = lines[i]
            level = _indent_level(item_line)
            if level < base_indent + 1:
                raise LeanDecodeError(
                    "list item under-indented",
                    line=i + 1,
                    column=1,
                )
            # Check if the item is itself a block header.
            content = item_line[base_indent + 1:]
            if (
                content.startswith("[")
                and _BLOCK_LIST_HEADER_RE.match(content)
            ):
                value, i = _parse_block_value(
                    lines, i, base_indent + 1, limits=limits, depth=depth + 1
                )
                items.append(value)
                continue
            if content.endswith(":"):
                # List item is a dict whose first key has a nested value.
                # Parse the dict at this indent level, but ONLY this one
                # dict - don't continue to the next list item.
                item_dict, i = _parse_single_dict_item(
                    lines, i, base_indent + 1, limits=limits, depth=depth + 1
                )
                items.append(item_dict)
                continue
            # Check for inline dict entry (key: value).
            # A multi-key dict spans multiple lines, so we consume
            # lines until we see a blank line (item separator), a
            # key we've already seen, or the indent changes.
            # Quoted strings may contain `: ` but are scalars, not dicts.
            if ": " in content and not content.startswith('"'):
                current_dict: dict = {}
                while i < len(lines):
                    # Blank line = end of this dict item
                    if lines[i].strip() == "":
                        break
                    line_content = lines[i][base_indent + 1:]
                    line_level = _indent_level(lines[i])
                    # Stop if indent changes
                    if line_level != base_indent + 1:
                        break
                    # Stop if not a key: value line
                    if ": " not in line_content or line_content.endswith(":"):
                        break
                    key, _, val_part = line_content.partition(": ")
                    # Stop if key repeats (starts new dict in list)
                    if key in current_dict:
                        break
                    current_dict[key] = parse_scalar(
                        val_part, line=i + 1, column=line_level + len(key) + 3
                    )
                    i += 1
                items.append(current_dict)
                continue
            # Scalar item.
            items.append(
                parse_scalar(content, line=i + 1, column=level + 1)
            )
            i += 1
        return items, i

    # Dict parsing.
    result: dict = {}
    i = start
    while i < len(lines):
        line = lines[i]
        level = _indent_level(line)
        if level < base_indent:
            break
        if level > base_indent:
            raise LeanDecodeError(
                f"unexpected indent at line {i + 1}",
                line=i + 1,
                column=1,
            )
        content = line[base_indent:]
        if ":" not in content:
            raise LeanDecodeError(
                f"block dict line missing ':': {content!r}",
                line=i + 1,
                column=1,
            )
        if content.endswith(":"):
            key = content[:-1]
            value, i = _parse_block_value(
                lines, i + 1, base_indent + 1, limits=limits, depth=depth + 1
            )
            result[key] = value
            continue
        key, _, val_part = content.partition(": ")
        result[key] = parse_scalar(
            val_part, line=i + 1, column=len(key) + 3
        )
        i += 1
    return result, i


def decode(text: str, limits: DecodeLimits | None = None) -> Any:
    """Top-level LEAN decoder. Dispatches by shape of the first line.

    Args:
        text: The LEAN-encoded string to decode.
        limits: Resource limits for decoding. Defaults to DEFAULT_LIMITS.
                Pass DecodeLimits(max_input_bytes=None, ...) to disable.

    Raises:
        LeanDecodeError: On parse errors.
        LeanResourceLimitError: When a resource limit is exceeded.
    """
    if limits is None:
        limits = DEFAULT_LIMITS

    if limits.max_input_bytes is not None:
        input_size = len(text.encode("utf-8"))
        if input_size > limits.max_input_bytes:
            raise LeanResourceLimitError(
                f"input size {input_size} bytes exceeds limit "
                f"of {limits.max_input_bytes} bytes"
            )

    if text.endswith("\n"):
        text = text[:-1]
    if text == "":
        raise LeanDecodeError("empty document", line=1, column=1)

    first_line, _, _ = text.partition("\n")

    # Empty-container scalar at the root.
    if text == "{}":
        return {}
    if text == "[]":
        return []

    # Scalar at the root: no newline, not a header, and either:
    # - starts with quote (quoted string, may contain `: ` inside), or
    # - no `: ` separator (unquoted scalar)
    if "\n" not in text and not _HEADER_RE.match(text) and (text.startswith('"') or ": " not in text):
        return parse_scalar(text)

    # Length-prefixed header → tabular, semi-tabular, or block list.
    if _HEADER_RE.match(first_line):
        # Block list header has form "[N]:" with NO column names.
        m = _BLOCK_LIST_HEADER_RE.match(first_line)
        if m:
            return parse_block(text, limits)
        # Tabular vs semi-tabular: semi-tabular has at least one row
        # containing "\t~\t"; tabular never does.
        body_lines = text.split("\n")[1:]
        if any("\t~\t" in row for row in body_lines):
            return parse_semi_tabular(text, limits)
        return parse_tabular(text, limits)

    # Dot-flatten lines look like "a.b.c: value"; block lines look
    # like "key: value" or "key:".
    #
    # Distinguishing rule: if any line in the document contains
    # a tab (indentation or column delimiter), we are in block mode.
    # Otherwise dot-flatten.
    if any("\t" in line for line in text.split("\n")):
        return parse_block(text, limits)
    # Dot-flatten requires at least one '.' in at least one key
    # unless the whole document is a flat one-level dict, in which
    # case dot-flatten and block are identical.
    return parse_dot_flatten(text)
