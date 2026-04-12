# wick-formatter

Compact text formats for feeding structured data into LLM contexts.
Python library, CLI, and stdio MCP server.

`wick-formatter`'s primary format is **LEAN** (LLM-Efficient Adaptive
Notation), an independent Python implementation of a format originally
designed by Denys Fiialko. On tabular structured data, LEAN typically
produces substantially fewer characters than uncompressed JSON while
remaining losslessly round-trippable.

## Status

**v0.1.0, pre-release.** API and on-wire format are still stabilising.
See [`docs/CHANGELOG.md`](docs/CHANGELOG.md) for release notes and
[`docs/ROADMAP.md`](docs/ROADMAP.md) for the v0.1.0 acceptance gates
and deferred items.

## Install

```
pip install wick-formatter
```

Runtime dependency: `mcp` (only required when using the MCP server).

## What's in the box

- `wick_formatter` — Python library with a pluggable format registry.
- `wick-formatter` — CLI (`--format=X {encode,decode}`, stdin→stdout).
- `python -m wick_formatter.mcp` — stdio MCP server exposing
  `wf_encode` and `wf_decode`.
- `tests/benchmarks/` — WikiTableQuestions-based harness comparing LEAN to
  a JSON baseline on `llama3.1:8b-instruct-q4_K_M` through an
  OpenAI-compatible endpoint (Ollama by default, API-provider
  swappable).

## Quick example

Encode a small array of records into LEAN's tabular form:

```
echo '[{"a": 1, "b": 2}, {"a": 3, "b": 4}]' \
    | wick-formatter --format=lean encode
```

Decode it back:

```
wick-formatter --format=lean decode < record.lean
```

The full round-trip contract — including the `~`-marker semi-tabular
path, dot-flatten, and block encodings — is documented in
[`docs/SPEC.md`](docs/SPEC.md).

## Format specification

The complete LEAN format specification, including the encoder
strategy selection rules and error cases, lives at
[`docs/SPEC.md`](docs/SPEC.md).

## License and attribution

`wick-formatter` is released under the [MIT License](LICENSE).

The LEAN format was originally designed and implemented by Denys
Fiialko; see [`NOTICE`](NOTICE) for attribution, clean-room posture,
and a specific credit for the semi-tabular encoding path first
implemented in his `toon-mcp-server` repository.
