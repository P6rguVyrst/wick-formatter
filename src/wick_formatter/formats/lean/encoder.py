"""LEAN encoder.

This module will grow across tasks 5–10:
- Task 5: scalar encoding (this file).
- Task 6: dot-flatten strategy.
- Task 7: block strategy.
- Task 8: tabular strategy.
- Task 9: semi-tabular strategy.
- Task 10: hybrid picker and top-level encode().
"""

import json
import math
import re
from typing import Any

from wick_formatter.formats.lean.errors import LeanEncodeError

# Bare-string character class: ASCII letters, digits, underscore,
# hyphen. One or more characters.
_BARE_STRING_RE = re.compile(r"^[A-Za-z0-9_\-]+$")

# Reserved single-character scalar tokens.
_RESERVED = {"T", "F", "_"}

# Integer literal pattern (accepts decimal, hex, octal, with
# optional leading minus).
_INT_LITERAL_RE = re.compile(r"^-?(0x[0-9A-Fa-f]+|0o[0-7]+|\d+)$")

# Float literal pattern (decimal point required).
_FLOAT_LITERAL_RE = re.compile(r"^-?\d+\.\d+([eE][+-]?\d+)?$")

# Scientific notation without decimal (e.g., "1e10", "0e0").
_FLOAT_EXP_RE = re.compile(r"^-?\d+[eE][+-]?\d+$")


def _is_tabular_cell(value: Any) -> bool:
    """True if value can be encoded as a single tabular cell.

    Tabular cells must be scalars or empty containers. Non-empty
    dicts/lists require block encoding.
    """
    if isinstance(value, (dict, list)):
        return len(value) == 0
    return isinstance(value, (bool, int, float, str, type(None)))


def _is_bare_string_candidate(s: str) -> bool:
    if not s:
        return False
    if not _BARE_STRING_RE.match(s):
        return False
    if s in _RESERVED:
        return False
    if _INT_LITERAL_RE.match(s):
        return False
    if _FLOAT_LITERAL_RE.match(s):
        return False
    if _FLOAT_EXP_RE.match(s):
        return False
    return True


def _encode_quoted_string(s: str) -> str:
    # Use stdlib json for the escape rules. json.dumps wraps in
    # double quotes and handles \", \\, \n, \t, \r, \uXXXX, etc.
    return json.dumps(s, ensure_ascii=False)


def encode_scalar(value: Any, path: tuple = ()) -> str:
    """Encode a single scalar value to its LEAN text form.

    Containers ({}, []) are encoded as empty-container literals
    here. Non-empty containers are NOT handled by this function —
    they belong to the strategy encoders added in later tasks.

    Args:
        value: one of bool, NoneType, int, float, str, empty dict,
               or empty list.
        path: the (dict-keys, list-indices) path within the input
              value for error reporting.

    Returns:
        The encoded LEAN text form.

    Raises:
        LeanEncodeError: on unsupported types, NaN, or Infinity.
    """

    # bool must be checked before int because True / False are
    # also ints in Python (bool is a subclass).
    if value is True:
        return "T"
    if value is False:
        return "F"
    if value is None:
        return "_"

    if isinstance(value, int):
        return str(value)

    if isinstance(value, float):
        if math.isnan(value):
            raise LeanEncodeError(
                "cannot encode NaN as a LEAN float", path=path
            )
        if math.isinf(value):
            raise LeanEncodeError(
                "cannot encode Infinity as a LEAN float", path=path
            )
        return repr(value)

    if isinstance(value, str):
        if _is_bare_string_candidate(value):
            return value
        return _encode_quoted_string(value)

    if isinstance(value, dict):
        if len(value) == 0:
            return "{}"
        # Non-empty dicts are handled by the strategy encoders.
        raise LeanEncodeError(
            "encode_scalar called with a non-empty dict; "
            "use the top-level encoder",
            path=path,
        )

    if isinstance(value, list):
        if len(value) == 0:
            return "[]"
        raise LeanEncodeError(
            "encode_scalar called with a non-empty list; "
            "use the top-level encoder",
            path=path,
        )

    raise LeanEncodeError(
        f"unsupported type {type(value).__name__}", path=path
    )


_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_\-]*$")


def _validate_key(key: Any, path: tuple) -> str:
    if not isinstance(key, str):
        raise LeanEncodeError(
            f"dict key must be str, got {type(key).__name__}",
            path=path,
        )
    if not _KEY_RE.match(key):
        raise LeanEncodeError(
            f"invalid key {key!r}: must match [A-Za-z_][A-Za-z0-9_-]*",
            path=path,
        )
    return key


