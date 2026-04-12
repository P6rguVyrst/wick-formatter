# v0.1.0 Release Readiness Design

Date: 2026-04-12

## Summary

Before v0.1.0 release, address four blockers:
1. Single-source version management
2. Datetime deprecation warnings
3. Makefile for MCP client setup
4. README with Python API examples

## 1. Version Management

**Problem:** Version hardcoded in 5 files (pyproject.toml, cli.py, mcp.py, lean/format.py, json/format.py).

**Solution:** Single source of truth in `pyproject.toml`. All code reads via `importlib.metadata`.

Create `src/wick_formatter/_version.py`:
```python
from importlib.metadata import version, PackageNotFoundError

try:
    __version__ = version("wick-formatter")
except PackageNotFoundError:
    __version__ = "0.0.0+unknown"  # Not installed
```

Update all files to import from `_version.py`:
```python
from wick_formatter._version import __version__
```

**Note:** The Format dataclass `version` field is the format spec version, not the package version. Keep as literal string — format version may diverge from package version later.

## 2. Datetime Deprecation Fix

**Problem:** `tests/benchmarks/test_accuracy.py` uses deprecated `datetime.utcnow()`.

**Solution:** Replace with timezone-aware UTC:
```python
# Before
stamp = dt.datetime.utcnow().strftime("%Y-%m-%d-%H%M%S")
"timestamp": dt.datetime.utcnow().isoformat() + "Z",

# After
stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d-%H%M%S")
"timestamp": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
```

## 3. Makefile Client Setup

**Targets:**
- `make client-claude` — Add MCP server to Claude Code config
- `make client-codex` — Add MCP server to Codex config
- `make client-status` — Show which clients are configured
- `make client-clean` — Remove from all clients

**Config locations:**
- Claude Code: `~/.claude/claude_desktop_config.json`
- Codex: `~/.codex/config.json` (verify during implementation)

**MCP server entry:**
```json
{
  "mcpServers": {
    "wick-formatter": {
      "command": "uvx",
      "args": ["wick-formatter-mcp"]
    }
  }
}
```

**Implementation:**
- Shell script at `scripts/client-setup.sh`
- Uses `jq` to merge MCP server entry (or Python fallback)
- Backs up original config before modifying
- Makefile targets call the script

**Requires:** Add MCP entry point to `pyproject.toml`:
```toml
[project.scripts]
wick-formatter = "wick_formatter.cli:main"
wick-formatter-mcp = "wick_formatter.mcp:main"
```

Refactor `mcp.py` to have a `main()` function.

## 4. README Updates

**Add Python API section:**
```markdown
## Python API

from wick_formatter import get, decode

lean = get("lean")
data = [{"name": "Alice", "score": 95}, {"name": "Bob", "score": 87}]
encoded = lean.encode(data)
decoded = decode(encoded)
assert decoded == data
```

**Add MCP setup section:**
```markdown
## MCP Server Setup

For Claude Code or Codex integration:

git clone https://github.com/p6rguvyrst/wick-formatter
cd wick-formatter
make client-claude   # or: make client-codex

Check status: make client-status
Remove: make client-clean
```

## Out of Scope

- CLI subcommand for client setup (deferred — Makefile is sufficient)
- Anthropic API benchmark support (deferred)
- CI/CD benchmark gates (ROADMAP item)

## Success Criteria

1. `python -c "from wick_formatter import __version__; print(__version__)"` prints version from pyproject.toml
2. No deprecation warnings on Python 3.12+
3. `make client-claude` successfully adds MCP server to Claude Code config
4. README has working Python API examples
5. All existing tests pass
