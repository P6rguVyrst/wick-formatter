"""Format registry for wick-formatter.

Holds plain frozen dataclasses. No ABC, no dynamic loading.
"""

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class Format:
    name: str
    version: str
    description: str
    encode: Callable[[Any], str]
    decode: Callable[[str], Any]


_REGISTRY: dict[str, Format] = {}


def register(fmt: Format) -> None:
    if fmt.name in _REGISTRY:
        raise ValueError(f"format {fmt.name!r} already registered")
    _REGISTRY[fmt.name] = fmt


def get(name: str) -> Format:
    try:
        return _REGISTRY[name]
    except KeyError:
        raise ValueError(f"unknown format: {name!r}") from None


def list_formats() -> list[Format]:
    return sorted(_REGISTRY.values(), key=lambda f: f.name)
