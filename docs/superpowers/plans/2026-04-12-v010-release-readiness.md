# v0.1.0 Release Readiness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prepare wick-formatter for v0.1.0 release with proper version management, no deprecation warnings, MCP client setup tooling, and user-facing documentation.

**Architecture:** Single-source version via importlib.metadata, shell script for MCP client configuration, Makefile targets wrapping the script.

**Tech Stack:** Python 3.11+, shell (bash), jq (optional), Make

---

## File Structure

| Action | Path | Responsibility |
|--------|------|----------------|
| Create | `src/wick_formatter/_version.py` | Version from importlib.metadata |
| Modify | `src/wick_formatter/__init__.py` | Export `__version__` |
| Modify | `src/wick_formatter/cli.py` | Import version from `_version` |
| Modify | `src/wick_formatter/mcp.py` | Import version from `_version` |
| Modify | `pyproject.toml` | Add `wick-formatter-mcp` entry point |
| Modify | `tests/benchmarks/test_accuracy.py` | Fix datetime deprecation |
| Create | `scripts/client-setup.sh` | MCP client install/uninstall/status |
| Modify | `Makefile` | Add `client-*` targets |
| Modify | `README.md` | Add Python API and MCP setup sections |

---

### Task 1: Create version module

**Files:**
- Create: `src/wick_formatter/_version.py`

- [ ] **Step 1: Create _version.py**

Create `src/wick_formatter/_version.py`:

```python
"""Single-source version from package metadata."""

from importlib.metadata import version, PackageNotFoundError

try:
    __version__ = version("wick-formatter")
except PackageNotFoundError:
    __version__ = "0.0.0+unknown"
```

- [ ] **Step 2: Verify module loads**

Run: `uv run python -c "from wick_formatter._version import __version__; print(__version__)"`

Expected: `0.1.0` (or the version from pyproject.toml)

- [ ] **Step 3: Commit**

```bash
git add src/wick_formatter/_version.py
git commit -m "Add _version.py for single-source version management"
```

---

### Task 2: Update __init__.py to export __version__

**Files:**
- Modify: `src/wick_formatter/__init__.py`

- [ ] **Step 1: Add __version__ export**

Add to `src/wick_formatter/__init__.py` after the existing imports:

```python
from wick_formatter._version import __version__  # noqa: F401
```

- [ ] **Step 2: Verify export works**

Run: `uv run python -c "from wick_formatter import __version__; print(__version__)"`

Expected: `0.1.0`

- [ ] **Step 3: Commit**

```bash
git add src/wick_formatter/__init__.py
git commit -m "Export __version__ from package root"
```

---

### Task 3: Update cli.py to use _version

**Files:**
- Modify: `src/wick_formatter/cli.py`

- [ ] **Step 1: Replace hardcoded version**

In `src/wick_formatter/cli.py`:

Remove line 13:
```python
_VERSION = "0.1.0"
```

Add import after line 10 (after `from wick_formatter.formats.lean.errors import LeanError`):
```python
from wick_formatter._version import __version__
```

Replace line 28:
```python
        version=f"wick-formatter {_VERSION}",
```
With:
```python
        version=f"wick-formatter {__version__}",
```

- [ ] **Step 2: Verify CLI version works**

Run: `uv run wick-formatter --version`

Expected: `wick-formatter 0.1.0`

- [ ] **Step 3: Commit**

```bash
git add src/wick_formatter/cli.py
git commit -m "Use _version in CLI instead of hardcoded string"
```

---

### Task 4: Update mcp.py to use _version

**Files:**
- Modify: `src/wick_formatter/mcp.py`

- [ ] **Step 1: Replace hardcoded version**

In `src/wick_formatter/mcp.py`:

Remove line 24:
```python
_SERVER_VERSION = "0.1.0"
```

Add import after line 21 (after `from wick_formatter.formats.lean.errors import LeanError`):
```python
from wick_formatter._version import __version__
```

Replace line 37 (in Server constructor):
```python
    version=_SERVER_VERSION,
```
With:
```python
    version=__version__,
```

- [ ] **Step 2: Verify MCP server still works**

Run: `uv run pytest tests/integration/test_mcp.py -v`

Expected: All tests pass

- [ ] **Step 3: Commit**

```bash
git add src/wick_formatter/mcp.py
git commit -m "Use _version in MCP server instead of hardcoded string"
```

---

### Task 5: Add wick-formatter-mcp entry point

**Files:**
- Modify: `pyproject.toml`

- [ ] **Step 1: Add entry point**

