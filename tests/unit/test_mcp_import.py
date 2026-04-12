"""Test that the MCP server module imports correctly."""


def test_mcp_module_imports():
    """Verify the MCP server module can be imported."""
    from wick_formatter.mcp import server

    assert server.name == "wick-formatter"


def test_mcp_server_has_version():
    """Verify the server has the correct version."""
    from wick_formatter._version import __version__
    from wick_formatter.mcp import server

    assert server.version == __version__


def test_mcp_server_has_empty_instructions():
    """Verify the server has empty instructions (policy decision)."""
    from wick_formatter.mcp import server

    assert server.instructions == ""
