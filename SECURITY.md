# Security Policy

## Supported Versions

wick-formatter is in pre-1.0 development. Only the latest minor release
line receives security fixes.

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |
| < 0.1   | :x:                |

## Reporting a Vulnerability

If you discover a security vulnerability in wick-formatter, please report
it **privately** rather than opening a public issue.

**Preferred reporting channel:** [to be configured when the repository has
a hosted home — either a GitHub Security Advisory, a dedicated security
contact email, or a similar private channel]

Please include in your report:

- A description of the vulnerability
- Steps to reproduce
- Affected version(s)
- Any known mitigations or workarounds

We will acknowledge receipt within 7 days and aim to publish a fix or
mitigation within 30 days of initial report, depending on severity and
complexity.

## Scope

This policy covers:

- The `wick_formatter` Python package and its documented runtime
  dependencies
- The `wick-formatter` CLI binary
- The `wick-formatter` MCP server (`python -m wick_formatter.mcp`)

Out of scope:

- Issues in upstream dependencies (report those to their maintainers)
- Security concerns about the LEAN format specification itself (discuss
  in public issues rather than via private security reports)
- Denial-of-service via deliberately malformed input (documented as a
  known limitation, not treated as a security vulnerability unless it
  enables remote code execution or data exfiltration)
- Benchmark harness and local development tooling
