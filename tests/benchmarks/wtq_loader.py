"""WikiTableQuestions loader via HuggingFace datasets."""

from __future__ import annotations

import re
from dataclasses import dataclass

from datasets import load_dataset

_LEAN_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")


@dataclass
class WTQItem:
    id: str
    table: list[dict]
    question: str
    gold: str


def _all_keys_valid(header: list[str]) -> bool:
    """Check if all header column names are valid LEAN keys."""
    return all(_LEAN_KEY_RE.match(h) for h in header)


def load_wtq(min_rows: int = 5, max_rows: int = 30, limit: int | None = 50) -> list[WTQItem]:
    """Load WikiTableQuestions validation split, filtered to
    tables with min_rows <= rows <= max_rows and valid LEAN keys.
    Returns up to `limit` items in dataset order.
    """
    # Security: trust_remote_code required for WikiTableQuestions dataset.
    # Risk mitigated by pinning to audited revision. This code only runs
    # in benchmark tests, not production.
    ds = load_dataset(
        "wikitablequestions",
        split="validation",
        revision="fac45b3184e0ce9b79eecac454acf17e0a51f94e",
        trust_remote_code=True,
    )
    items: list[WTQItem] = []
    for i, raw in enumerate(ds):
        header = raw["table"]["header"]
        rows = raw["table"]["rows"]
        if len(rows) < min_rows or len(rows) > max_rows:
            continue
        if not _all_keys_valid(header):
            continue
        table_records = [
            dict(zip(header, row)) for row in rows
        ]
        items.append(
            WTQItem(
                id=f"wtq-{i:05d}",
                table=table_records,
                question=raw["question"],
                gold=raw["answers"][0] if raw["answers"] else "",
            )
        )
        if limit is not None and len(items) >= limit:
            break
    return items
