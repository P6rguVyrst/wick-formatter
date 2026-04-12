"""Unit tests for benchmark reporter."""

from pathlib import Path

from tests.benchmarks.reporter import FormatMetrics, BenchmarkReport


def test_format_metrics_instantiation():
    fm = FormatMetrics(
        name="lean",
        total_chars=1000,
        compression=0.457,
        roundtrip_pass_rate=1.0,
        roundtrip_failures=[],
        accuracy=0.462,
        encode_ms_mean=0.18,
        decode_ms_mean=0.22,
    )
    assert fm.name == "lean"
    assert fm.compression == 0.457


def test_benchmark_report_instantiation():
    fm = FormatMetrics(
        name="lean",
        total_chars=1000,
        compression=0.457,
        roundtrip_pass_rate=1.0,
        roundtrip_failures=[],
        accuracy=0.462,
        encode_ms_mean=0.18,
        decode_ms_mean=0.22,
    )
    report = BenchmarkReport(
        run_id="2026-04-13-120000",
        item_count=52,
        wtq_count=50,
        custom_count=2,
        formats=[fm],
        results_path=Path("/tmp/results.json"),
    )
    assert report.run_id == "2026-04-13-120000"
    assert len(report.formats) == 1