In `pyproject.toml`, change line 56:
```toml
[project.scripts]
wick-formatter = "wick_formatter.cli:main"
```
To:
```toml
[project.scripts]
wick-formatter = "wick_formatter.cli:main"
wick-formatter-mcp = "wick_formatter.mcp:main"
```

- [ ] **Step 2: Reinstall and verify entry point**

Run:
```bash
uv sync --frozen
uv run wick-formatter-mcp --help 2>&1 || echo "MCP server started (no --help, expected)"
```

Expected: MCP server attempts to start (will hang waiting for stdio input, Ctrl+C to exit)

- [ ] **Step 3: Commit**

```bash
git add pyproject.toml
git commit -m "Add wick-formatter-mcp entry point for uvx usage"
```

---

### Task 6: Fix datetime deprecation warnings

**Files:**
- Modify: `tests/benchmarks/test_accuracy.py`

- [ ] **Step 1: Fix deprecated datetime.utcnow() calls**

In `tests/benchmarks/test_accuracy.py`:

Replace line 105:
```python
    stamp = dt.datetime.utcnow().strftime("%Y-%m-%d-%H%M%S")
```
With:
```python
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d-%H%M%S")
```

Replace line 108:
```python
        "timestamp": dt.datetime.utcnow().isoformat() + "Z",
```
With:
```python
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
```

- [ ] **Step 2: Verify no deprecation warnings**

Run: `uv run python -W error::DeprecationWarning -c "import tests.benchmarks.test_accuracy"`

Expected: No output (no deprecation warnings)

- [ ] **Step 3: Run benchmark compression tests to verify**

Run: `uv run pytest tests/benchmarks/test_compression.py -v`

Expected: All tests pass, no deprecation warnings

- [ ] **Step 4: Commit**

```bash
git add tests/benchmarks/test_accuracy.py
git commit -m "Fix datetime.utcnow() deprecation warnings"
```

---

### Task 7: Create client-setup.sh script

**Files:**
- Create: `scripts/client-setup.sh`

- [ ] **Step 1: Create scripts directory**

Run: `mkdir -p scripts`

- [ ] **Step 2: Create client-setup.sh**

Create `scripts/client-setup.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

# MCP client setup for wick-formatter
# Usage: client-setup.sh {install|uninstall|status} [claude|codex]

CLAUDE_CONFIG="$HOME/.claude/claude_desktop_config.json"
CODEX_CONFIG="$HOME/.codex/config.json"

MCP_ENTRY='{
  "wick-formatter": {
    "command": "uvx",
    "args": ["wick-formatter-mcp"]
  }
}'

usage() {
    echo "Usage: $0 {install|uninstall|status} [claude|codex]"
    echo ""
    echo "Commands:"
    echo "  install claude   Add wick-formatter MCP server to Claude Code"
    echo "  install codex    Add wick-formatter MCP server to Codex"
    echo "  uninstall        Remove wick-formatter from all clients"
    echo "  status           Show configuration status"
    exit 1
}

check_jq() {
    if ! command -v jq &> /dev/null; then
        echo "Error: jq is required but not installed."
        echo "Install with: brew install jq (macOS) or apt install jq (Linux)"
        exit 1
    fi
}

config_path() {
    case "$1" in
        claude) echo "$CLAUDE_CONFIG" ;;
        codex) echo "$CODEX_CONFIG" ;;
        *) echo "Unknown client: $1" >&2; exit 1 ;;
    esac
}

is_configured() {
    local config="$1"
    if [[ ! -f "$config" ]]; then
        return 1
    fi
    jq -e '.mcpServers["wick-formatter"]' "$config" &> /dev/null
}

install_client() {
    local client="$1"
    local config
    config=$(config_path "$client")
    local config_dir
    config_dir=$(dirname "$config")

    # Create config directory if needed
    mkdir -p "$config_dir"

    # Create empty config if it doesn't exist
    if [[ ! -f "$config" ]]; then
        echo '{}' > "$config"
    fi

    # Backup existing config
    cp "$config" "${config}.bak.$(date +%Y%m%d%H%M%S)"

    # Merge MCP entry
    local tmp
    tmp=$(mktemp)
    jq --argjson entry "$MCP_ENTRY" '.mcpServers = (.mcpServers // {}) + $entry' "$config" > "$tmp"
    mv "$tmp" "$config"

    echo "Installed wick-formatter MCP server for $client"
    echo "Config: $config"
}

uninstall_all() {
    for client in claude codex; do
        local config
        config=$(config_path "$client")
        if [[ -f "$config" ]] && is_configured "$config"; then
            local tmp
            tmp=$(mktemp)
            jq 'del(.mcpServers["wick-formatter"])' "$config" > "$tmp"
            mv "$tmp" "$config"
            echo "Removed wick-formatter from $client"
        fi
    done
}

show_status() {
    echo "wick-formatter MCP client status:"
    echo ""
    for client in claude codex; do
        local config
        config=$(config_path "$client")
        if [[ ! -f "$config" ]]; then
            echo "  $client: not configured (no config file)"
        elif is_configured "$config"; then
            echo "  $client: configured"
        else
            echo "  $client: not configured"
        fi
    done
}

# Main
[[ $# -lt 1 ]] && usage

case "$1" in
    install)
        [[ $# -lt 2 ]] && usage
        check_jq
        install_client "$2"
        ;;
    uninstall)
        check_jq
        uninstall_all
        ;;
    status)
        check_jq
        show_status
        ;;
    *)
        usage
        ;;
esac
```

