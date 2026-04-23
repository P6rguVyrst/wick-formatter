"""Accuracy gate: LEAN accuracy must be within 3pp of JSON accuracy.

Gated behind --run-benchmarks flag. Requires a running Ollama
instance (or any OpenAI-compatible endpoint).

Following the fastapi pattern: module-level skip when the flag is
not present, so `pytest tests/` never accidentally triggers a
15-minute LLM run.
"""

import datetime as dt
import json
import pathlib
import time

import pytest

from wick_formatter import get, decode
from tests.benchmarks.ollama_client import complete
from tests.benchmarks.reporter import BenchmarkReport, FormatMetrics, render, to_json
from tests.benchmarks.scoring import normalized_exact_match


def _verify_roundtrip(items):
    """Verify all items round-trip losslessly. Hard fail if any don't."""
    fmt = get("lean")
    failures = []
    for item in items:
        encoded = fmt.encode(item.table)
        decoded = decode(encoded)
        if decoded != item.table:
            failures.append({
                "id": item.id,
                "original": item.table,
                "encoded": encoded,
                "decoded": decoded,
            })
    return failures

_RESULTS_DIR = pathlib.Path(__file__).parent / "results"


def _run_accuracy(ollama_config, prompt_template, items, fmt_name):
    """Run all items through one format and return (accuracy, details, timing)."""
    fmt = get(fmt_name)
    correct = 0
    details = []
    encode_times = []
    decode_times = []

    for item in items:
        # Timing: encode
        t0 = time.perf_counter()
        encoded = fmt.encode(item.table)
        t1 = time.perf_counter()
        encode_times.append(t1 - t0)

        prompt = prompt_template.format(
            encoded=encoded, question=item.question
        )
        start = time.monotonic()
        answer = complete(ollama_config, prompt)
        wall = time.monotonic() - start

        # Timing: decode (for round-trip verification)
        t2 = time.perf_counter()
        decoded = fmt.decode(encoded)
        t3 = time.perf_counter()
        decode_times.append(t3 - t2)

        is_correct = normalized_exact_match(answer, item.gold)
        if is_correct:
            correct += 1
        details.append({
            "id": item.id,
            "format": fmt_name,
            "chars": len(encoded),
            "correct": is_correct,
            "wallclock_s": round(wall, 2),
        })

    accuracy = correct / len(items) if items else 0.0
    timing = {
        "encode_ms_mean": 1000 * sum(encode_times) / len(items) if items else 0.0,
        "decode_ms_mean": 1000 * sum(decode_times) / len(items) if items else 0.0,
    }
    return accuracy, details, timing


def test_accuracy_gate(
    ollama_config, all_items, prompt_template, is_quick
):
    """The actual v0.1.0 accuracy gate.

    Runs every item through both JSON and LEAN, computes accuracy
    for each, asserts delta <= 0.03. Also writes a results JSON
    file for the record.

    HARD REQUIREMENT: All items must round-trip losslessly before
    LLM accuracy is measured. This is the core guarantee.
    """
    # Round-trip verification FIRST - hard fail if any item is lossy
    roundtrip_failures = _verify_roundtrip(all_items)
    assert not roundtrip_failures, (
        f"ROUND-TRIP GATE FAILED: {len(roundtrip_failures)} items "
        f"did not round-trip losslessly. IDs: "
        f"{[f['id'] for f in roundtrip_failures]}"
    )

    # Measure all formats
    json_accuracy, json_details, json_timing = _run_accuracy(
        ollama_config, prompt_template, all_items, "json"
    )
    lean_accuracy, lean_details, lean_timing = _run_accuracy(
        ollama_config, prompt_template, all_items, "lean"
    )

    # ZON is optional
    zon_accuracy, zon_details, zon_timing = None, [], None
    try:
        get("zon")
        zon_accuracy, zon_details, zon_timing = _run_accuracy(
            ollama_config, prompt_template, all_items, "zon"
        )
    except ValueError:
        pass

    delta = json_accuracy - lean_accuracy

    # Compute compression ratios
    json_chars = sum(d["chars"] for d in json_details)
    lean_chars = sum(d["chars"] for d in lean_details)
    lean_compression = 1 - (lean_chars / json_chars) if json_chars else 0.0

    zon_compression = None
    zon_roundtrip_failures = []
    if zon_details:
        zon_chars = sum(d["chars"] for d in zon_details)
        zon_compression = 1 - (zon_chars / json_chars) if json_chars else 0.0
        # Check ZON round-trip (informational)
        zon_fmt = get("zon")
        for item in all_items:
            encoded = zon_fmt.encode(item.table)
            decoded = zon_fmt.decode(encoded)
            if decoded != item.table:
                zon_roundtrip_failures.append(item.id)

    # Build report
    _RESULTS_DIR.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d-%H%M%S")
    results_path = _RESULTS_DIR / f"{stamp}.json"

    formats = [
        FormatMetrics(
            name="json",
            total_chars=json_chars,
            compression=None,
            roundtrip_pass_rate=1.0,
            roundtrip_failures=[],
            accuracy=json_accuracy,
            encode_ms_mean=json_timing["encode_ms_mean"],
            decode_ms_mean=json_timing["decode_ms_mean"],
        ),
        FormatMetrics(
            name="lean",
            total_chars=lean_chars,
            compression=lean_compression,
            roundtrip_pass_rate=1.0,  # verified above
            roundtrip_failures=[],
            accuracy=lean_accuracy,
            encode_ms_mean=lean_timing["encode_ms_mean"],
            decode_ms_mean=lean_timing["decode_ms_mean"],
        ),
    ]

    if zon_details:
        zon_pass_rate = 1 - (len(zon_roundtrip_failures) / len(all_items)) if all_items else 1.0
        formats.append(
            FormatMetrics(
                name="zon",
                total_chars=zon_chars,
                compression=zon_compression,
                roundtrip_pass_rate=zon_pass_rate,
                roundtrip_failures=zon_roundtrip_failures,
                accuracy=zon_accuracy,
                encode_ms_mean=zon_timing["encode_ms_mean"],
                decode_ms_mean=zon_timing["decode_ms_mean"],
            )
        )

    # Count WTQ vs custom
    wtq_count = sum(1 for item in all_items if item.id.startswith("wtq-"))
    custom_count = len(all_items) - wtq_count

    report = BenchmarkReport(
        run_id=stamp,
        item_count=len(all_items),
        wtq_count=wtq_count,
        custom_count=custom_count,
        formats=formats,
        results_path=results_path,
    )

    # Write JSON results
    results_path.write_text(json.dumps(to_json(report), indent=2))

    # Print formatted report
    print("\n" + render(report))

    assert delta <= 0.03, (
        f"ACCURACY GATE FAILED: delta {delta:.3f} > 0.03 "
        f"(json={json_accuracy:.3f}, lean={lean_accuracy:.3f}). "
        f"Results at {results_path}"
    )
