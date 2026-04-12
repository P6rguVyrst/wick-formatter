"""Integration tests for the stdio MCP server.

We test the tool handlers directly (not through the stdio
transport) so the test is deterministic and fast.
"""

import asyncio
import json

from wick_formatter.mcp import _call_tool, _list_tools


def _run(coro):
    return asyncio.run(coro)


def test_list_tools_returns_exactly_two():
    tools = _run(_list_tools())
    assert [t.name for t in tools] == ["wf_encode", "wf_decode"]


def test_wf_encode_lean():
    result = _run(
        _call_tool(
            "wf_encode",
            {"value": {"a": 1, "b": 2}, "format": "lean"},
        )
    )
    assert len(result) == 1
    assert result[0].text == "a: 1\nb: 2"


def test_wf_encode_default_format_is_lean():
    result = _run(_call_tool("wf_encode", {"value": {"a": 1}}))
    assert result[0].text == "a: 1"


def test_wf_encode_json_format():
    result = _run(
        _call_tool(
            "wf_encode",
            {"value": {"a": 1}, "format": "json"},
        )
    )
    assert json.loads(result[0].text) == {"a": 1}


def test_wf_decode_lean():
    result = _run(
        _call_tool("wf_decode", {"text": "a: 1\nb: 2"})
    )
    assert json.loads(result[0].text) == {"a": 1, "b": 2}


def test_unknown_format_reports_error():
    result = _run(
        _call_tool("wf_encode", {"value": {}, "format": "nope"})
    )
    assert result[0].text.startswith("wick-formatter:")
    assert "unknown format" in result[0].text


def test_decode_error_reported():
    result = _run(
        _call_tool("wf_decode", {"text": "[1]:a\n"})
    )
    # Row count mismatch: header says 1 row, body has 0 rows.
    assert result[0].text.startswith("wick-formatter:")


def test_unknown_tool_reports_error():
    result = _run(
        _call_tool("wf_frobnicate", {})
    )
    assert result[0].text.startswith("wick-formatter:")
    assert "unknown tool" in result[0].text