- [ ] **Step 3: Make script executable**

Run: `chmod +x scripts/client-setup.sh`

- [ ] **Step 4: Verify script runs**

Run: `./scripts/client-setup.sh status`

Expected: Shows status for claude and codex (likely "not configured")

- [ ] **Step 5: Commit**

```bash
git add scripts/client-setup.sh
git commit -m "Add client-setup.sh for MCP client configuration"
```

---

### Task 8: Add Makefile client-* targets

**Files:**
- Modify: `Makefile`

- [ ] **Step 1: Add client targets to Makefile**

Add before the `help` target in `Makefile`:

```makefile
.PHONY: client-claude  ## Install wick-formatter MCP server for Claude Code
client-claude:
	@./scripts/client-setup.sh install claude

.PHONY: client-codex  ## Install wick-formatter MCP server for Codex
client-codex:
	@./scripts/client-setup.sh install codex

.PHONY: client-status  ## Show MCP client configuration status
client-status:
	@./scripts/client-setup.sh status

.PHONY: client-clean  ## Remove wick-formatter from all MCP clients
client-clean:
	@./scripts/client-setup.sh uninstall
```

- [ ] **Step 2: Verify make targets work**

Run: `make help | grep client`

Expected:
```
client-claude          Install wick-formatter MCP server for Claude Code
client-codex           Install wick-formatter MCP server for Codex
client-status          Show MCP client configuration status
client-clean           Remove wick-formatter from all MCP clients
```

- [ ] **Step 3: Test client-status**

Run: `make client-status`

Expected: Shows status for claude and codex

- [ ] **Step 4: Commit**

```bash
git add Makefile
git commit -m "Add client-* Makefile targets for MCP setup"
```

---

### Task 9: Update README with Python API and MCP setup

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Add Python API section**

In `README.md`, after the "Quick example" section (after line 84), add:

```markdown
## Python API

```python
from wick_formatter import get, decode

# Get the LEAN format encoder
lean = get("lean")

# Encode tabular data
data = [{"name": "Alice", "score": 95}, {"name": "Bob", "score": 87}]
encoded = lean.encode(data)
print(encoded)
# name|score
# Alice|95
# Bob|87

# Decode back to original
decoded = decode(encoded)
assert decoded == data
```
```

- [ ] **Step 2: Add MCP Server Setup section**

After the Python API section, add:

```markdown
## MCP Server Setup

For Claude Code or Codex integration:

```sh
git clone https://github.com/p6rguvyrst/wick-formatter
cd wick-formatter
make client-claude   # or: make client-codex
```

Check status: `make client-status`

Remove: `make client-clean`

Requires `jq` for JSON manipulation. Install with `brew install jq` (macOS) or `apt install jq` (Linux).
```

- [ ] **Step 3: Verify README renders correctly**

Run: `head -120 README.md`

Expected: Shows the new sections in place

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "Add Python API examples and MCP setup instructions to README"
```

---

### Task 10: Final verification

**Files:** None (verification only)

- [ ] **Step 1: Run full test suite**

Run: `make test`

Expected: All tests pass

- [ ] **Step 2: Verify version is consistent**

Run:
```bash
uv run python -c "from wick_formatter import __version__; print('package:', __version__)"
uv run wick-formatter --version
```

Expected: Both show `0.1.0`

- [ ] **Step 3: Verify no deprecation warnings**

Run: `uv run python -W error::DeprecationWarning -m pytest tests/benchmarks/test_compression.py -v`

Expected: All tests pass with no warnings

- [ ] **Step 4: Verify client setup works**

Run: `make client-status`

Expected: Shows status without errors

- [ ] **Step 5: Create final commit if any uncommitted changes**

Run: `git status`

If clean, done. Otherwise commit remaining changes.
