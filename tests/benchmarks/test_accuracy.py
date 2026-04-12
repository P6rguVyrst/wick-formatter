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

    json_accuracy, json_details = _run_accuracy(
        ollama_config, prompt_template, all_items, "json"
    )
    lean_accuracy, lean_details = _run_accuracy(
        ollama_config, prompt_template, all_items, "lean"
    )

    # ZON is optional
    try:
        get("zon")
        zon_accuracy, zon_details = _run_accuracy(
            ollama_config, prompt_template, all_items, "zon"
        )
    except ValueError:
        zon_accuracy, zon_details = None, []

    delta = json_accuracy - lean_accuracy

    # Compute compression ratios.
    json_chars = sum(d["chars"] for d in json_details)
    lean_chars = sum(d["chars"] for d in lean_details)
    lean_compression = 1 - (lean_chars / json_chars) if json_chars else 0.0

    zon_compression = None
    if zon_details:
        zon_chars = sum(d["chars"] for d in zon_details)
        zon_compression = 1 - (zon_chars / json_chars) if json_chars else 0.0

    # Write results JSON.
    _RESULTS_DIR.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d-%H%M%S")
    results = {
        "run_id": stamp,
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "model": ollama_config.model,
        "endpoint": ollama_config.endpoint,
        "quick": is_quick,
        "item_count": len(all_items),
        "summary": {
            "compression_lean": round(lean_compression, 4),
            "compression_zon": round(zon_compression, 4) if zon_compression is not None else None,
            "accuracy_json": round(json_accuracy, 4),
            "accuracy_lean": round(lean_accuracy, 4),
            "accuracy_zon": round(zon_accuracy, 4) if zon_accuracy is not None else None,
            "accuracy_delta": round(delta, 4),
            "compression_gate_pass": lean_compression >= 0.30,
            "accuracy_gate_pass": delta <= 0.03,
            "overall_pass": lean_compression >= 0.30 and delta <= 0.03,
        },
        "details_json": json_details,
        "details_lean": lean_details,
        "details_zon": zon_details if zon_details else None,
    }
    path = _RESULTS_DIR / f"{stamp}.json"
    path.write_text(json.dumps(results, indent=2))

    # Print summary.
    print(f"\n--- Benchmark results ({stamp}) ---")
    print(f"Items:             {len(all_items)}")
    print(f"Round-trip:        100% (verified)")
    print(f"Compression LEAN:  {lean_compression:.3f}")
    if zon_compression is not None:
        print(f"Compression ZON:   {zon_compression:.3f}")
    print(f"Accuracy JSON:     {json_accuracy:.3f}")
    print(f"Accuracy LEAN:     {lean_accuracy:.3f}")
    if zon_accuracy is not None:
        print(f"Accuracy ZON:      {zon_accuracy:.3f}")
    print(f"Accuracy delta:    {delta:.3f}")
    print(f"Results:           {path}")

    assert delta <= 0.03, (
        f"ACCURACY GATE FAILED: delta {delta:.3f} > 0.03 "
        f"(json={json_accuracy:.3f}, lean={lean_accuracy:.3f}). "
        f"Results at {path}"
    )
