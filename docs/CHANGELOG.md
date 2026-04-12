# Changelog

All notable changes to `wick-formatter` will be documented in this
file.

The format is based on [Keep a Changelog 1.1.0][keepachangelog], and
this project adheres to [Semantic Versioning][semver].

[keepachangelog]: https://keepachangelog.com/en/1.1.0/
[semver]: https://semver.org/spec/v2.0.0.html

## [Unreleased]

Initial development toward `v0.1.0`. No tagged releases yet.

The first tagged release will be `v0.1.0`, cut when both acceptance
gates documented in [`ROADMAP.md`](ROADMAP.md) pass on the benchmark
harness.

### Added

- v0.1.0 benchmark gates passed: compression ratio 0.457,
  accuracy delta 0.019 on llama3.1:8b-instruct-q4_K_M
  (WikiTableQuestions + custom corpus, 52 items). Run ID: 2026-04-12-140914.

### Changed

- _nothing yet_

### Fixed

- **SPEC.md §2.6 pseudocode bug**: Changed `len(dot) < len(block)` to
  `len(dot) <= len(block)` so ties correctly go to dot-flatten per the
  English description in rule 2.
- **SPEC.md §2.6 pseudocode bug**: Changed semi-tabular picker to validate
  ALL values (common columns AND extras) are scalars, not just extras.
  Semi-tabular cells use scalar encoding per §2.3.1, so common column
  values must also be scalars.
