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


def _format_table(formats: list[FormatMetrics]) -> list[str]:
    """Build column-aligned metrics table."""
    if not formats:
        return []

    # Column widths
    label_width = 20
    col_width = 12

    lines = []

    # Header row
    header = " " * label_width
    for fmt in formats:
        header += fmt.name.upper().rjust(col_width)
    lines.append(header)

    # Separator
    lines.append("─" * (label_width + col_width * len(formats)))

    # Round-trip row
    row = "Round-trip".ljust(label_width)
    for fmt in formats:
        pct = f"{fmt.roundtrip_pass_rate:.0%}"
        if fmt.roundtrip_failures:
            pct += "*"
        row += pct.rjust(col_width)
    lines.append(row)

    # Compression row
    row = "Compression".ljust(label_width)
    for fmt in formats:
        if fmt.compression is None:
            val = "—"
        else:
            val = f"{fmt.compression:.1%}"
        row += val.rjust(col_width)
    lines.append(row)

    # Accuracy row
    row = "Accuracy".ljust(label_width)
    for fmt in formats:
        if fmt.accuracy is None:
            val = "—"
        else:
            val = f"{fmt.accuracy:.1%}"
        row += val.rjust(col_width)
    lines.append(row)

    # Encode row
    row = "Encode (ms/item)".ljust(label_width)
    for fmt in formats:
        row += f"{fmt.encode_ms_mean:.2f}".rjust(col_width)
    lines.append(row)

    # Decode row
    row = "Decode (ms/item)".ljust(label_width)
    for fmt in formats:
        row += f"{fmt.decode_ms_mean:.2f}".rjust(col_width)
    lines.append(row)

    # Separator
    lines.append("─" * (label_width + col_width * len(formats)))

    return lines


def _format_footnotes(formats: list[FormatMetrics]) -> list[str]:
    """Generate footnotes for round-trip failures."""
    lines = []
    for fmt in formats:
        if fmt.roundtrip_failures:
            count = len(fmt.roundtrip_failures)
            ids = ", ".join(fmt.roundtrip_failures[:5])
            if count > 5:
                ids += "..."
            item_word = "item" if count == 1 else "items"
            lines.append(f"* {count} {item_word} failed round-trip: {ids}")
    return lines


def to_json(report: BenchmarkReport) -> dict:
    """Serialize report for JSON results file."""
    summary = {}
    for fmt in report.formats:
        name = fmt.name
        summary[f"compression_{name}"] = round(fmt.compression, 4) if fmt.compression is not None else None
        summary[f"roundtrip_{name}"] = round(fmt.roundtrip_pass_rate, 4)
        summary[f"accuracy_{name}"] = round(fmt.accuracy, 4) if fmt.accuracy is not None else None
        summary[f"encode_ms_{name}"] = round(fmt.encode_ms_mean, 4)
        summary[f"decode_ms_{name}"] = round(fmt.decode_ms_mean, 4)

    return {
        "run_id": report.run_id,
        "item_count": report.item_count,
        "wtq_count": report.wtq_count,
        "custom_count": report.custom_count,
        "results_path": str(report.results_path) if report.results_path else None,
        "summary": summary,
    }


def render(report: BenchmarkReport) -> str:
    """Render report to terminal string."""
    lines = []
    lines.append(f"─── Benchmark ({report.run_id}) " + "─" * 40)
    lines.append(f"Corpus: {report.item_count} items ({report.wtq_count} WTQ, {report.custom_count} custom)")
    lines.append("")

    lines.extend(_format_table(report.formats))

    footnotes = _format_footnotes(report.formats)
    if footnotes:
        lines.append("")
        lines.extend(footnotes)

    if report.results_path:
        lines.append("")
        lines.append(f"Results: {report.results_path}")

    return "\n".join(lines)
