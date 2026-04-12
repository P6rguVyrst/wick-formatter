# Benchmark Results

This document describes the benchmark methodology, data sources, and
how to replicate results.

## Summary (latest run)

| Metric | Value | Gate |
|--------|-------|------|
| Round-trip lossless | 100% | Hard requirement |
| Compression ratio | 45.7% | >= 30% |
| Accuracy delta | 1.9pp | <= 3pp |
| Items tested | 52 | - |

Run ID: `2026-04-12-140914`

## What is measured

### 1. Round-trip losslessness

For every benchmark item, we verify:
```python
decode(encode(table)) == table
```

If any item fails this check, the entire benchmark fails immediately.
This is the core guarantee that separates LEAN from lossy compression
schemes.

### 2. Compression ratio

Character count reduction compared to compact JSON (no pretty-print):
```
compression_ratio = 1 - (lean_chars / json_chars)
```

Gate: >= 30% compression on the combined corpus.

### 3. LLM task accuracy

We measure whether an LLM can correctly answer questions about data
encoded in each format. The same questions are asked for both JSON
and LEAN encodings.

Accuracy is measured using normalised exact match: case-insensitive,
whitespace-collapsed, punctuation-stripped comparison between model
output and gold answer.

Gate: LEAN accuracy must be within 3 percentage points of JSON accuracy.
The formats should be interchangeable for LLM comprehension.

## Data sources

### WikiTableQuestions (WTQ)

- Source: HuggingFace `wikitablequestions` dataset, validation split
- Filter: Tables with 5-30 rows (avoids trivial and timeout-prone cases)
- Filter: Column names must be valid LEAN keys (alphanumeric + underscore)
- Sample: First 50 items that pass filters
- Questions: Natural language questions with gold answers from the dataset

WTQ provides realistic, varied tabular data from Wikipedia with
human-authored questions that require reasoning over the table contents.

### Custom corpus

- Location: `tests/benchmarks/custom/*.jsonl`
- Purpose: Edge cases and domain-specific scenarios not covered by WTQ
- Currently: 2 items (financial data, user roles)

Custom items follow the same JSONL format:
```json
{"id": "custom-001", "table": [...], "question": "...", "gold": "..."}
```

## Model configuration

| Setting | Value |
|---------|-------|
| Model | llama3.1:8b-instruct-q4_K_M |
| Endpoint | Ollama (OpenAI-compatible API) |
| Temperature | 0 |
| Timeout | 300s per request |

The benchmark uses an open-source model for reproducibility. Ollama
provides a local OpenAI-compatible endpoint that requires no API keys.

## How to replicate

### Prerequisites

1. Install Ollama: https://ollama.ai
2. Pull the model:
   ```sh
   ollama pull llama3.1:8b-instruct-q4_K_M
   ```
3. Start Ollama (runs on http://localhost:11434 by default)

### Run the benchmark

Quick gate (7 items, ~30 seconds):
```sh
uv run pytest tests/benchmarks/ --run-benchmarks --quick -v -s
```

Full gate (52 items, ~4 minutes):
```sh
uv run pytest tests/benchmarks/ --run-benchmarks -v -s
```

### Results location

Benchmark results are written to:
```
tests/benchmarks/results/<timestamp>.json
```

Each result file contains:
- Run metadata (model, endpoint, timestamp)
- Summary metrics (compression ratio, accuracies, gate pass/fail)
- Per-item details (character counts, correct/incorrect, wall clock time)

### Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `OLLAMA_ENDPOINT` | `http://localhost:11434/v1` | Override endpoint |
| `OLLAMA_MODEL` | `llama3.1:8b-instruct-q4_K_M` | Override model |

## Interpreting results

### Why is absolute accuracy ~50%?

WikiTableQuestions is a challenging benchmark. Questions require
reasoning (counting, filtering, comparison) not just lookup. The
~50% accuracy reflects the model's capability on this task, not the
format's quality.

The relevant metric is **accuracy delta** between formats. If JSON
gets 54% and LEAN gets 52%, the delta is 2pp - well within the 3pp
gate. This means the format change does not degrade LLM comprehension.

### Why not use a stronger model?

Reproducibility. Anyone can run `ollama pull` and replicate these
results locally without API keys or costs. The relative comparison
(JSON vs LEAN) is what matters, and that holds across model capabilities.

## Historical results

| Date | Compression | Accuracy delta | Items | Pass |
|------|-------------|----------------|-------|------|
| 2026-04-12 | 45.7% | 1.9pp | 52 | Yes |
