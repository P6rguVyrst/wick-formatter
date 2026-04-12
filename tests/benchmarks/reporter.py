"""Benchmark reporter: data model and rendering."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class FormatMetrics:
    name: str
    total_chars: int
    compression: float | None  # None for json (baseline)
    roundtrip_pass_rate: float  # 0.0-1.0
    roundtrip_failures: list[str]  # item IDs that failed
    accuracy: float | None  # None if not measured
    encode_ms_mean: float
    decode_ms_mean: float


@dataclass
class BenchmarkReport:
    run_id: str
    item_count: int
    wtq_count: int
    custom_count: int
    formats: list[FormatMetrics]
    results_path: Path | None


def render(report: BenchmarkReport) -> str:
    """Render report to terminal string."""
    lines = []
    lines.append(f"─── Benchmark ({report.run_id}) " + "─" * 40)
    lines.append(f"Corpus: {report.item_count} items ({report.wtq_count} WTQ, {report.custom_count} custom)")
    lines.append("")

    if report.results_path:
        lines.append(f"Results: {report.results_path}")

    return "\n".join(lines)
