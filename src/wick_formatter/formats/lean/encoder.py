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
