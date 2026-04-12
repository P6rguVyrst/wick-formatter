# Roadmap

`wick-formatter` follows [Semantic Versioning][semver]. Pre-1.0,
breaking changes to the API or on-wire format may occur between
minor versions if the specification requires them.

[semver]: https://semver.org

## v0.1.0 — first tagged release

v0.1.0 ships when **both** acceptance gates pass on the benchmark
harness:

- **Compression gate.** LEAN produces ≥30% fewer characters than
  uncompressed JSON on the combined WikiTableQuestions corpus (50
  items from the validation split, tables with 5+ rows) and the
  hand-curated JSONL corpus (~20 items).
- **Accuracy gate.** `llama3.1:8b-instruct-q4_K_M` answer accuracy
  on LEAN-encoded inputs is no more than 3 absolute percentage
  points worse than on the equivalent JSON-encoded inputs.
  Single-pass, temperature 0, one response per item.

Wall-clock latency is reported alongside results but is not a gate
for v0.1.0.

### Shipped in v0.1.0

- LEAN encoder with four strategies — tabular, semi-tabular with
  `~` marker, dot-flatten, and block — selected per input shape by
  a character-length hybrid picker.
- LEAN decoder with path- and line/column-aware error reporting.
- JSON baseline format for benchmark A/B comparison.
- `wick-formatter` CLI — stdin→stdout, `{encode,decode}`
  subcommands, `--list-formats`, argparse.
- Stdio MCP server at `python -m wick_formatter.mcp` exposing
  exactly two tools: `wf_encode` and `wf_decode`.
- Benchmark harness under `tests/benchmarks/` with a `--quick` mode
  (5 WTQ + 5 custom items, ~2 minutes).
- ≥80 hand-written round-trip fixtures plus hypothesis-driven
  property tests.

## v0.2.0+ candidates

Items considered during v0.1.0 brainstorming and deferred. Listed
in no particular priority — each will be re-evaluated when there
is a concrete use case.

- **`wick_list_formats` and `wick_stats` MCP tools.** v0.1.0
  exposes only `wf_encode` / `wf_decode`. Introspection tools
  deferred as YAGNI.
- **`wf` short CLI alias.** v0.1.0 ships only the full
  `wick-formatter` binary; shell aliases cover users who want
  shorter invocations.
- **`--offline` mock mode for the benchmark harness.** v0.1.0
  treats the benchmark harness itself as the end-to-end
  integration test and does not ship a mock transport.
- **LongBench-E robustness sweep.** Excluded from v0.1.0 as
  prose-heavy and a mismatch for LEAN's structured-data sweet
  spot. Revisit as a robustness check once v0.1.0 ships.
- **Rust hot-path extension via PyO3 + maturin.** The project
  layout already reserves an empty `_native/` directory so a
  compiled encoder or decoder can drop in without restructuring.
  Candidate once profiling on real workloads identifies a hot
  path worth moving.
- **CI pipeline.** GitHub Actions, coverage reporting, mutation
  testing, and fuzzing beyond hypothesis defaults are all
  deferred until the repository has a hosted home.
- **Additional formats in the registry.** `json-compact` and
  other variants are registry-ready but not prioritised; new
  formats arrive driven by concrete use cases rather than by
  completeness goals.

## Explicit non-goals

These are not planned for any version. They are listed so that
future contributors do not re-propose them:

- **Lossy compression modes.** LEAN is lossless by design. A
  lossy variant would be a separate format entry in the
  registry, not a LEAN option.
- **Host-agent steering via the MCP `instructions` field.** The
  MCP server ships with an empty `instructions` field by policy.
  Users install agent rules via their client's own plugin
  system.
- **Auto-install or self-update behaviour.** Package managers
  handle installation and updates; the library does not.
