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
    """Run all items through one format and return (accuracy, details)."""
    fmt = get(fmt_name)
    correct = 0
    details = []
    for item in items:
        encoded = fmt.encode(item.table)
        prompt = prompt_template.format(
            encoded=encoded, question=item.question
        )
        start = time.monotonic()
        answer = complete(ollama_config, prompt)
        wall = time.monotonic() - start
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
    return accuracy, details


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

    delta = json_accuracy - lean_accuracy

    # Compute compression ratio for the combined report.
    json_chars = sum(d["chars"] for d in json_details)
    lean_chars = sum(d["chars"] for d in lean_details)
    compression = 1 - (lean_chars / json_chars) if json_chars else 0.0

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
            "compression_ratio": round(compression, 4),
            "accuracy_json": round(json_accuracy, 4),
            "accuracy_lean": round(lean_accuracy, 4),
            "accuracy_delta": round(delta, 4),
            "compression_gate_pass": compression >= 0.30,
            "accuracy_gate_pass": delta <= 0.03,
            "overall_pass": compression >= 0.30 and delta <= 0.03,
        },
        "details_json": json_details,
        "details_lean": lean_details,
    }
    path = _RESULTS_DIR / f"{stamp}.json"
    path.write_text(json.dumps(results, indent=2))

    # Print summary for human readability in pytest output.
    print(f"\n--- Benchmark results ({stamp}) ---")
    print(f"Items:             {len(all_items)}")
    print(f"Round-trip:        100% (verified)")
    print(f"Compression ratio: {compression:.3f}")
    print(f"Accuracy JSON:     {json_accuracy:.3f}")
    print(f"Accuracy LEAN:     {lean_accuracy:.3f}")
    print(f"Accuracy delta:    {delta:.3f}")
    print(f"Results:           {path}")

    assert delta <= 0.03, (
        f"ACCURACY GATE FAILED: delta {delta:.3f} > 0.03 "
        f"(json={json_accuracy:.3f}, lean={lean_accuracy:.3f}). "
        f"Results at {path}"
    )
