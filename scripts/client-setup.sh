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
