"""Compression benchmark runner."""

from __future__ import annotations

import dataclasses
import json
import pathlib
import re
import sys
from typing import Sequence

from wick_formatter import list_formats


@dataclasses.dataclass
class FormatResult:
    name: str
    total_chars: int
    compression: float
    roundtrip_pass: bool
    roundtrip_failures: int


@dataclasses.dataclass
class BenchmarkResult:
    item_count: int
    wtq_count: int
    custom_count: int
    baseline_chars: int
    formats: list[FormatResult]


def _load_wtq(limit: int) -> list[list[dict]]:
    """Load WikiTableQuestions validation split."""
    try:
        from datasets import load_dataset
    except ImportError:
        return []

    ds = load_dataset(
        "wikitablequestions",
        split="validation",
        revision="fac45b3184e0ce9b79eecac454acf17e0a51f94e",
        trust_remote_code=True,
    )
    key_re = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")

    tables = []
    for raw in ds:
        header = raw["table"]["header"]
        rows = raw["table"]["rows"]
        if len(rows) < 5 or len(rows) > 30:
            continue
        if not all(key_re.match(h) for h in header):
            continue
        tables.append([dict(zip(header, row)) for row in rows])
        if len(tables) >= limit:
            break
    return tables


def _load_custom() -> list[list[dict]]:
    """Load custom benchmark items from tests/benchmarks/custom/*.jsonl."""
    custom_dir = pathlib.Path(__file__).parent.parent.parent.parent / "tests" / "benchmarks" / "custom"
    tables = []
    if custom_dir.exists():
        for path in sorted(custom_dir.glob("*.jsonl")):
            for line in path.read_text().splitlines():
                if line.strip():
                    raw = json.loads(line)
                    tables.append(raw["table"])
    return tables


def measure(tables: Sequence[list[dict]]) -> BenchmarkResult:
    """Measure compression and roundtrip for all formats."""
    formats = list_formats()
    results = []
    baseline_chars = 0

    for fmt in formats:
        total_chars = 0
        failures = 0
        for table in tables:
            encoded = fmt.encode(table)
            total_chars += len(encoded)
            try:
                decoded = fmt.decode(encoded)
                if decoded != table:
                    failures += 1
            except Exception:
                failures += 1

        if fmt.name == "json":
            baseline_chars = total_chars

        results.append(FormatResult(
            name=fmt.name,
            total_chars=total_chars,
            compression=0.0,
            roundtrip_pass=failures == 0,
            roundtrip_failures=failures,
        ))

    for r in results:
        if baseline_chars > 0 and r.name != "json":
            r.compression = 1 - (r.total_chars / baseline_chars)

    return BenchmarkResult(
        item_count=len(tables),
        wtq_count=0,
        custom_count=0,
        baseline_chars=baseline_chars,
        formats=results,
    )


def run(limit: int = 50) -> int:
    """Run compression benchmark and output JSON."""
    print(f"Loading WTQ corpus (limit={limit})...", file=sys.stderr)
    wtq_tables = _load_wtq(limit=limit)
    custom_tables = _load_custom()

    if not wtq_tables:
        print(
            "wick-formatter: WTQ loading requires 'datasets' package. "
            "Install with: pip install wick-formatter[benchmarks]",
            file=sys.stderr,
        )
        if not custom_tables:
            return 1
        print("Continuing with custom items only.", file=sys.stderr)

    tables = wtq_tables + custom_tables
    print(f"Loaded {len(wtq_tables)} WTQ + {len(custom_tables)} custom = {len(tables)} items", file=sys.stderr)

    result = measure(tables)
    result.wtq_count = len(wtq_tables)
    result.custom_count = len(custom_tables)

    print(json.dumps(dataclasses.asdict(result), indent=2))
    return 0
