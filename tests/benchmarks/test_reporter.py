"""Unit tests for benchmark reporter."""

from pathlib import Path

from tests.benchmarks.reporter import FormatMetrics, BenchmarkReport, render, to_json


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


def test_render_contains_header():
    report = BenchmarkReport(
        run_id="2026-04-13-120000",
        item_count=52,
        wtq_count=50,
        custom_count=2,
        formats=[],
        results_path=None,
    )
    output = render(report)
    assert "Benchmark (2026-04-13-120000)" in output
    assert "Corpus: 52 items (50 WTQ, 2 custom)" in output


def test_render_contains_results_path():
    report = BenchmarkReport(
        run_id="2026-04-13-120000",
        item_count=52,
        wtq_count=50,
        custom_count=2,
        formats=[],
        results_path=Path("/tmp/results/2026-04-13-120000.json"),
    )
    output = render(report)
    assert "Results: /tmp/results/2026-04-13-120000.json" in output


def test_render_table_with_formats():
    json_fmt = FormatMetrics(
        name="json",
        total_chars=2000,
        compression=None,
        roundtrip_pass_rate=1.0,
        roundtrip_failures=[],
        accuracy=0.462,
        encode_ms_mean=0.12,
        decode_ms_mean=0.08,
    )
    lean_fmt = FormatMetrics(
        name="lean",
        total_chars=1086,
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
        formats=[json_fmt, lean_fmt],
        results_path=None,
    )
    output = render(report)
    # Check column headers
    assert "JSON" in output
    assert "LEAN" in output
    # Check metric rows
    assert "Round-trip" in output
    assert "Compression" in output
    assert "Accuracy" in output
    assert "Encode" in output
    assert "Decode" in output


def test_to_json_returns_dict():
    json_fmt = FormatMetrics(
        name="json",
        total_chars=2000,
        compression=None,
        roundtrip_pass_rate=1.0,
        roundtrip_failures=[],
        accuracy=0.462,
        encode_ms_mean=0.12,
        decode_ms_mean=0.08,
    )
    report = BenchmarkReport(
        run_id="2026-04-13-120000",
        item_count=52,
        wtq_count=50,
        custom_count=2,
        formats=[json_fmt],
        results_path=Path("/tmp/results.json"),
    )
    result = to_json(report)
    assert result["run_id"] == "2026-04-13-120000"
    assert result["item_count"] == 52
    assert result["summary"]["compression_json"] is None
    assert result["summary"]["accuracy_json"] == 0.462
    assert result["summary"]["encode_ms_json"] == 0.12


def test_render_footnotes_for_roundtrip_failures():
    zon_fmt = FormatMetrics(
        name="zon",
        total_chars=1002,
        compression=0.499,
        roundtrip_pass_rate=0.98,
        roundtrip_failures=["custom-002"],
        accuracy=0.462,
        encode_ms_mean=0.45,
        decode_ms_mean=0.31,
    )
    report = BenchmarkReport(
        run_id="2026-04-13-120000",
        item_count=52,
        wtq_count=50,
        custom_count=2,
        formats=[zon_fmt],
        results_path=None,
    )
    output = render(report)
    assert "* 1 item failed round-trip: custom-002" in output
