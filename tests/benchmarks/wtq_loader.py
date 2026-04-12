"""WikiTableQuestions loader via HuggingFace datasets."""

from __future__ import annotations

from dataclasses import dataclass

from datasets import load_dataset


@dataclass
class WTQItem:
    id: str
    table: list[dict]
    question: str
    gold: str


def load_wtq(min_rows: int = 5, limit: int | None = 50) -> list[WTQItem]:
    """Load WikiTableQuestions validation split, filtered to
    tables with at least `min_rows` rows. Returns up to `limit`
    items in dataset order.
    """
    ds = load_dataset("wikitablequestions", split="validation")
    items: list[WTQItem] = []
    for i, raw in enumerate(ds):
        header = raw["table"]["header"]
        rows = raw["table"]["rows"]
        if len(rows) < min_rows:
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
