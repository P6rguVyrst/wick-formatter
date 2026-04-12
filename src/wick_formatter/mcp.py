"""wick-formatter stdio MCP server.

Exposes exactly two tools, `wf_encode` and `wf_decode`, via the
standard `mcp` stdio server runtime. The server's `instructions`
field is explicitly empty -- wick-formatter does not steer host
agents.

Resource limits can be configured via environment variables:
- WICK_MAX_INPUT_BYTES: Maximum input size in bytes (default: 1GB)
- WICK_MAX_RECURSION_DEPTH: Maximum nesting depth (default: 100)
- WICK_MAX_COLLECTION_SIZE: Maximum list/table size (default: 10M)

Set to "0" or empty string to disable a limit (not recommended).
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
import mcp.types as types

from wick_formatter import get
from wick_formatter.formats.lean.errors import LeanError, LeanResourceLimitError
from wick_formatter.formats.lean.decoder import DecodeLimits, DEFAULT_LIMITS
from wick_formatter._version import __version__


def _parse_limit_env(name: str, default: int | None) -> int | None:
    """Parse an integer limit from environment, or None to disable."""
    val = os.environ.get(name, "").strip()
    if not val:
        return default
    if val == "0":
        return None
    return int(val)


def _load_limits() -> DecodeLimits:
    """Load decode limits from environment variables, falling back to DEFAULT_LIMITS."""
    return DecodeLimits(
        max_input_bytes=_parse_limit_env(
            "WICK_MAX_INPUT_BYTES", DEFAULT_LIMITS.max_input_bytes
        ),
        max_recursion_depth=_parse_limit_env(
            "WICK_MAX_RECURSION_DEPTH", DEFAULT_LIMITS.max_recursion_depth
        ),
        max_collection_size=_parse_limit_env(
            "WICK_MAX_COLLECTION_SIZE", DEFAULT_LIMITS.max_collection_size
        ),
    )


_LIMITS = _load_limits()

_SERVER_NAME = "wick-formatter"

_SCHEMAS_DIR = pathlib.Path(__file__).parent / "_schemas"


def _load_schema(name: str) -> dict[str, Any]:
    with open(_SCHEMAS_DIR / f"{name}.json") as f:
        return json.load(f)


server = Server(
    name=_SERVER_NAME,
    version=__version__,
    instructions="",
)


@server.list_tools()
async def _list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="wf_encode",
            description=(
                "Encode a JSON-serializable value into the named "
                "wick-formatter format. Returns the encoded string."
            ),
            inputSchema=_load_schema("wf_encode"),
        ),
        types.Tool(
            name="wf_decode",
            description=(
                "Decode a wick-formatter-encoded string back into "
                "the original JSON-serializable value."
            ),
            inputSchema=_load_schema("wf_decode"),
        ),
    ]


def _err(msg: str) -> list[types.TextContent]:
    return [types.TextContent(type="text", text=msg)]


def _ok(text: str) -> list[types.TextContent]:
    return [types.TextContent(type="text", text=text)]


@server.call_tool()
async def _call_tool(
    name: str, arguments: dict[str, Any] | None
) -> list[types.TextContent]:
    if arguments is None:
        arguments = {}

    fmt_name = arguments.get("format", "lean")
    try:
        fmt = get(fmt_name)
    except ValueError as exc:
        return _err(f"wick-formatter: unknown format {fmt_name!r}: {exc}")

    try:
        if name == "wf_encode":
            value = arguments["value"]
            encoded = fmt.encode(value)
            return _ok(encoded)
        if name == "wf_decode":
            text = arguments["text"]
            # Use configured limits for LEAN format
            if fmt_name == "lean":
                from wick_formatter.formats.lean.decoder import decode as lean_decode
                decoded = lean_decode(text, limits=_LIMITS)
            else:
                decoded = fmt.decode(text)
            return _ok(json.dumps(decoded))
        return _err(f"wick-formatter: unknown tool {name!r}")
    except LeanResourceLimitError as exc:
        return _err(f"wick-formatter: resource limit exceeded: {exc}")
    except LeanError as exc:
        return _err(f"wick-formatter: {exc}")
    except Exception as exc:
        return _err(f"wick-formatter: unexpected error: {exc}")


async def _run() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