def _dot_flatten_walk(
    value: Any,
    prefix: tuple[str, ...],
    path: tuple,
) -> list[tuple[str, str]]:
    """Walk a value, yielding (dotted_path, encoded_scalar) pairs.

    Non-empty lists and dicts recurse; scalars terminate. Empty
    containers are encoded via encode_scalar as {} / [] literals.
    """
    if isinstance(value, dict) and len(value) > 0:
        results: list[tuple[str, str]] = []
        for k, v in value.items():
            validated = _validate_key(k, path + (k,))
            results.extend(
                _dot_flatten_walk(v, prefix + (validated,), path + (k,))
            )
        return results

    if isinstance(value, list) and len(value) > 0:
        results = []
        for i, item in enumerate(value):
            results.extend(
                _dot_flatten_walk(item, prefix + (str(i),), path + (i,))
            )
        return results

    # scalar or empty container
    return [(".".join(prefix), encode_scalar(value, path))]


def encode_dot_flatten(value: Any, path: tuple = ()) -> str:
    """Encode a dict as LEAN dot-flatten form.

    Empty dict returns an empty string. The caller is responsible
    for not passing a non-dict top-level value here.
    """
    if not isinstance(value, dict):
        raise LeanEncodeError(
            "encode_dot_flatten expects a dict at the top level",
            path=path,
        )
    if len(value) == 0:
        return ""
    pairs = _dot_flatten_walk(value, (), path)
    return "\n".join(f"{p}: {v}" for p, v in pairs)


def is_tabular_shape(value: Any) -> bool:
    """True iff value is a non-empty list of dicts with identical
    key orders, at least one key, and all values are scalars."""
    if not isinstance(value, list) or len(value) == 0:
        return False
    if not all(isinstance(item, dict) for item in value):
        return False
    first_keys = list(value[0].keys())
    if len(first_keys) == 0:
        return False  # Empty dicts can't use tabular (no columns)
    if not all(list(item.keys()) == first_keys for item in value):
        return False
    # All values must be tabular-cell-compatible (scalars or empty containers)
    for item in value:
        if not all(_is_tabular_cell(v) for v in item.values()):
            return False
    return True


def encode_tabular(rows: list, path: tuple = ()) -> str:
    """Encode a uniform list of dicts as LEAN tabular form.

    Caller MUST have verified is_tabular_shape(rows). This function
    does not re-check.
    """
    keys = list(rows[0].keys())
    for k in keys:
        _validate_key(k, path + (k,))

    header_cells = [f"[{len(rows)}]:{keys[0]}"] + keys[1:]
    header = "\t".join(header_cells)

    body_lines: list[str] = []
    for i, row in enumerate(rows):
        cells = [
            encode_scalar(row[k], path + (i, k)) for k in keys
        ]
        body_lines.append("\t".join(cells))

    return header + "\n" + "\n".join(body_lines)


def _indent(text: str, level: int) -> str:
    if not text:
        return text
    tab = "\t" * level
    return "\n".join(tab + line for line in text.split("\n"))


def _needs_dict_separators(items: list) -> bool:
    """Check if a list of items needs blank line separators between dicts.

    The decoder uses key repetition to detect dict boundaries: when it sees
    a key that's already in the current dict, it knows a new dict starts.
    This only works if the second dict's FIRST key was already in the first
    dict. If it wasn't, the decoder would merge them.

    Returns True if any adjacent dict pair would merge without a separator.
    """
    dicts = [item for item in items if isinstance(item, dict) and len(item) > 0]
    if len(dicts) < 2:
        return False
    for i in range(len(dicts) - 1):
        keys_a = set(dicts[i].keys())
        # Get the first key of the next dict (insertion order)
        first_key_b = next(iter(dicts[i + 1].keys()))
        # If the next dict's first key isn't in the current dict,
        # the decoder would merge them - we need a separator.
        if first_key_b not in keys_a:
            return True
    return False


