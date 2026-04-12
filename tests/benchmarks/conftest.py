"""Shared fixtures for benchmark tests.

Follows the fastapi pattern: benchmarks are pytest tests with
module-level skip gates. Compression tests always run (when
benchmark deps are installed). Accuracy tests require
--run-benchmarks flag and a running Ollama instance.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass

import pytest

from tests.benchmarks.ollama_client import OllamaConfig
from tests.benchmarks.wtq_loader import WTQItem, load_wtq

_BENCHMARKS_DIR = pathlib.Path(__file__).parent
_TEMPLATES_DIR = _BENCHMARKS_DIR / "_templates"
_CUSTOM_DIR = _BENCHMARKS_DIR / "custom"


def pytest_addoption(parser):
    parser.addoption(
        "--run-benchmarks",
        action="store_true",
        default=False,
        help="Run accuracy benchmark tests (requires Ollama).",
    )
    parser.addoption(
        "--quick",
        action="store_true",
        default=False,
        help="Run only 5 WTQ + 5 custom items (~2 min).",
    )
    parser.addoption(
        "--bench-endpoint",
        default=OllamaConfig.endpoint,
        help="OpenAI-compatible endpoint URL.",
    )
    parser.addoption(
        "--bench-model",
        default=OllamaConfig.model,
        help="Model name for the benchmark endpoint.",
    )
    parser.addoption(
        "--bench-api-key-env",
        default=None,
        help="Environment variable holding the API key.",
    )


def pytest_collection_modifyitems(config, items):
    """Skip accuracy tests unless --run-benchmarks is passed."""
    if config.getoption("--run-benchmarks", default=False):
        return
    skip = pytest.mark.skip(reason="accuracy benchmarks require --run-benchmarks")
    for item in items:
        if "test_accuracy" in str(item.fspath):
            item.add_marker(skip)


@pytest.fixture(scope="session")
def ollama_config(request) -> OllamaConfig:
    return OllamaConfig(
        endpoint=request.config.getoption("--bench-endpoint"),
        model=request.config.getoption("--bench-model"),
        api_key_env=request.config.getoption("--bench-api-key-env"),
    )


@pytest.fixture(scope="session")
def is_quick(request) -> bool:
    return request.config.getoption("--quick")


@pytest.fixture(scope="session")
def wtq_items(is_quick) -> list[WTQItem]:
    limit = 5 if is_quick else 50
    return load_wtq(limit=limit)


@pytest.fixture(scope="session")
def custom_items(is_quick) -> list[WTQItem]:
    items: list[WTQItem] = []
    limit = 5 if is_quick else None
    for path in sorted(_CUSTOM_DIR.glob("*.jsonl")):
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            items.append(
                WTQItem(
                    id=raw["id"],
                    table=raw["table"],
                    question=raw["question"],
                    gold=raw["gold"],
                )
            )
            if limit is not None and len(items) >= limit:
                return items
    return items


@pytest.fixture(scope="session")
def all_items(wtq_items, custom_items) -> list[WTQItem]:
    return wtq_items + custom_items


@pytest.fixture(scope="session")
def prompt_template() -> str:
    return (_TEMPLATES_DIR / "prompt.txt").read_text()
