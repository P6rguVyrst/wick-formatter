"""wick-formatter stdio MCP server.

Exposes exactly two tools, `wf_encode` and `wf_decode`, via the
standard `mcp` stdio server runtime. The server's `instructions`
field is explicitly empty -- wick-formatter does not steer host
agents.
"""

from __future__ import annotations

import asyncio
import json
import pathlib
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
import mcp.types as types

from wick_formatter import get
from wick_formatter.formats.lean.errors import LeanError

_SERVER_NAME = "wick-formatter"
_SERVER_VERSION = "0.1.0"

_SCHEMAS_DIR = pathlib.Path(__file__).parent / "_schemas"


def _load_schema(name: str) -> dict[str, Any]:
    with open(_SCHEMAS_DIR / f"{name}.json") as f:
        return json.load(f)


server = Server(
    name=_SERVER_NAME,
    version=_SERVER_VERSION,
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


@server.call_tool()
async def _call_tool(
    name: str, arguments: dict[str, Any] | None
) -> types.CallToolResult:
    if arguments is None:
        arguments = {}

    fmt_name = arguments.get("format", "lean")
    try:
        fmt = get(fmt_name)
    except ValueError as exc:
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=f"wick-formatter: {exc}")],
            isError=True,
        )

    try:
        if name == "wf_encode":
            value = arguments["value"]
            encoded = fmt.encode(value)
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=encoded)],
                isError=False,
            )
        if name == "wf_decode":
            text = arguments["text"]
            decoded = fmt.decode(text)
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=json.dumps(decoded))],
                isError=False,
            )
        return types.CallToolResult(
            content=[
                types.TextContent(
                    type="text", text=f"wick-formatter: unknown tool {name!r}"
                )
            ],
            isError=True,
        )
    except LeanError as exc:
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=f"wick-formatter: {exc}")],
            isError=True,
        )
    except Exception as exc:
        return types.CallToolResult(
            content=[
                types.TextContent(
                    type="text", text=f"wick-formatter: unexpected error: {exc}"
                )
            ],
            isError=True,
        )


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