def encode_block(value: Any, path: tuple = ()) -> str:
    """Encode any value in block strategy.

    Scalars and empty containers delegate to encode_scalar.
    Non-empty dicts emit one line per key; nested containers start
    on the next line, indented one level deeper.
    Non-empty lists emit a [N]: header line, then each item on a
    new indented line.
    """
    if not isinstance(value, (dict, list)):
        return encode_scalar(value, path)

    if isinstance(value, dict):
        if len(value) == 0:
            return "{}"
        lines: list[str] = []
        # If any value is a non-empty container, use block format for
        # ALL keys. This ensures consistent encoding that the decoder
        # can parse unambiguously.
        has_nested = any(
            isinstance(v, (dict, list)) and len(v) > 0
            for v in value.values()
        )
        for k, v in value.items():
            validated = _validate_key(k, path + (k,))
            if has_nested:
                # Use block format: key on one line, value indented
                sub = encode_block(v, path + (k,))
                lines.append(f"{validated}:")
                lines.append(_indent(sub, 1))
            else:
                # Use inline format: key: value
                lines.append(f"{validated}: {encode_scalar(v, path + (k,))}")
        return "\n".join(lines)

    # list
    if len(value) == 0:
        return "[]"
    lines = [f"[{len(value)}]:"]
    # Determine if blank line separators are needed between dict items.
    # Separators are needed when adjacent dicts have disjoint key sets,
    # since the decoder can't use key repetition to detect boundaries.
    needs_separator = _needs_dict_separators(value)
    for i, item in enumerate(value):
        if isinstance(item, (dict, list)) and len(item) > 0:
            sub = encode_block(item, path + (i,))
            # Add blank line separator before dict items (except first)
            if needs_separator and i > 0 and isinstance(item, dict):
                lines.append("")
            lines.append(_indent(sub, 1))
        else:
            lines.append("\t" + encode_scalar(item, path + (i,)))
    return "\n".join(lines)


def _common_key_set(rows: list) -> set:
    if not rows:
        return set()
    common = set(rows[0].keys())
    for row in rows[1:]:
        common &= set(row.keys())
    return common


def is_semi_tabular_shape(value: Any) -> bool:
    """True iff value is a list of dicts where:
    - every element is a dict,
    - the common key set is non-empty,
    - at least one element has extras,
    - all values (common and extras) are scalar (not dict / list).
    """
    if not isinstance(value, list) or len(value) == 0:
        return False
    if not all(isinstance(item, dict) for item in value):
        return False
    common = _common_key_set(value)
    if not common:
        return False
    # Must have at least one row with extras, otherwise tabular.
    has_extras = any(set(item.keys()) - common for item in value)
    if not has_extras:
        return False
    # All values (both common columns and extras) must be scalars
    for item in value:
        if not all(_is_tabular_cell(v) for v in item.values()):
            return False
    return True


def encode_semi_tabular(rows: list, path: tuple = ()) -> str:
    """Encode a partial-overlap list of dicts.

    Caller MUST have verified is_semi_tabular_shape(rows). Column
    order follows the first element's insertion order restricted
    to the common keys.
    """
    common = _common_key_set(rows)
    # Column order = first element's key order intersected with common.
    col_order = [k for k in rows[0].keys() if k in common]
    for k in col_order:
        _validate_key(k, path + (k,))

    header_cells = [f"[{len(rows)}]:{col_order[0]}"] + col_order[1:]
    header = "\t".join(header_cells)

    body_lines: list[str] = []
    for i, row in enumerate(rows):
        common_cells = [
            encode_scalar(row[k], path + (i, k)) for k in col_order
        ]
        extras_keys = [k for k in row.keys() if k not in common]
        if not extras_keys:
            body_lines.append("\t".join(common_cells))
            continue
        extras_parts = []
        for k in extras_keys:
            _validate_key(k, path + (i, k))
            val = encode_scalar(row[k], path + (i, k))
            extras_parts.append(f"{k}={val}")
        body_lines.append(
            "\t".join(common_cells) + "\t~\t" + "\t".join(extras_parts)
        )

    return header + "\n" + "\n".join(body_lines)


def encode(value: Any) -> str:
    """Top-level LEAN encoder. Selects a strategy per the hybrid
    picker defined in SPEC.md §2.6.
    """
    return _encode(value, path=())


def _encode(value: Any, path: tuple) -> str:
    # Scalars and empty containers.
    if not isinstance(value, (dict, list)) or (
        isinstance(value, (dict, list)) and len(value) == 0
    ):
        return encode_scalar(value, path)

    # Non-empty dict: dot-flatten vs block, pick shorter (tie →
    # dot-flatten).
    if isinstance(value, dict):
        try:
            dot = encode_dot_flatten(value, path)
        except LeanEncodeError:
            # A key that dot-flatten rejects but block might accept
            # would be unusual; we rethrow to preserve error
            # visibility.
            raise
        block = encode_block(value, path)
        return dot if len(dot) <= len(block) else block

    # Non-empty list.
    if is_tabular_shape(value):
        return encode_tabular(value, path)
    if is_semi_tabular_shape(value):
        return encode_semi_tabular(value, path)
    return encode_block(value, path)
